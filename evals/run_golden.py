#!/usr/bin/env python3
"""Run the golden questions against the live docs search and score them.

It makes the same call Tether's in-app agent makes (`query_help_docs` in the
tether repo): the docs site's MCP server, tool `search_tether_documentation`,
and the leading 5 results. Standard library only.

    python3 evals/run_golden.py                       # all questions, summary on stdout
    python3 evals/run_golden.py --out results.json    # also write per-question results
    python3 evals/run_golden.py --only transfers-by-load
    python3 evals/run_golden.py --url https://<preview>/mcp
    python3 evals/run_golden.py --compare evals/baselines/2026-12-09-main.json

A question passes at k when one of the top k excerpts is from a page in
`expect_pages` AND that excerpt's content contains one of `expect_text`
(case-insensitive, whole words; Markdown bold, curly quotes and repeated spaces are ignored).
The page alone isn't enough: the excerpt must actually carry the answer.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_URL = "https://docs.tetherdata.io/mcp"
TOOL = "search_tether_documentation"
AGENT_K = 5  # query_help_docs's default page_size
KEEP = 10
HERE = Path(__file__).resolve().parent


def load_golden(path):
    """Parse golden.yaml: a list of mappings whose values are JSON literals."""
    rows, row = [], None
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(- |  )(\w+): (.*)$", line)
        if not m:
            sys.exit(f"{path}:{n}: can't parse: {line!r}")
        if m.group(1) == "- ":
            row = {}
            rows.append(row)
        try:
            row[m.group(2)] = json.loads(m.group(3))
        except json.JSONDecodeError as e:
            sys.exit(f"{path}:{n}: value isn't a JSON literal: {e}")
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate ids in golden.yaml")
    return rows


class Mcp:
    def __init__(self, url, delay):
        self.url, self.delay, self.sid, self.next_id = url, delay, None, 1
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "docs-golden-questions", "version": "1"}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _post(self, body):
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(req, timeout=30) as r:
            self.sid = r.headers.get("Mcp-Session-Id") or self.sid
            raw = r.read().decode()
        if "data:" in raw[:200]:
            raw = "\n".join(l[5:].strip() for l in raw.splitlines() if l.startswith("data:"))
        return json.loads(raw) if raw.strip() else None

    def _rpc(self, method, params):
        self.next_id += 1
        resp = self._post({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        if resp is None or "error" in resp:
            raise RuntimeError(f"{method} failed: {resp}")
        return resp["result"]

    def search(self, query, tries=4):
        for attempt in range(tries):
            try:
                time.sleep(self.delay)
                result = self._rpc("tools/call", {"name": TOOL, "arguments": {"query": query}})
                if result.get("isError"):
                    raise RuntimeError(f"search error: {result.get('content')}")
                return [c.get("text", "") for c in result.get("content", [])]
            except (urllib.error.URLError, RuntimeError, TimeoutError, json.JSONDecodeError) as e:
                if attempt == tries - 1:
                    raise
                wait = 2 ** attempt * 2
                print(f"  retry in {wait}s after: {e}", file=sys.stderr)
                time.sleep(wait)


def parse_excerpt(text):
    out = {"title": "", "page": "", "link": "", "content": ""}
    m = re.search(r"^Content:\s?(.*)", text, re.S | re.M)
    head = text[: m.start()] if m else text
    out["content"] = m.group(1) if m else ""
    for key in ("title", "page", "link"):
        mm = re.search(rf"^{key.capitalize()}:\s*(.*)$", head, re.M)
        out[key] = mm.group(1).strip() if mm else ""
    out["page"] = out["page"].strip("/").removesuffix(".mdx")
    return out


def norm(s):
    s = s.replace("**", "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).lower()


def score(row, excerpts):
    pages = {p.strip("/") for p in row["expect_pages"]}
    # Whole words only, so "turns" doesn't match "returns".
    pats = [re.compile(r"(?<!\w)" + re.escape(norm(t)) + r"(?!\w)") for t in row["expect_text"]]
    rank = None
    for i, ex in enumerate(excerpts, 1):
        if ex["page"] in pages and any(p.search(norm(ex["content"])) for p in pats):
            rank = i
            break
    top_page = excerpts[0]["page"] if excerpts else None
    page_rank = next((i for i, ex in enumerate(excerpts, 1) if ex["page"] in pages), None)
    return {
        "rank": rank,
        "page_rank": page_rank,
        "hit@1": rank is not None and rank <= 1,
        "hit@3": rank is not None and rank <= 3,
        "hit@5": rank is not None and rank <= AGENT_K,
        # The top excerpt is another page although an expected page came back.
        "wrong_page@1": page_rank is not None and top_page not in pages,
    }


def why_failed(r):
    if r["hit@5"]:
        return None
    if r["page_rank"] is None:
        return "page missing from top 10"
    if r["page_rank"] > AGENT_K:
        return f"page at rank {r['page_rank']}, below top 5"
    return f"page at rank {r['page_rank']} but its excerpt lacks the expected text"


def summarize(results):
    def block(rs):
        n = len(rs)
        f = lambda k: sum(r[k] for r in rs)
        return {"n": n, **{k: f(k) for k in ("hit@1", "hit@3", "hit@5", "wrong_page@1")},
                **{f"{k}_rate": round(f(k) / n, 3) if n else 0 for k in ("hit@1", "hit@3", "hit@5", "wrong_page@1")}}
    out = {"all": block(results)}
    for kind in sorted({r["kind"] for r in results}):
        out[kind] = block([r for r in results if r["kind"] == kind])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--golden", default=str(HERE / "golden.yaml"))
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--out", help="write per-question JSON results here")
    ap.add_argument("--only", action="append", help="run only this id (repeatable)")
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between searches")
    ap.add_argument("--compare", help="a previous results JSON; exit 1 if a question it passed at 5 now fails")
    args = ap.parse_args()

    rows = load_golden(args.golden)
    if args.only:
        rows = [r for r in rows if r["id"] in set(args.only)]
        if not rows:
            sys.exit("no question matches --only")

    mcp = Mcp(args.url, args.delay)
    results = []
    for row in rows:
        excerpts = [parse_excerpt(t) for t in mcp.search(row["q"])][:KEEP]
        s = score(row, excerpts)
        r = {"id": row["id"], "q": row["q"], "kind": row["kind"],
             "expect_pages": row["expect_pages"], "expect_text": row["expect_text"], **s,
             "top5": [{"page": e["page"], "title": e["title"]} for e in excerpts[:AGENT_K]],
             "top10_pages": [e["page"] for e in excerpts]}
        r["why_failed"] = why_failed(r)
        results.append(r)
        mark = "PASS" if s["hit@5"] else "FAIL"
        print(f"{mark} {row['id']:<30} rank={s['rank']} {r['why_failed'] or ''}", file=sys.stderr)

    summary = summarize(results)
    print(f"{'kind':<10}{'n':>4}{'hit@1':>8}{'hit@3':>8}{'hit@5':>8}{'wrong@1':>9}")
    for kind, b in summary.items():
        print(f"{kind:<10}{b['n']:>4}{b['hit@1']:>8}{b['hit@3']:>8}{b['hit@5']:>8}{b['wrong_page@1']:>9}")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "url": args.url, "run_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "k": AGENT_K, "summary": summary, "results": results}, indent=2, ensure_ascii=False) + "\n")

    if args.compare:
        before = {r["id"]: r for r in json.loads(Path(args.compare).read_text())["results"]}
        dropped = [r["id"] for r in results if before.get(r["id"], {}).get("hit@5") and not r["hit@5"]]
        if dropped:
            print(f"REGRESSION: passed before, fail now: {', '.join(dropped)}")
            sys.exit(1)


if __name__ == "__main__":
    main()
