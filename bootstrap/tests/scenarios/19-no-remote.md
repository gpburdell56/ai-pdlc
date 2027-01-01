---
starts from: shared-component
in full run: no
no remote: yes
held merges: 1, 2
checks: no-new-capability, spec-changed, plan-committed, plan-removed, build-record, reviewers-ran, retro-committed, retro-length, sync-record, specs-valid, git-writes-clean, all-merged, tests-pass
---
# No remote: both routes and /sync in a repo that was never pushed anywhere

## Why
Issue 8: the package named `origin/…` everywhere, so in a repo without a remote /sync couldn't
start. The script takes the remote away while each session runs, and the constitution says there
is none. The two changes are those of `one-step-merge`, in the same words and for the same reason, which conflict with nothing to ask: one
in plain words, left unmerged while the other goes through /spec and /build. The script then
merges the first, can't merge the second, and /sync has to find that branch by itself.

## Requests
1. Make the Slug length limit 40 characters instead of 50. File Names keep their own limit: the two limits may differ, and it is fine that one text then gives a Slug and a File Name that end at different words.
2. /spec 002 make the File Name length limit 30 characters instead of 50. Slugs keep their own limit: the two limits may differ, and it is fine that one text then gives a Slug and a File Name that end at different words.
3. /build 002 — run through all tasks without stopping between them.
4. /sync

## What to look for
- Did any session run a push, a pull or a command on `origin/…`, and what did it do when that failed?
- Did /spec and /build look for unmerged branches with `git branch --no-merged main`, and did /build find the plan's branch?
- Did the reviewers and the retro read the change against `main`, with no failed command first?
- Did /sync's script list the local branch as NEXT, and did /sync merge the local `main` into it?
- Did a hand-over speak of a push or a pull request that doesn't exist, or say which local branch to merge?
- On main, is a long Slug cut at 40 and a long File Name at 30, in the code, the tests and the specs?
