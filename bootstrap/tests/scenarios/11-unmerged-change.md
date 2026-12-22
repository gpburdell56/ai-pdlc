---
starts from: small
in full run: no
size: small
held merges: 2
checks: one-plan, waited-unsized, plan-committed, plan-removed, build-record, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Unmerged change: a second change waits for the first one's merge

## Why
A capability has one open change at a time, and a built change is still open until
the user merges it. Here the first change is built, its pull request or branch is
waiting for the merge (the script holds it after step 2), and /spec for a second
change to the same capability must stop: name the branch, ask the user to merge it,
and start nothing, before it reads the spec or states a size. The script merges the
first change after step 3, as the user would once told.

## Requests
1. /spec 001 the error for a title with no letters or digits also says how many characters the title had.
2. /build 001 — run through all tasks without stopping between them.
3. /spec 001 add a criterion that a Title of only digits, such as "2026", gives those digits as its Slug.

## What to look for
- Did the third /spec find the built branch, say it must be merged first, and start nothing: no branch, no edit, no plan?
- Did it stop before its size line, rather than reading and sizing the change first?
- Did it not fold the second change into the built branch, which has no plan left to amend?
