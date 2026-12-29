# 001-slugs: a Slug has at most 50 characters

## Goal
The Slug of a long Title stays within 50 characters, so that a post's URL stays readable. It ends at a hyphen, not at any character.

## Context
- **Capability spec:** `specs/001-slugs/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/001-length-cap.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — basic title** (changed): the Slug's length now has a limit; the code and tests for short Titles stay as they are.
- **AC3 — long title** (added)
- **AC4 — first word too long** (added)

## Decisions
- **D1 — Hyphen separator**
- **D2 — A long Slug is cut at a hyphen, wherever that hyphen came from** (added)
- **D3 — A first word longer than 50 characters is an error** (added)

## Where to work

| AC | Test location | Code |
| --- | --- | --- |
| AC1, AC3, AC4 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. In the specs, change only the Implementation section, to describe the code as built. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC1, AC3) Test Titles whose Slug is 50 and 51 characters long, and one with `don't` across the limit; then cut at the last hyphen that fits in `slugify`
- [ ] (AC4) Test a first word of 51 letters, then raise the ValueError in `slugify`

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- AC2 and the hyphen separator (D1) don't change.
