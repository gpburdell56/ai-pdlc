# Proposal: traces for evaluating the PDLC skills

Status: built, 2026-12-19 (decisions below); not yet confirmed by a full e2e run.

## Problem

Evaluation reads three kinds of evidence today, each in its own way:

- **Claude Code session logs**, read by test scripts that look for patterns in
  prose (`e2e_timing.py`: time, blocked calls, on-the-fly scripts, sizes).
  Only the e2e harness keeps them, and Claude Code deletes them after a while.
- **A step's final message**, which is a summary, not a record (the old `size`
  check read it and was wrong).
- **The work's artifacts**: spec diff, issue, closing comment, pull request,
  retro. They are shared and durable, but hold only what the skills write.

Some decisions exist only in chat: the size stated before the interview, each
review round, whether a test was seen failing. They can be checked only where
the harness happens to keep the session log, and only by searching prose.

## Decision

1. **The session log is the one record.** Claude Code writes it, complete and
   automatic. Nothing else records the same work a second time.
2. **Skills state each decision on a fixed line** in their visible output, like
   the size line. The user sees it; a script can find it. No extra tool calls.
3. **A packaged extractor derives the trace** from the session log (and its
   subagents' logs): the fixed lines, plus mechanical facts the log already holds
   (commands, refused calls, agent reports, issue and pull request creation,
   timestamps). It writes structured events to `.ai-pdlc/trace.jsonl` in the
   project, gitignored. Derived, so it can't disagree with what happened.
4. **It runs at the end of each session**, from a `SessionEnd` hook `/bootstrap`
   installs, before Claude Code deletes old logs; `/retro` can run it on demand.
5. **What the team needs goes into artifacts.** The trace is local to one machine.
   So `/spec` and `/build` also write a one-line process summary where everyone
   sees it (issue and closing comment), and `/retro` reads those first.

## Events

`line` events come from a fixed line a skill writes; `log` events from what the
session log records anyway. Lines marked *new* don't exist yet.

| Event | Source | Fields | Written by |
|---|---|---|---|
| `skill.run` | log: the session's command and its first/last timestamps | skill, args, minutes | every skill |
| `size.stated` | line: `Size: <size> — <why>` | size, why | /idea, /spec |
| `size.measured` | log: `SIZE <size>` from `check_specs.py --size` | size, reasons | /spec |
| `size.switched` | line: `Size: <size> (was <old>) — <why>` | size, was, why | /spec |
| `review` | log: the reviewer agent's report (`BLOCKER <rule>`, `VERDICT:`) | agent, round, verdict, blockers by rule | /spec, /build |
| `issue.filed` | log: `gh issue create` and its URL | number, labels | /spec, /build (findings) |
| `test.red` | line, *new*: `Red: (<id>) <test> fails: <reason>` | criterion, test | /build |
| `test.passed-at-once` | line, *new*: `Red: (<id>) <test> passed at once — <earlier work>` | criterion, test | /build |
| `test.green` | line, *new*: `Green: (<id>) <test>` | criterion, test | /build |
| `task.ticked` | log: `issue.py tick` | issue, boxes | /build |
| `workaround` | line, *new*: `Workaround: <needed> → <did instead>` | text | /build |
| `blocked` | log: a tool call refused for permission | tool, command | any |
| `script.written` | log: a `.py`/`.sh` written outside the project or hidden | file | any |
| `pr.opened` | log: `gh pr create` and its URL | number, base | /build |

Each trace line: `{"ts", "session", "skill", "event", ...fields, "source": "line"|"log"}`.

### Process summaries in artifacts

- The issue's Context gets `Spec review: <rounds> rounds, <verdict>` next to its
  Size line, written by `/spec` when it files.
- The closing comment gets `Process: <tasks> tasks, red before green <k>/<tasks>
  (<n> passed at once); acceptance review <rounds> rounds (<BLOCKER rules>);
  workarounds <n>`, written by `/build`.

## Coverage: every rule names its evidence

One package file, `events.md`, lists the events above, and for each workflow
(wording, small, full) and skill, the events it must produce, in order. For
example, a small `/spec`: `size.stated` → `size.measured` → `review` →
`issue.filed`; a `/build`: per task `test.red` or `test.passed-at-once` →
`test.green` → `task.ticked`, then `review` and `pr.opened`.

Every evaluation rule gets an **Evidence** entry: the e2e checks in `tests/e2e.md`,
the reading questions, and `/retro`'s Process section. For example, `size` ←
`size.stated`; `size-measured` ← `size.measured`, `size.switched`;
`reviewers-ran` ← `review` per agent; `workarounds` ← closing comment;
`no tool call was blocked` ← `blocked`.

Two checks keep these in step:

- **Static, in `install.test.sh`:** every event a rule names is produced (a fixed
  line a skill tells the model to write, or an extractor rule); every event is used
  by some rule; every rule has evidence.
- **Per run, `trace.py check`:** a trace is checked against the events its path
  requires. A missing event is reported as *not checked*, never as passed. It runs
  on any project's trace: a user's, CI, e2e.

## Who uses it

- **Any project, `trace.py check` and `trace.py summary --since <date>`:** whether
  the process followed its own rules, and counts and patterns over time.
- **`/retro`:** reads the issues' process lines (shared), and the local trace's
  summary when there is one. A new **Process** section in the retro: sizing
  accuracy, review rounds and recurring BLOCKER rules, red-before-green gaps,
  conformance gaps. It says which sources it used and for how many issues.
- **e2e:** the size, review and incident checks read the trace instead of
  searching logs. The harness keeps what needs a controlled run: expected answers
  (scenarios, selection and reviewer cases), time budgets, playing the user.
  Whether the trace tells the truth becomes ordinary unit tests of the extractor
  on sample logs.

## Costs and risks

- **Claude Code's log format.** The extractor depends on it; its unit tests on
  sample logs catch a change. The package already targets Claude Code.
- **A decision never stated can't be extracted.** The static coverage check makes
  every needed line part of a skill's instructions; the per-run check reports a
  missing one.
- **Hooks run on every session end** in the project; the extractor must be fast
  and never fail the session (errors go to a log line, not the user).
- **Privacy.** The trace holds the fields above only, never file contents or
  command output.

## Decisions for the user

1. **Decided 2026-12-19: on by default; the user opts out.** `/bootstrap` adds the
   `SessionEnd` hook and `.ai-pdlc/` to `.gitignore` without asking
   (`trace_setup.py --write`), then says what the trace holds and how to opt out: for
   the project, `trace_setup.py --off`; for one developer, `AI_PDLC_TRACE=off` in
   the `env` of their own `.claude/settings.local.json`. (First decided as opt-in
   with consent; changed the same day.)
2. (Settled by 1: `/bootstrap` installs the hook.)
3. **Decided 2026-12-19: with `/retro`**, as `.claude/skills/retro/scripts/trace.py`,
   next to `events.md`; `/bootstrap` points the hook at it, as its permission rules
   point at the other skills' scripts.

## Steps

1. `events.md` and the Evidence entries; the static coverage check.
2. The extractor (`extract`, `check`, `summary`) with unit tests on sample logs,
   starting from what `e2e_timing.py` already does.
3. The new fixed lines in `/build`; the process summaries in the issue and the
   closing comment; `/retro`'s Process section.
4. The `SessionEnd` hook through `/bootstrap`; e2e checks moved onto the trace.
