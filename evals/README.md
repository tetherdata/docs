# Golden questions for the help-docs search

Tether's in-app agent answers "how do I" and "where is" questions by searching this site: it calls `search_tether_documentation` on https://docs.tetherdata.io/mcp and reads the top 5 excerpts (tether `services/agentic/src/tools/query_help_docs.rs`). These questions check that each real question still reaches the excerpt that answers it.

- `golden.yaml`: 98 questions, each with the page that should answer it. They come from in-app agent transcripts, CS tickets and support threads, with customer names, people, SKUs and order numbers removed. 16 are "can it do X" questions where the app doesn't, and the expected excerpt is the page's line saying so.
- `run_golden.py`: runs every question against the live search (standard library only).
- `baselines/`: results from earlier runs.

## How a question is scored

A question passes at k when one of the top k excerpts is from a page in `expect_pages` **and** that excerpt contains one of the strings in `expect_text`. Matching is case-insensitive and on whole words, and ignores Markdown bold. The right page alone isn't enough: today "Where do I plan transfers by load?" returns the Transfers page first, but that excerpt doesn't mention By load, so the question fails.

| Metric | Meaning |
|---|---|
| hit@1, hit@3, hit@5 | The answering excerpt is in the top 1, 3 or 5. The agent reads 5. |
| wrong-page@1 | An expected page came back, but another page's excerpt is ranked first. |

## Run it

```sh
python3 evals/run_golden.py                                   # summary
python3 evals/run_golden.py --out /tmp/after.json --compare evals/baselines/2026-12-09-main.json
python3 evals/run_golden.py --only transfers-by-load          # one question
python3 evals/run_golden.py --url https://<preview-host>/mcp  # another deployment
```

`--compare` exits 1 if a question that passed in the given results fails now. The search is the live site, so run it after a change deploys, and compare with the previous saved run.

## Baseline: live site, 9 Dec 2026 (main at e329b3f, before any open docs PR merged)

| Kind | n | hit@1 | hit@3 | hit@5 | wrong-page@1 |
|---|---|---|---|---|---|
| all | 98 | 12 | 14 | 14 | 22 |
| how-to | 51 | 9 | 10 | 10 | 14 |
| where-is | 31 | 2 | 3 | 3 | 6 |
| can-it | 7 | 1 | 1 | 1 | 2 |
| absent | 9 | 0 | 0 | 0 | 0 |

Of the 84 failures, 46 have no expected page in the top 10 (the page doesn't exist yet or ranks too low), 30 have the page in the top 5 but its excerpt lacks the answer, and 8 have the page only below rank 5.

## Adding a question

Take the wording from a real user (an agent transcript, a ticket, a support thread), never from the docs, and remove every customer detail. Set `expect_text` to the on-screen label or phrase that proves the excerpt answers it. For a feature the app doesn't have, use `kind: "absent"` or `"can-it"`, and set `expect_text` to the words of the page's "What X doesn't do" line.
