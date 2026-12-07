#!/usr/bin/env python3
"""Draw the two shared recommendation-flow diagrams as hand-drawn SVGs.

  1. stages  - recommendation -> accepted / rejected -> (approved) -> placed -> (live in the ERP),
               with undo, removal after place and production-month amends.
  2. sync    - placed order -> write-back -> ERP document number -> read back, live vs sandbox,
               holds and refusals. With writeback "none" it draws the export variant instead:
               CSV / PDF -> you key it into your system.

Themeable per customer, and stages switch off from that customer's settings:

  python3 rec_flow_diagrams.py --out OUT_DIR [--config customer.json] [--theme light|dark] [--prefix rf]

customer.json (every key optional; see DEFAULT_CONFIG):
  {"erp": "NetSuite", "approval": true, "writeback": "live" | "sandbox" | "both" | "none",
   "production_periods": true, "removal_review": true,
   "theme": {"acc": "#2f5d50", ...}, "theme_dark": {...}, "text": {"rec_title": "...", ...}}

Colours are written as var(--token, fallback) like the guide figures, so an inline SVG follows the
page's CSS tokens and an <img> SVG uses the fallbacks (hence one file per light/dark theme).
Every class and marker id is prefixed (--prefix) so two figures can share one page stylesheet.
Exit 1 if any text would overflow its box.
"""
import argparse, json, os, sys
from html import escape

LIGHT = {"bg": "#ffffff", "card": "#ffffff", "fg": "#1d1d1b", "mut": "#6b6a64", "line": "#cfccc4",
         "acc": "#2f5d50", "accbg": "#eef4f1", "part": "#a86f12", "partbg": "#fbf4e6",
         "bad": "#b3412f", "badbg": "#fbeeeb", "sand": "#5a54a8", "sandbg": "#efeefa"}
DARK = {"bg": "#0f1115", "card": "#171a20", "fg": "#ecebe6", "mut": "#a3a19a", "line": "#3a3d45",
        "acc": "#7fc2a8", "accbg": "#1b2a25", "part": "#e0a64a", "partbg": "#2b2416",
        "bad": "#ef8a76", "badbg": "#2e1c19", "sand": "#a9a3ff", "sandbg": "#211f3a"}

DEFAULT_CONFIG = {"erp": "your ERP", "approval": True, "writeback": "both",
                  "production_periods": True, "removal_review": True, "doc_example": "PO1234"}
# "erp" is a noun phrase used mid-sentence ("your ERP", "NetSuite"); {Erp} capitalises it.

# Every visible string lives here so a customer guide can re-word one without touching layout.
TEXT = {
    # diagram 1: order stages
    "rec_title": "Recommendation",
    "rec_body": ["Tether suggests a purchase,", "production run or transfer."],
    "acc_title": "Accepted",
    "acc_body": ["As is, or changed first:", "quantity, dates, supplier,", "site. It joins your", "committed plan."],
    "apr_title": "Approved",
    "apr_body": ["Someone with approval", "rights signs it off, for", "order types that need it."],
    "plc_title": "Placed order",
    "plc_body": ["Place order creates the", "purchase, transfer or", "work order in Tether."],
    "live_title": "Live in {erp}",
    "live_body": ["Tether sends the order", "and shows the document", "number it gets there."],
    "accept": "Accept",
    "approve": "Approve",
    "place": "Place",
    "write": "Sent",
    "reject": "Reject",
    "undo": "Un-accept (before placing): back to recommendations",
    "rej_title": "Rejected",
    "rej_body": ["Pick a reason, add a note:"],
    "rej_hide": ["Not this time: hidden 7 days*", "Done another way: hidden 7 days*",
                 "Never: until lifted"],
    "rej_flag": ["Wrong number, cost or date:", "stays listed, under review"],
    "rej_foot": "* or the days your account sets",
    "rem_title": "Remove an approved line",
    "rem_body": ["Request removal. An", "approver approves it", "(lines come out) or", "refuses it (lines stay)."],
    "chg_title": "Change or cancel",
    "chg_body": ["Change or cancel the", "order in Tether. A copy", "sent to {erp} is updated", "to match."],
    "chg_body_none": ["Change or cancel the", "order in Tether, then do", "the same in your own", "system."],
    "amd_title": "Production month",
    "amd_body": ["Add runs to a placed", "month, then place it", "again: they go on the", "month's open order."],
    "place_again": "place again",
    "foot1": "Only the steps your account uses appear: approval, sending to your ERP and production",
    "foot2": "months are each set per order type.",
    # diagram 2: sync to the ERP
    "s_plc_title": "Placed order",
    "s_plc_body": ["In Tether, with its", "own order number."],
    "s_send_title": "Sent",
    "s_send_body": ["Within a minute, to the", "account set up for that", "order type."],
    "s_doc_title": "{Erp} creates it",
    "s_doc_body": ["The order gets its", "document number there,", "e.g. {doc}."],
    "s_back_title": "Read back",
    "s_back_body": ["Tether reads the order", "back and keeps the", "number: the plan shows", "{doc}."],
    "s_hold_title": "Held: nothing sent yet",
    "s_hold_body": ["Something isn't set up in", "{erp} yet: an item, site,", "supplier, unit, price or a", "required field. Fix it,", "then press Send now."],
    "s_ref_title": "Refused",
    "s_ref_body": ["{Erp}'s own message shows", "on the order. Fix the", "cause, then press Resend."],
    "s_live": "Live: a real order in your live account.",
    "s_sand": "Sandbox: a test copy in your test account. Your live books don't change.",
    "s_retry": "Sending again, or changing the order in Tether, updates the same order there; it never makes a second one.",
    "s_retry2": "If goods were already received against it there, the change is held for you to make in your ERP.",
    "s_in_tether": "In Tether",
    "s_in_erp": "In {erp}",
    # diagram 2, export variant
    "x_plc_title": "Placed order",
    "x_plc_body": ["In Tether, with its", "own order number."],
    "x_exp_title": "Download",
    "x_exp_body": ["Export PDF in your order", "layout, or the plan as", "a CSV (one per supplier)."],
    "x_key_title": "You key it in",
    "x_key_body": ["Enter the order in your", "own system, or send the", "PDF to your supplier."],
    "x_in_tether": "In Tether",
    "x_outside": "Outside Tether",
    "x_note": "Tether doesn't write to your system. The order stays in Tether, so your plan counts it.",
}

CHAR_W = {"t": 6.55, "tb": 7.5, "m": 6.1}   # rough px per character at the sizes below
FAIL = []


def fit(s, cls, width, where):
    if len(s) * CHAR_W[cls] > width:
        FAIL.append(f"{where}: '{s}' ~{len(s) * CHAR_W[cls]:.0f}px > {width}px")
    return escape(s)


class Fig:
    def __init__(self, w, h, p, label, theme):
        self.w, self.h, self.p, self.th, self.out = w, h, p, theme, []
        self.aria = label

    def css(self):
        p, t = self.p, self.th
        v = lambda k: f"var(--{k},{t[k]})"
        return f"""<style>
.{p}-bg{{fill:{v('bg')}}}
.{p}-bx{{fill:{v('card')};stroke:{v('line')};stroke-width:1.2}}
.{p}-st{{fill:{v('card')};stroke:{v('acc')};stroke-width:2}}
.{p}-ok{{fill:{v('accbg')};stroke:{v('acc')};stroke-width:2}}
.{p}-pt{{fill:{v('partbg')};stroke:{v('part')};stroke-width:1.6;stroke-dasharray:5 3}}
.{p}-bd{{fill:{v('badbg')};stroke:{v('bad')};stroke-width:1.6}}
.{p}-sb{{fill:{v('sandbg')};stroke:{v('sand')};stroke-width:1.6}}
.{p}-t{{fill:{v('fg')};font-size:12.5px}}
.{p}-tb{{fill:{v('fg')};font-size:14px;font-weight:650}}
.{p}-m{{fill:{v('mut')};font-size:11.5px}}
.{p}-n{{fill:{v('acc')};font-size:22px;font-weight:800}}
.{p}-al{{fill:{v('mut')};font-size:11.5px;font-weight:600}}
.{p}-bl{{fill:{v('bad')};font-size:11.5px;font-weight:650}}
.{p}-pl{{fill:{v('part')};font-size:11.5px;font-weight:650}}
.{p}-sl{{fill:{v('sand')};font-size:11.5px;font-weight:650}}
.{p}-ar{{stroke:{v('mut')};stroke-width:1.6;fill:none;marker-end:url(#{p}-a)}}
.{p}-arb{{stroke:{v('bad')};stroke-width:1.6;fill:none;stroke-dasharray:6 4;marker-end:url(#{p}-ab)}}
.{p}-arp{{stroke:{v('part')};stroke-width:1.6;fill:none;stroke-dasharray:6 4;marker-end:url(#{p}-ap)}}
</style>
<defs>
<marker id="{p}-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="{v('mut')}"/></marker>
<marker id="{p}-ab" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="{v('bad')}"/></marker>
<marker id="{p}-ap" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="{v('part')}"/></marker>
</defs>"""

    def add(self, s):
        self.out.append(s)

    def box(self, x, y, w, h, kind, title, body, num=None, title_cls="tb", body_cls="t", where=""):
        p = self.p
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="{p}-{kind}"/>')
        if num is not None:
            self.add(f'<text x="{x + 12}" y="{y + 30}" class="{p}-n">{num}</text>')
        tx = x + (38 if num is not None else 14)
        self.add(f'<text x="{tx}" y="{y + 27}" class="{p}-{title_cls}">'
                 f'{fit(title, title_cls, x + w - tx - 8, where)}</text>')
        yy = y + 52
        for ln in body:
            cls = body_cls
            self.add(f'<text x="{x + 14}" y="{yy}" class="{p}-{cls}">{fit(ln, cls, w - 24, where)}</text>')
            yy += 19
        return yy

    def arrow(self, d, kind="ar"):
        self.add(f'<path d="{d}" class="{self.p}-{kind}"/>')

    def label(self, x, y, s, cls="al", anchor="middle", width=400):
        self.add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{self.p}-{cls}">'
                 f'{fit(s, "m", width, "label")}</text>')

    def svg(self):
        return (f'<svg viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" xmlns="http://www.w3.org/2000/svg" role="img" '
                f'aria-label="{escape(self.aria)}" font-family="system-ui,-apple-system,Segoe UI,sans-serif">\n'
                + self.css() + f'\n<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="12" class="{self.p}-bg"/>\n'
                + "\n".join(self.out) + "\n</svg>\n")


def T(key, cfg, tx):
    val = tx[key]
    erp = cfg["erp"]
    sub = lambda s: (s.replace("{Erp}", erp[:1].upper() + erp[1:]).replace("{erp}", erp)
                     .replace("{doc}", cfg["doc_example"]))
    return [sub(s) for s in val] if isinstance(val, list) else sub(val)


def stages(cfg, tx, theme, prefix):
    live = cfg["writeback"] != "none"
    cols = ["rec", "acc"] + (["apr"] if cfg["approval"] else []) + ["plc"] + (["live"] if live else [])
    # lower row: each box sits under the stage it branches from
    lower_of = [("rej", "rec")]
    if cfg["approval"] and cfg["removal_review"]:
        lower_of.append(("rem", "apr"))
    lower_of.append(("chg", "plc"))
    if cfg["production_periods"]:
        lower_of.append(("amd", None))          # one column right of "placed"
    M, gap, cw = 24, 62, 236
    ncol = max(len(cols), cols.index("plc") + (2 if cfg["production_periods"] else 1))
    W = max(1040, 2 * M + ncol * cw + (ncol - 1) * gap)
    bw = int((W - 2 * M - gap * (ncol - 1)) / ncol)
    xs = {c: M + i * (bw + gap) for i, c in enumerate(cols)}
    y0, bh = 96, 134
    lower, lh = 330, 192
    H = lower + lh + 74
    f = Fig(W, H, prefix, "Order stages: from recommendation to a placed order", theme)
    kinds = {"rec": "st", "acc": "st", "apr": "st", "plc": "ok", "live": "ok"}
    arrows = {"acc": "accept", "apr": "approve", "plc": "place", "live": "write"}
    for i, c in enumerate(cols, 1):
        f.box(xs[c], y0, bw, bh, kinds[c], T(f"{c}_title", cfg, tx), T(f"{c}_body", cfg, tx), num=i, where=c)
        if i > 1:
            x1 = xs[cols[i - 2]] + bw
            f.arrow(f"M{x1 + 2},{y0 + bh / 2} L{xs[c] - 4},{y0 + bh / 2}")
            f.label((x1 + xs[c]) / 2, y0 + bh / 2 - 9, T(arrows[c], cfg, tx), width=gap + 6)
    # un-accept: from the last pre-place stage back over the top
    last_pre = "apr" if cfg["approval"] else "acc"
    ux, rx = xs[last_pre] + bw / 2, xs["rec"] + bw / 2
    f.arrow(f"M{ux},{y0 - 2} C{ux},{y0 - 56} {rx},{y0 - 56} {rx},{y0 - 6}", "arp")
    f.label((ux + rx) / 2, y0 - 50, T("undo", cfg, tx), "pl", width=abs(ux - rx) + 160)
    yb = y0 + bh + 2
    for key, parent in lower_of:
        x = xs[parent] if parent else xs["plc"] + bw + gap
        if key == "rej":
            f.box(x, lower, bw, lh, "bd", T("rej_title", cfg, tx), T("rej_body", cfg, tx), where="rej")
            yy = lower + 72
            for ln in T("rej_hide", cfg, tx):
                f.add(f'<text x="{x + 14}" y="{yy}" class="{prefix}-t">{fit(ln, "t", bw - 24, "rej")}</text>')
                yy += 19
            yy += 4
            for ln in T("rej_flag", cfg, tx):
                f.add(f'<text x="{x + 14}" y="{yy}" class="{prefix}-bl">{fit(ln, "m", bw - 24, "rej")}</text>')
                yy += 17
            f.add(f'<text x="{x + 14}" y="{lower + lh - 10}" class="{prefix}-m">{fit(T("rej_foot", cfg, tx), "m", bw - 24, "rej")}</text>')
            f.arrow(f"M{x + 50},{yb} L{x + 50},{lower - 4}", "arb")
            f.label(x + 58, (yb + lower) / 2 + 4, T("reject", cfg, tx), "bl", anchor="start", width=120)
            continue
        body = T("chg_body_none" if key == "chg" and not live else f"{key}_body", cfg, tx)
        f.box(x, lower, bw, lh - 22, "pt", T(f"{key}_title", cfg, tx), body, where=key)
        if key == "amd":
            px = xs["plc"] + bw
            m1, m2 = yb + 30, yb + 62
            f.arrow(f"M{px - 30},{yb} L{px - 30},{m2} L{x + 40},{m2} L{x + 40},{lower - 4}", "arp")
            f.arrow(f"M{x + bw - 40},{lower - 2} L{x + bw - 40},{m1} L{px - 70},{m1} L{px - 70},{yb + 4}", "arp")
            f.label(x + bw - 48, m1 - 6, T("place_again", cfg, tx), "pl", anchor="end", width=bw)
        else:
            f.arrow(f"M{x + bw / 2 - 40},{yb} L{x + bw / 2 - 40},{lower - 4}", "arp")
    f.add(f'<text x="{M}" y="{H - 38}" class="{prefix}-m">{fit(T("foot1", cfg, tx), "m", W - 2 * M, "foot")}</text>')
    f.add(f'<text x="{M}" y="{H - 20}" class="{prefix}-m">{fit(T("foot2", cfg, tx), "m", W - 2 * M, "foot")}</text>')
    return f.svg()


def sync(cfg, tx, theme, prefix):
    W, M, gap = 1040, 24, 40
    y0, bh = 70, 150
    if cfg["writeback"] == "none":
        cols = ["x_plc", "x_exp", "x_key"]
        bw = int((W - 2 * M - gap * 2) / 3)
        H = y0 + bh + 80
        f = Fig(W, H, prefix, "Getting a placed order into your system without a direct connection", theme)
        for i, c in enumerate(cols):
            x = M + i * (bw + gap)
            f.box(x, y0, bw, bh, "ok" if i == 0 else "st", T(f"{c}_title", cfg, tx), T(f"{c}_body", cfg, tx),
                  num=i + 1, where=c)
            if i:
                f.arrow(f"M{x - gap + 2},{y0 + bh / 2} L{x - 4},{y0 + bh / 2}")
        f.add(f'<text x="{M}" y="{y0 - 26}" class="{prefix}-tb">{escape(T("x_in_tether", cfg, tx))}</text>')
        f.add(f'<text x="{M + bw + gap}" y="{y0 - 26}" class="{prefix}-tb">{escape(T("x_outside", cfg, tx))}</text>')
        f.add(f'<text x="{M}" y="{H - 30}" class="{prefix}-m">{fit(T("x_note", cfg, tx), "m", W - 2 * M, "note")}</text>')
        return f.svg()
    cols = ["s_plc", "s_send", "s_doc", "s_back"]
    bw = int((W - 2 * M - gap * 3) / 4)
    xs = [M + i * (bw + gap) for i in range(4)]
    lower, lh = y0 + bh + 70, 160
    H = lower + lh + 124
    f = Fig(W, H, prefix, f"Sending a placed order to {cfg['erp']} and reading it back", theme)
    f.add(f'<text x="{M}" y="{y0 - 28}" class="{prefix}-tb">{escape(T("s_in_tether", cfg, tx))}</text>')
    f.add(f'<text x="{xs[2]}" y="{y0 - 28}" class="{prefix}-tb">{escape(T("s_in_erp", cfg, tx))}</text>')
    kinds = ["ok", "st", "st", "ok"]
    for i, c in enumerate(cols):
        f.box(xs[i], y0, bw, bh, kinds[i], T(f"{c}_title", cfg, tx), T(f"{c}_body", cfg, tx), num=i + 1, where=c)
        if i:
            f.arrow(f"M{xs[i] - gap + 2},{y0 + bh / 2} L{xs[i] - 4},{y0 + bh / 2}")
    # hold under "sends", refusal under "creates"
    f.box(xs[1] - 30, lower, bw + 30, lh, "pt", T("s_hold_title", cfg, tx), T("s_hold_body", cfg, tx), where="hold")
    f.arrow(f"M{xs[1] + bw / 2},{y0 + bh + 2} L{xs[1] + bw / 2},{lower - 4}", "arp")
    f.box(xs[2] + 10, lower, bw + 30, lh - 20, "bd", T("s_ref_title", cfg, tx), T("s_ref_body", cfg, tx), where="ref")
    f.arrow(f"M{xs[2] + bw / 2 + 20},{y0 + bh + 2} L{xs[2] + bw / 2 + 20},{lower - 4}", "arb")
    # destinations
    wb = cfg["writeback"]
    yy = lower + lh + 34
    dx = M
    if wb in ("live", "both"):
        f.add(f'<rect x="{dx}" y="{yy - 15}" width="12" height="12" rx="3" class="{prefix}-ok"/>')
        f.add(f'<text x="{dx + 20}" y="{yy - 4}" class="{prefix}-t">{fit(T("s_live", cfg, tx), "t", 440, "live")}</text>')
        yy += 22
    if wb in ("sandbox", "both"):
        f.add(f'<rect x="{dx}" y="{yy - 15}" width="12" height="12" rx="3" class="{prefix}-sb"/>')
        f.add(f'<text x="{dx + 20}" y="{yy - 4}" class="{prefix}-t">{fit(T("s_sand", cfg, tx), "t", W - 60, "sand")}</text>')
        yy += 22
    f.add(f'<text x="{dx}" y="{yy + 4}" class="{prefix}-m">{fit(T("s_retry", cfg, tx), "m", W - 60, "retry")}</text>')
    f.add(f'<text x="{dx}" y="{yy + 22}" class="{prefix}-m">{fit(T("s_retry2", cfg, tx), "m", W - 60, "retry")}</text>')
    return f.svg()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", help="customer settings + theme + text overrides (JSON)")
    ap.add_argument("--theme", choices=["light", "dark"], default="light")
    ap.add_argument("--prefix", default="rf")
    ap.add_argument("--suffix", default="", help="added to file names, e.g. -dark")
    a = ap.parse_args()
    cfg = dict(DEFAULT_CONFIG)
    user = json.load(open(a.config)) if a.config else {}
    cfg.update({k: v for k, v in user.items() if k not in ("theme", "theme_dark", "text")})
    theme = dict(DARK if a.theme == "dark" else LIGHT)
    theme.update(user.get("theme_dark" if a.theme == "dark" else "theme", {}))
    tx = dict(TEXT)
    tx.update(user.get("text", {}))
    os.makedirs(a.out, exist_ok=True)
    s1 = stages(cfg, tx, theme, a.prefix + "s")
    s2 = sync(cfg, tx, theme, a.prefix + "y")
    name2 = "sync-export" if cfg["writeback"] == "none" else "sync-erp"
    for name, body in (("order-stages", s1), (name2, s2)):
        with open(os.path.join(a.out, f"{name}{a.suffix}.svg"), "w") as fh:
            fh.write(body)
    if FAIL:
        print("text overflow:\n  " + "\n  ".join(FAIL), file=sys.stderr)
        sys.exit(1)
    print(f"wrote order-stages{a.suffix}.svg and {name2}{a.suffix}.svg to {a.out}")


if __name__ == "__main__":
    main()
