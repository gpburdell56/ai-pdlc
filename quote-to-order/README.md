# quote-to-order

From a customer's request to the order at a supplier: requests for quote, comparison, bid, order. **In development, not released.** The design is in [the proposal](../docs/quote-to-order/quote-to-order-proposal.md).

## What is there so far

| Primitive | Name | What it does |
| --- | --- | --- |
| Agent | `document-reviewer` | Independent, read-only review of one document before a person approves it: its figures and dates, the company's rules, both languages, what the reader is missing, and claims without a source. Reports one line per finding, with the id of the company's rule |

Nothing calls it yet: ask for it by name, with the document, who reads it, what was asked for, today's date, and where the company's and the job's files are. The working rules that will call it come next.

It has Read, Grep and Glob only. The other reviewers in this repo can run commands; this one reads text from outsiders, so it can't.

## Developing

- **After every change:** `tests/checks.py`. It runs no model.
- **After changing the reviewer:** `tests/reviewer.py` reviews eight test documents, clean and with planted faults, and compares the reviewer with plain Claude's own review. `--dry DIR` only writes the folders and prompts. What the documents test, and the pass mark, are in
  [tests/reviewer/README.md](tests/reviewer/README.md). It costs money: ask before running it.

Results go to `.ai-pdlc/runs/` at the root of the repo, which git leaves out.
