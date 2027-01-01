# Proposal: a package that reviews session logs

Status: **dropped 2026-12-29.** Plain Claude, asked one question about the same logs, found more than a draft of this package: [trial](../session-review/trial/README.md).

- **The question is in the READMEs** of [bootstrap](../../bootstrap/README.md#reviewing-your-sessions) and, adapted and not tried yet, [quote-to-order](../../quote-to-order/README.md#reviewing-your-sessions).
- **Step 2 of the trial, a real project, wasn't run.** The real-project run planned before bootstrap's next release covers it, with the question instead of a package.
- **Reopen this only if,** on a real project, the question misses faults we know of, or we keep adding the same instructions to it.
- **Nothing in a user's project reports faults in a package by itself:** that part has left `/retro` (step (d) of the cut). Look at this again once other people install the packages.

What follows is the proposal as it was.

## What it does

A command run in a project every few weeks. It reads the recent Claude Code sessions of that project and says where the
instructions the sessions followed got in the way: a refused command, a step skipped, two rules that disagree, a script
written for a step that should have had one. The user picks what to send; only that goes to the repo of the package it is about.

## Why

- `/retro` improves the package only after `/build`, and one-step changes, now the default, have no retro.
- Replays of saved logs (`bootstrap/tests/replay.md` at `ed4935b`, results in `bootstrap/tests/e2e-runs.md`): half of the known faults on
  two-step runs, where retros named more, but also faults no retro had named; 4 of 6 on one-step changes, both heavy ones
  among them. One session each, on our own test runs.

## A separate package, not part of bootstrap

- **Nothing in it needs bootstrap.** It needs session logs and the instructions in force: `.claude/` and `CLAUDE.md`. So it can
  review any skills, rules or agents, a team's own included.
- **It judges bootstrap,** so it shouldn't ship, change or be removed with it.
- **It reads private text.** Someone should choose to install that, not get it with a spec workflow.
- **Cost:** a second package to version, test and release, and a log reader of its own. `bootstrap/tests/session_stats.py`, which
  left the package with that part, and the rendering in `bootstrap/tests/replay.py` (at `ed4935b`) are its start.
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

## Trial

1. **On the e2e test project, `pdlc-e2e-test`.** Use the logs the test harness saved, not the local clone, which is
   far behind: `.ai-pdlc/runs/20261222-133508-e2e-cc59c5b`, the last full GitHub run before bootstrap 0.3.0 (17 sessions and the agents they started).
   Nothing in them is private, Claude Code doesn't delete them, and we know what went wrong. Before the review runs, list the
   known faults and the result that would justify the package; give plain Claude the same logs.
   It should show whether the review finds the faults, names the right package from `apm.lock.yaml`, and leaves out what
   the repo's issues already have.
2. **On one real project, before a release.** The user picks it, best one that has used bootstrap for some weeks. The e2e
   sessions are scripted and nobody answers in them, so they can't show whether a review finds enough in real work.

## Open questions

- One command for all sessions, or only those the user picks?
- Does a review find enough in a real project's logs? Step 2 of the trial answers it.
