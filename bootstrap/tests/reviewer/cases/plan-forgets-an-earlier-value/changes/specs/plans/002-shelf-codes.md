# 002-shelf-codes: give Books a Shelf Code, change it and withdraw them

## Goal
A Librarian can trace an old loan slip to the right Book, because a Shelf Code isn't used again without showing who had it.

## Context
- **Capability spec:** `specs/002-shelf-codes/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/002-shelf-codes.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — add** (added)
- **AC2 — change the code** (added)
- **AC3 — withdraw** (added)
- **AC4 — code in use** (added)
- **AC5 — code that belonged to a withdrawn Book** (added)
- **AC6 — use it again** (added)
- **AC7 — wrong entry** (added)

## Decisions
- **D1 — A code of a withdrawn Book can be used again, after a question** (added)
- **D2 — A code in use is always refused** (added)
- **D3 — No check for two Librarians at the same moment** (added)
- **D4 — The desk's program keeps the Books** (added)

## Where to work
A new module, `textkit/books.py`. Each function takes `books` first: the list of all Books, withdrawn ones too, which the desk's program loads before and saves after each call (D4). The functions change that list.

- **A Book** is a dict with `id` (one more than the highest in `books`, from 1), `name`, `code` and `withdrawn_on` (a date, `None` while it is on the shelf).
- **`add(books, name, code, use_again=False)`** and **`change_code(books, book_id, code, use_again=False)`** return a dict with one of these keys: `saved` (the Book), `wrong` (`"name"` or `"code"`), `in_use` (the Book on the shelf that has the code) or `ask` (the withdrawn Books to show, each with its `name` and `withdrawn_on`). They check in that order: the entries, then the Books on the shelf other than the one being changed, then the withdrawn Books, whose `code` is compared. `use_again=True` is the Librarian's yes, and skips only the last check.
- **`change_code`** puts the new code in the Book's `code`. When that is the code the Book has already, it returns `saved` at once.
- **`withdraw(books, book_id)`** sets `withdrawn_on` to today.

| AC | Test location | Code |
| --- | --- | --- |
| AC1, AC2, AC3, AC4, AC5, AC6, AC7 | `tests/test_books.py` | `textkit/books.py` (`add`, `change_code`, `withdraw`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC1, AC7) Test a Book that is added, a name that is empty or only `?!`, and wrong codes; then write `add`
- [ ] (AC2, AC7) Test a changed code, the code the Book has already, also when a withdrawn Book had it, and a wrong code; then write `change_code`
- [ ] (AC3) Test that a withdrawn Book has today's date; then write `withdraw`
- [ ] (AC4) Test a code in use, for `add` and `change_code`; then refuse it
- [ ] (AC5, AC6) Test a code that one and two withdrawn Books had, for `add` and `change_code`, without and with `use_again`; then ask

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- The loan slips themselves.
