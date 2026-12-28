# quote-to-order

From a customer's request to the order at a supplier: requests for quote, comparison, bid, order. **In development, not released.** The design is in [the proposal](../docs/quote-to-order/quote-to-order-proposal.md).

## What is there so far

| Primitive | Name | What it does |
| --- | --- | --- |
| Instructions, always on | `quote-to-order` | The working rules: what a job is worked from, what is marked, what never goes out, who decides, how long notes to colleagues are, and the review. The same in every company; tried once on a job, then changed to cost less, and not run since |
| Agent | `document-reviewer` | Independent, read-only review of one document before a person approves it: its figures and dates, the company's rules, both languages, what the reader is missing, and claims without a source. Reports one line per finding, with the id of the company's rule |

The working rules call the reviewer for each document that goes out or that the owner decides on, and again after a blocker is fixed, at most twice. A bid and its mail are reviewed together; the note to the sales rep isn't reviewed. You can also ask for it by name, with the document, who reads it, what was asked for, today's date, and where the company's and the job's files are.

The rules expect the company's files in `quote-to-order/` in the project. Their templates are in [`.apm/skills/setup/assets/`](.apm/skills/setup/assets/): copy them to that folder and replace each `[fill in: …]`. What is left marked is asked about, not guessed. The rules already written out in them are suggestions, for the owner to confirm or change.

APM doesn't install the templates yet: it installs a skill's folder only with a `SKILL.md`, and the `setup` skill, which will fill them in with the owner, isn't written.

It has Read, Grep and Glob only. The other reviewers in this repo can run commands; this one reads text from outsiders, so it can't.

## Developing

- **After every change:** `tests/checks.py`. It runs no model.
- **After changing the reviewer:** `tests/reviewer.py` reviews eight test documents, clean and with planted faults, and compares the reviewer with plain Claude's own review. `--dry DIR` only writes the folders and prompts. What the documents test, and the pass mark, are in
  [tests/reviewer/README.md](tests/reviewer/README.md). It costs money: ask before running it.

Results go to `.ai-pdlc/runs/` at the root of the repo, which git leaves out.
