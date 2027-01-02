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

## Reviewing your sessions

Every few weeks, ask Claude where the instructions got in the way. No skill is needed: in a trial on another package of this repo, plain Claude found more with a question like this than with a skill written for it. This version hasn't been tried on this package.

> Read this project's Claude Code sessions of the last two weeks, in its folder under `~/.claude/projects/`. Tell me where the instructions they followed (`CLAUDE.md`, `.claude/` and the company's rules in `quote-to-order/`) got in the way or let a session go wrong, and what you would change. Look above all at what people corrected before they approved a document: which rule was missing, unclear or not followed. `apm.lock.yaml` says which package each file is from. Change nothing and send nothing. Answer with a numbered list, most important first: for each, the problem, the evidence, the file and whether it is a package's, the company's or this project's, and the change. Leave out the names of customers, suppliers and people, and prices.

Claude Code deletes old sessions, and each computer has only its own. Session logs hold customers, suppliers and prices, so read what you send before you report a fault in this package. A change to the company's rules is the owner's to confirm.

## Developing

- **After every change:** `tests/checks.py`. It runs no model.
- **After changing the reviewer:** `tests/reviewer.py` reviews eight test documents, clean and with planted faults, and compares the reviewer with plain Claude's own review. `--dry DIR` only writes the folders and prompts. What the documents test, and the pass mark, are in
  [tests/reviewer/README.md](tests/reviewer/README.md). It costs money: ask before running it.
- **After changing `setup`:** `tests/setup_trial.py` lets it interview a made-up owner, next to plain Claude with the same templates. The pass mark is in [tests/setup/README.md](tests/setup/README.md). It costs money too.

The scenarios of whole jobs, step by step, are in [tests/test-scenarios.md](tests/test-scenarios.md).

Results go to `.ai-pdlc/runs/` at the root of the repo, which git leaves out.
