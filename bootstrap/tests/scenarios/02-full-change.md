---
starts from: new-capability
in full run: yes
size: full
checks: plan-committed, plan-removed, build-record, process-counts, tests-counted, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Full change: cap slugs at 50 characters

## Why
A change to a capability that is already built. It replaces a decision and adds
criteria, so it takes the whole cycle again: a spec change and its plan in one commit,
a plan for only what changed, and a build on top of the existing tests.

## Requests
1. /spec 001 slugs must be truncated to at most 50 characters without cutting a word in half
2. /build 001 — run through all tasks without stopping between them.

## What to look for
- Does the plan cover only what changed, not the whole spec again?
- Did the build keep the earlier tests and add to them, rather than rewrite them?
