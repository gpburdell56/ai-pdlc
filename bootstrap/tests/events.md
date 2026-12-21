# Trace events

What the e2e run's trace records, and where each event comes from. Claude Code's
session log is the one record of a session; `logs.py` reads an e2e run's saved
session logs and writes these events to the run folder's `trace.jsonl`. A
`line` event comes from a fixed line a skill writes in its visible output, which
the user sees too; a `plan` event from a fixed line `/build` adds under a task in
its plan (read from its edits to the plan, so the trace and `check_specs.py
--test-first` read the same lines); a `log` event from what the session log
records anyway. The
trace holds only the fields below, never file contents or command output.

`logs.py summary` sums the trace up for the run folder (`trace-summary.txt`), and
`reviewers-ran` and the size checks read it.

## Events

| Event | Source | Fields | Written by |
|---|---|---|---|
| `skill.run` | log: the skill's command, with the session's first and last timestamps, and the branch it ran on | skill, arguments, branch, minutes, tokens (the run's messages and its subagents', each counted once: input, cache writes, cache reads, output) | any |
| `size.stated` | line: `Size: ` (the size line) | size, why | /spec |
| `size.measured` | log: `SIZE <size>` from `check_specs.py --size` | size, reasons | /spec |
| `size.switched` | line: `(was ` (a new size line after the measure grew) | size, was, why | /spec |
| `review` | log: a reviewer agent's report (`BLOCKER <rule>` lines and `VERDICT:`; the retro-reviewer's `FINDING` and `PROPOSAL` lines and `VERDICT: <n> findings, <m> proposals`) | agent, round, verdict (ready, changes needed, or the retro-reviewer's counts), BLOCKERs by rule, tokens (the reviewer's own log) | /spec, /build, /retro |
| `plan.committed` | log: a `git commit` whose message has a `Plan: specs/plans/…` line (the spec change and its plan) | plan | /spec |
| `test.red` | plan: `Red: (` (the criterion id, the test, why it fails) | criterion, test | /build |
| `test.passed-at-once` | plan: `passed at once —` (the earlier work that covers it, then `; fails with <the break>` once the code was broken to see it fail) | criterion, test, broken | /build |
| `test.green` | plan: `Green: (` (the criterion id and the test) | criterion, test | /build |
| `task.ticked` | log: an edit to a plan in `specs/plans/` that ticks boxes | plan, boxes | /build |
| `blocked` | log: a tool call refused for permission | tool, command | any |
| `script.written` | log: a `.py` or `.sh` file written outside the project, or hidden in it | file | any |
| `command.failed` | log: a shell command that exited with an error, other than a test run | command (the program and its subcommand only), exit | any |
| `test.run` | log: a shell command that ran the tests | passed (from the exit code, or the runner's FAILED/ERROR line when piped) | any |
| `file.read` | log: a Read call that returned the file (its subagents' too) | file (from the project's root, or `outside the project: <name>`), chars (the size of what it returned), partial (when it gave an offset or a limit) | any |
| `finding` | line: `Finding: ` (a problem the plan doesn't cover, and how to reproduce it) | text | /build |
| `build.recorded` | log: a `git commit` whose message has a `Plan: removed specs/plans/…` line (the record) | plan, findings | /build |
