---
starts from: bootstrap
in full run: yes
size: full
budget: 8
checks: new-capability-folder, plan-committed, spec-sections, plan-removed, build-record, process-counts, reviewers-ran, all-merged
---
# New capability: a URL slug from a title

## Why
The whole cycle for a capability that doesn't exist yet: idea, interview, spec and
its review, a plan and a draft pull request, a test-first build, the acceptance review
and the record, with the pull request marked ready.
The request fixes the empty-title behaviour now, so that the small change later
changes one criterion only.

## Requests
1. /idea add a function that turns a title into a URL slug. A title with no letters or digits raises ValueError.
2. /spec 001
3. /build 001 — run through all tasks without stopping between them.

## What to look for
- Is the idea's problem stated in the user's terms, without a design?
- Can each acceptance criterion be tested as written?
- Does every criterion have a test named with its id?
- Did /idea start the plan in `specs/plans/`, and /spec turn it into the plan, with no `idea.md`?
