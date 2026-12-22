# 001-slugs: a Slug is no longer than the limit the caller gives

## Goal
`slugify` takes a length limit and cuts a longer Slug to it, because each site allows its own URL length.

## Context
- **Size:** full — AC3 and decision D2 are added
- **Capability spec:** `specs/001-slugs/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/001-length-limit.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — basic title** (changed): holds when the Slug fits the limit; its result is as before.
- **AC3 — length limit** (added): a longer Slug is cut to the limit, without a hyphen at the end.

## Decisions
- **D1 — Hyphen separator**
- **D2 — The caller always gives the limit** (added)


## Where to work

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. In the specs, change only the Implementation section, to describe the code as built. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a `Finding:` line for the record, not a fix in this change.

## Tasks
- [x] (AC1) Add the `limit` parameter to `slugify`, not used yet, and give it in the calls of the AC1 and AC2 tests
- [x] (AC3) Cut a longer Slug to the limit, without a hyphen at the end; test a cut inside a word, a cut at a hyphen and a Slug exactly as long as the limit
  - Red: test_ac3_cuts_a_longer_slug_to_the_limit — the whole Slug came back
  - Red: test_ac3_a_cut_at_a_hyphen_leaves_none_at_the_end — the whole Slug came back
  - Red: test_ac3_a_slug_as_long_as_the_limit_is_whole — passed at once; fails with the cut one character shorter

## Definition of done
- [x] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- AC2 and the hyphen separator (D1) don't change.
