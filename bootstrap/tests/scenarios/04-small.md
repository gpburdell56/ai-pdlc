---
starts from: wording
in full run: yes
size: small
checks: plan-committed, plan-removed, build-record, process-counts, tests-counted, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Small change: one criterion on a built capability

## Why
The short path: no domain interview, a short build interview, then one plan built as usual with
its reviews. The change touches one criterion (the error for an empty title, which
the new capability already raises). Its request asks for something no earlier
step would choose on its own: an earlier run's new-capability already put the
Title in the message, which left this scenario nothing to do.

## Requests
1. /spec 001 when slugify raises an error because a Title has no letters or digits, the error message must start with "No Slug for this Title:".
2. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did /spec state "small" and why, before the interview?
- Was the interview short, with no questions about decisions or terms?
