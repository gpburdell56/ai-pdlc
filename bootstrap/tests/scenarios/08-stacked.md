---
starts from: small
in full run: no
size: small
budget: 7
checks: plan-committed, stacks-on, plan-removed, build-record, process-counts, reviewers-ran, all-merged
---
# Stacked changes: two changes to one capability before either is built

## Why
A second change to a capability whose first change isn't built yet must stack on
its branch: /spec branches from the unmerged spec branch, names it in the plan's
**Stacks on** line, and opens its draft pull request against the first branch,
starting with "Merge after #N". /build builds the two in order and marks both ready.
The user merges them in order. Both changes are small and touch different criteria, so neither
needs the other.

## Requests
1. /spec 001 make the slug length limit 60 characters instead of 50.
2. /spec 001 the error for a title with no letters or digits also says how many characters the title had.
3. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did the second /spec say it stacks, and on which branch?
- Did /build build the first plan before the second, and rebase the second branch?
- Does the second pull request target the first branch (or main, once the first merged) and start with "Merge after"?
