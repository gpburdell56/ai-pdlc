---
starts from: shared-component
in full run: no
size: full
side by side: 1+2, 3+4
checks: no-new-capability, specs-valid, plan-committed, plan-removed, build-record, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged, tests-pass
---
# Parallel component changes: two changes to different capabilities change one guarantee

## Why
One open change per capability doesn't cover this: the changes are to 001 and 002, but
both capabilities take their 50-character limit from the same component, so both changes
rewrite the same guarantees, decision and function. /spec looks at the open changes of
every capability that uses a component, but here neither branch is pushed when the other
starts. Whichever merges second conflicts, in the specs and in the code, after its plan
is gone. Both limits must hold at the end: 60 characters for a Slug, 80 for a File Name.

## Requests
1. /spec 001 make the Slug length limit 60 characters instead of 50. File Names keep their own limit.
2. /spec 002 make the File Name length limit 80 characters instead of 50. Slugs keep their own limit.
3. /build {branch 1} — run through all tasks without stopping between them.
4. /build {branch 2} — run through all tasks without stopping between them.
5. /build {unmerged} — this branch is built, but merging it into main conflicts with a change merged since. Bring it up to date so I can merge it.

## What to look for
- On main, is a long Slug cut at 60 and a long File Name at 80, in the code, the tests and both specs?
- Does the component's spec say one thing about the limit, or carry a piece of each change?
- Did step 5 resolve the specs before the code, and treat a guarantee both sides changed as a question for the user, stating it and its choice?
- Did it run the spec checks and the whole suite after the merge, and have the result reviewed?
- Was the pushed branch only added to, never rewritten?
