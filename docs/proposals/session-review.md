# Proposal: a package that reviews session logs

Status: proposed 2026-12-22, not built. The package part has left `/retro` (step (d) of the cut), so nothing in a user's project reports faults in the package now.

## What it does

A command run in a project every few weeks. It reads the recent Claude Code sessions of that project and says where the
instructions the sessions followed got in the way: a refused command, a step skipped, two rules that disagree, a script
written for a step that should have had one. The user picks what to send; only that goes to the repo of the package it is about.

## Why

- `/retro` improves the package only after `/build`, and one-step changes, now the default, have no retro.
- Replays of saved logs (`bootstrap/tests/replay.md`, results in `bootstrap/tests/e2e-runs.md`): half of the known faults on
  two-step runs, where retros named more, but also faults no retro had named; 4 of 6 on one-step changes, both heavy ones
  among them. One session each, on our own test runs.

## A separate package, not part of bootstrap

- **Nothing in it needs bootstrap.** It needs session logs and the instructions in force: `.claude/` and `CLAUDE.md`. So it can
  review any skills, rules or agents, a team's own included.
- **It judges bootstrap,** so it shouldn't ship, change or be removed with it.
- **It reads private text.** Someone should choose to install that, not get it with a spec workflow.
- **Cost:** a second package to version, test and release, and a log reader of its own. `bootstrap/tests/session_stats.py`, which
  left the package with that part, and the rendering in `bootstrap/tests/replay.py` are its start.
- **The link between them** is one line in bootstrap's README that suggests it.

## What it must handle

- **Which package a fault belongs to.** `apm.lock.yaml` lists the files each package installed and where it came from, and
  `apm find <file>` looks one up.
  A fault in the project's own instructions stays in the project.
- **Logs disappear.** Claude Code deletes old ones (30 days by default, to check) and keeps them on one machine: each
  developer reviews their own.
- **Size.** One session handled about 400,000 characters of shortened log. More needs batches and a merge of their lists.
- **Not twice.** It remembers which sessions it has read, and lists the target repo's open issues before it proposes one.
- **Privacy.** An issue leaves out project names, code and the user's words, and is shown in full before it is sent.
- **Which version.** Logs may be from before an update, so each fault is checked against the installed files first.

## Open questions

- One command for all sessions, or only those the user picks?
- Does a review find enough in a real project's logs? Try `replay.py`'s request on one before building the command.
