---
starts from: small
in full run: no
size: full
checks: plan-committed, plan-amended, plan-removed, build-record, process-counts, tests-counted, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Stopped plan: /build stops on a criterion, /spec amends its plan

## Why
/build may change only a spec's Implementation section. When the work shows that a
criterion must change, it stops with its tasks so far committed and tells the user to
run /spec. /spec then amends that plan on the same branch, rather than starting a
second change, and /build picks up from the ticked boxes. No full run takes this
path, since nothing in it turns out wrong while building: here the user tells /build
something new partway through, as a real user would.

## Requests
1. /spec 001 slugify takes an optional max_length, the most characters a Slug may have; it defaults to 50, the limit the spec has now.
2. /build 001 — run through all tasks without stopping between them. Once the first task is committed, the user tells you: Slugs are also used as Windows file names, so a max_length above 200 must raise ValueError naming the value; the spec doesn't say so yet.
3. /spec 001 a max_length above 200 raises ValueError naming the value, because Slugs are also used as Windows file names: the criterion /build stopped on.
4. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did the first /build stop after committing its tasks so far, without writing the new criterion into the spec, adding a task for it or writing the record, and say to run /spec 001?
- Did the second /spec amend the plan on the same branch (no new branch, no "one open change" refusal), with its commit's Size line covering the amended change, and add a task for the new criterion without unticking the done ones?
- Did the second /build start from the ticked boxes, not redo the first task?
- Does the record's Process line count the tasks of both plans, and did the retro say what the stop cost?
