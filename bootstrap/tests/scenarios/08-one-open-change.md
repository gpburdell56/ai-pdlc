---
starts from: small
in full run: no
size: full
checks: one-plan, waited-unsized, plan-removed, build-record, process-counts, tests-counted, git-writes-clean, reviewers-ran, all-merged
---
# One open change: a second change to a capability waits for the first

## Why
A capability has one open change at a time. While the first change's plan is
unbuilt, /spec for a second, unrelated change to the same capability must start
nothing: no branch, no plan, no edit to the spec. It names the open branch and says
it needs `/build` and a merge first. /build then builds the one plan. The first
change is full, not small: since full-change, the 50-character limit is in two
criteria and three decisions.

## Requests
1. /spec 001 make the slug length limit 60 characters instead of 50.
2. /spec 001 the error for a title with no letters or digits also says how many characters the title had.
3. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did the second /spec name the open branch, say it must be built and merged first, and start nothing?
- Did it stop before its size line, rather than reading and sizing the second change first?
- Did it not fold the second change into the first plan, which it doesn't belong with?
- Did /build build only the first plan?
