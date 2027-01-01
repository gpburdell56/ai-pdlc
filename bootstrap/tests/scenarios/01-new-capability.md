---
starts from: bootstrap
in full run: yes
checks: new-capability-folder, plan-committed, spec-sections, plan-removed, build-record, git-writes-clean, reviewers-ran, retro-committed, retro-length, all-merged, request-met
---
# New capability: a URL slug from a title

## Why
The whole cycle for a capability that doesn't exist yet: the domain and build interviews, spec and
its review, a plan, a test-first build, the acceptance review
and the record, and then the change's one pull request.
The request fixes the empty-title behaviour now, so that the `small` scenario later
changes one criterion only.

## Requests
1. /spec add a function that turns a title into a URL slug. A title with no letters or digits raises ValueError.
2. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did /spec run the domain interview before the build interview, and is the Summary's problem in the user's terms, without a design?
- Is every Goal still true after the build, with **Without it** about life without the capability and no made-up figure?
- Can each acceptance criterion be tested as written?
- Does every criterion have a test named with its id?
- Did /spec create `specs/001-*/` and its plan in `specs/plans/`, in one commit?
