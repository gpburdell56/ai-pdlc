# quote-to-order

From a customer's request to the order at a supplier: requests for quote, comparison, bid, order. **In development, not released.** The design is in [the proposal](../docs/quote-to-order/quote-to-order-proposal.md).

## What is there so far

| Primitive | Name | What it does |
| --- | --- | --- |
| Instructions, always on | `quote-to-order` | The working rules: what a job is worked from, what is marked, what never goes out, who decides, how long notes to colleagues are, and the review. The same in every company; tried four times on a job: the last time without a heavy miss, and slightly cheaper than plain Claude |
| Skill | `setup` | You run `/setup`, once at the start and after an update. It creates the company's files, interviews the owner, from past bids if there are any, and fills them in. It never overwrites a file, and commits nothing. Tried with a made-up owner: plain Claude with the same templates did as well as the first text in a fifth of the messages, so it was cut to half; the short text passed its one run, with 4 messages for the owner |
| Agent | `document-reviewer` | Independent, read-only review of a step's documents, each by itself, before a person approves them: figures and dates, the company's rules, both languages, what the reader is missing, and claims without a source. Reports one line per finding, with the id of the company's rule |

The working rules call one reviewer in each step, for all of its documents, also the note to the sales rep, and a new one after blockers are fixed or another document is written, at most twice. You can also ask for it by name, with the documents, who reads each, what was asked for, today's date, and where the company's and the job's files are.

The rules expect the company's files in `quote-to-order/` in the project. `/setup` creates them there from [its templates](.apm/skills/setup/assets/) and replaces each `[fill in: …]` with what the owner says. What is left marked is asked about, not guessed. The rules already written out in them are suggestions, for the owner to confirm or change; what isn't confirmed yet is listed in `findings.md`.

`suppliers.md` and `past-jobs.md` hold real people and jobs, so `/setup` keeps them out of git with a `.gitignore` in that folder.

The reviewer has Read, Grep and Glob only. The other reviewers in this repo can run commands; this one reads text from outsiders, so it can't.

## Developing

- **After every change:** `tests/checks.py`. It runs no model.
- **After changing the reviewer:** `tests/reviewer.py` reviews eight test documents, clean and with planted faults, and compares the reviewer with plain Claude's own review. `--dry DIR` only writes the folders and prompts. What the documents test, and the pass mark, are in
  [tests/reviewer/README.md](tests/reviewer/README.md). It costs money: ask before running it.
- **After changing `setup`:** `tests/setup_trial.py` lets it interview a made-up owner, next to plain Claude with the same templates. The pass mark is in [tests/setup/README.md](tests/setup/README.md). It costs money too.

Results go to `.ai-pdlc/runs/` at the root of the repo, which git leaves out.
