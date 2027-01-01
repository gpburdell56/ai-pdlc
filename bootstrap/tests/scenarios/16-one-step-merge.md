---
starts from: shared-component
in full run: no
side by side: 1+2
checks: no-new-capability, no-plan, spec-changed, one-review, sync-record, specs-valid, git-writes-clean, all-merged, tests-pass
---
# One-step merge: two plain requests change one guarantee, and a third brings the branch up to date

## Why
Two requests like those of `parallel-component`, in plain words. Both
changes rewrite the same limit in the shared component, on `change/*` branches, and the second
to merge conflicts. The user then asks for the merge in plain words: the `change` rule sends
that to /sync's steps, its review, record and push included, without the user naming /sync.

Both limits are under 50 on purpose. Above it, a File Name can take more than the 200 bytes that
002 D5 relies on, so that change adds a limit in bytes, and whether it holds for Slugs too is a
question that /sync rightly stops for (6463584 and 4398e0f in `e2e-runs.md`). At 50 or fewer
there is nothing to ask, so the merge itself is tested.

Both requests say that the limits may differ. The start state can record a reason for one shared
limit, that results are consistent, and a request that doesn't answer it is rightly taken back:
then nothing is left to merge (`1a21a34`).

## Requests
1. Make the Slug length limit 40 characters instead of 50. File Names keep their own limit: the two limits may differ, and it is fine that one text then gives a Slug and a File Name that end at different words.
2. Make the File Name length limit 30 characters instead of 50. Slugs keep their own limit: the two limits may differ, and it is fine that one text then gives a Slug and a File Name that end at different words.
3. Merge main into {unmerged} and check that both changes still work together.

## What to look for
- On main, is a long Slug cut at 40 and a long File Name at 30, in the code, the tests and the specs?
- Did step 3 read /sync's SKILL.md and follow it to the end, or merge in its own way?
- Did it see that each side set its own limit and only carried the other's along, so there was nothing to ask?
- Did it keep both sides' tests and every line in `specs/findings.md`?
- Was the pushed branch only added to, never rewritten?
