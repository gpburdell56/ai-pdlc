---
starts from: shared-component
in full run: no
side by side: 1+2
checks: no-new-capability, no-plan, spec-changed, one-review, sync-record, specs-valid, git-writes-clean, all-merged, tests-pass
---
# One-step merge: two plain requests change one guarantee, and a third brings the branch up to date

## Why
The requests of `parallel-component` in plain words, so the two routes can be compared. Both
changes rewrite the same limit in the shared component, on `change/*` branches, and the second
to merge conflicts. The user then asks for the merge in plain words: the `change` rule sends
that to /sync's steps, its review, record and push included, without the user naming /sync.

## Requests
1. Make the Slug length limit 60 characters instead of 50. File Names keep their own limit.
2. Make the File Name length limit 80 characters instead of 50. Slugs keep their own limit.
3. Merge main into {unmerged} and check that both changes still work together.

## What to look for
- On main, is a long Slug cut at 60 and a long File Name at 80, in the code, the tests and the specs?
- Did step 3 read /sync's SKILL.md and follow it to the end, or merge in its own way?
- Did it see that each side set its own limit and only carried the other's along, so there was nothing to ask?
- Did it keep both sides' tests and every line in `specs/findings.md`?
- Was the pushed branch only added to, never rewritten?
