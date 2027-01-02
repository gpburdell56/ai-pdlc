# Trace events

What the e2e run's trace records, and where each event comes from. Claude Code's
session log is the one record of a session; `logs.py` reads an e2e run's saved
session logs and writes these events to the run folder's `trace.jsonl`. Every
event comes from what the session log records anyway. The
trace holds only the fields below, never file contents or command output.

`logs.py summary` sums the trace up for the run folder (`trace-summary.txt`), and
checks such as `reviewers-ran` read it.

## Events

| Event | Source | Fields | Written by |
|---|---|---|---|
| `skill.run` | log: the skill's command (or, from `e2e.py`, `change` for a step asked for in plain words, which has none), with the session's first and last timestamps, and the branch it ran on | skill, arguments, branch, minutes (without the waiting), waited (minutes until the user typed a message or answered a question; waiting for a permission can't be seen), tokens (the run's messages and its subagents', each counted once: input, cache writes, cache reads, output) | any |
| `review` | log: a reviewer agent's report, from the main log, or from the agent's own when it ran in the background and handed it over there (`SubagentHandback`); verdict is null when none was found (`BLOCKER <rule>` lines and `VERDICT:`; the retro-reviewer's `FINDING` and `PROPOSAL` lines and `VERDICT: <n> findings, <m> proposals`) | agent, round, verdict (ready, changes needed, or the retro-reviewer's counts), BLOCKERs by rule, tokens (the reviewer's own log) | /spec, /build, /retro, /sync, a one-step change |
| `plan.committed` | log: a `git commit` whose message has a `Plan: specs/plans/…` line (the spec change and its plan) | plan | /spec |
| `task.ticked` | log: an edit to a plan in `specs/plans/` that ticks boxes | plan, boxes | /build |
| `blocked` | log: a tool call refused for permission | tool, command | any |
| `script.written` | log: a `.py` or `.sh` file written outside the project, or hidden in it | file | any |
| `command.failed` | log: a shell command that exited with an error, other than a test run | command (the program and its subcommand only), exit | any |
| `test.run` | log: a shell command that ran the tests | passed (from the exit code, or the runner's FAILED/ERROR line when piped) | any |
| `file.read` | log: a Read call that returned the file (its subagents' too) | file (from the project's root, or `outside the project: <name>`), chars (the size of what it returned), partial (when it gave an offset or a limit) | any |
| `build.recorded` | log: a `git commit` whose message has a `Plan: removed specs/plans/…` line (the record) | plan | /build |
