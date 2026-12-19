---
starts from: wording
in full run: yes
size: small
budget: 3.5
checks: issue-filed, closed-by-merge, review-result, workarounds, process-lines, reviewers-ran, no-open-issues
---
# Small change: one criterion on a built capability

## Why
The short path: no /idea, a short interview, then one issue built as usual with
its reviews. The change touches one criterion (the error for an empty title, which
the new capability already raises).

## Requests
1. /spec 001 when slugify raises an error because a Title has no letters or digits, the error message must include the Title as given.
2. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did /spec state "small" and why, before the interview?
- Was the interview short, with no questions about decisions or terms?
