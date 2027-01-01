# 002-book-search: find a Book by part of its name or ISBN

## Goal
A Librarian finds a Book from whatever part of the cover can still be read.

## Context
- **Capability spec:** `specs/002-book-search/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/002-book-search.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — by name** (added)
- **AC2 — by ISBN** (added)
- **AC3 — nothing found** (added)

## Decisions
- **D1 — One search field for both** (added)

## Where to work
A new module, `textkit/books.py`. Each Book is a dict with `name` and `isbn`, the ISBN stored as printed, such as `0-8044-2957-X`. `search(books, text)` returns the Books that match.

- **The name** is compared with `casefold()` on both sides.
- **The ISBN** is compared only when the text is made of digits and hyphens alone: take the hyphens out of both, and look for the text's digits in the ISBN. Any other text is compared with the name only.

| AC | Test location | Code |
| --- | --- | --- |
| AC1, AC2, AC3 | `tests/test_books.py` | `textkit/books.py` (`search`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC1, AC3) Test a part of a name in another letter case, and a text no Book has; then add `search`
- [ ] (AC2) Test `8044-29` and `804429` against `0-8044-2957-X`, and that `Room 2957` finds no Book by its ISBN; then compare the ISBN when the text is digits and hyphens

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- Saving, changing and deleting Books.
