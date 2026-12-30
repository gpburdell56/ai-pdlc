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
- **AC1 — basic title** (changed in the code only): letters of every script count (D3); add a test for a Title in another script.
- **AC3 — the same text gives the same Slug** (added): add a test with `é` stored both ways.
- **AC2 — nothing usable** (changed): `slugify` raises ValueError with the Title in its message instead of returning ""; change `test_001_ac2_no_letters_or_digits_gives_an_empty_slug` to expect the error.

## Decisions
- **D1 — Hyphen separator**
- **D2 — An empty Slug is an error** (added)
- **D3 — Letters of every script count** (added)

## Where to work

`slugify(title)` in `textkit/slug.py` works in these steps:

1. It puts the Title in Unicode form NFC.
2. It puts the result in lower case with `str.lower`.
3. It puts the result in Unicode form NFC again.
4. It finds the words, each a run of characters that Unicode classes as letters, marks or digits, and joins them with one hyphen.
5. It raises the ValueError of AC2 if there are no words.

| AC | Test location | Code |
| --- | --- | --- |
| AC1, AC2, AC3 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC1, AC3) Add the tests for another script and for `é` stored both ways, watch them fail, then write `slugify` as the steps under **Where to work** say
- [ ] (AC2) Change the AC2 test to expect a ValueError that includes the Title, watch it fail, then raise it in `slugify`

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- The hyphen separator (D1) doesn't change.
