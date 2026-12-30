# 001-slugs: a Title with no letters or digits is an error

## Goal
A Title with no letters or digits raises an error instead of giving an empty Slug, because a post can't have an empty URL.

## Context
- **Capability spec:** `specs/001-slugs/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/001-empty-title-error.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC2 — nothing usable** (changed): `slugify` raises ValueError with the Title in its message instead of returning ""; change `test_001_ac2_no_letters_or_digits_gives_an_empty_slug` to expect the error.

## Decisions
- **D1 — Hyphen separator**
- **D2 — An empty Slug is an error** (added)

## Where to work

`slugify(title)` in `textkit/slug.py` works in these steps:

1. It puts the Title in lower case.
2. It finds the words, each a run of `a` to `z` and `0` to `9`, with `re.findall`, and joins them with one hyphen.
3. It replaces each run of hyphens in the result with one, and removes the hyphens at its start and end.
4. It raises the ValueError of AC2 if the result is empty.

| AC | Test location | Code |
| --- | --- | --- |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC2) Change the AC2 test to expect a ValueError that includes the Title, watch it fail, then write `slugify` as the steps under **Where to work** say

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- AC1 and the hyphen separator (D1) don't change.
