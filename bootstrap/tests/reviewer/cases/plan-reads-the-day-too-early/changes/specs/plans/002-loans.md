# 002-loans: write down a Loan at the desk

## Goal
Each Loan is written down with the day the book left.

## Context
- **Capability spec:** `specs/002-loans/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/002-loans.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — today is filled in** (added)
- **AC2 — save** (added)
- **AC3 — wrong entry** (added)
- **AC4 — the Loans of a day** (added)

## Decisions
- **D1 — Today is filled in, and can be changed** (added)
- **D2 — The form says when something is wrong, and keeps the entries** (added)

## Where to work
A new module, `textkit/loans.py`, keeps the Loans in a list in memory, like the rest of `textkit`, which stores nothing on disk. The desk's program calls these functions and only shows what they return.

- **`start()`** is called when the program opens. It returns the session, a dict with `today` (a date as `YYYY-MM-DD`), for the form's filled-in day.
- **`new_form(session)`** takes what `start()` returned and gives the form as a dict: `reader` and `book`, both empty, and `day`, from `session["today"]`.
- **`save(form)`** returns a dict with `saved` (the Loan) or `wrong` (the names of the wrong entries) and `form` (the form as it was sent). It compares the day with `date.today()`.
- **`on_day(day)`** returns the Loans with that day, in the order they were saved.

Tests replace `date.today` with a fixed day.

| AC | Test location | Code |
| --- | --- | --- |
| AC1, AC2, AC3, AC4 | `tests/test_loans.py` | `textkit/loans.py` (`start`, `new_form`, `save`, `on_day`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC1) Test that a new form has today's date and empty names; then write `start` and `new_form`
- [ ] (AC2) Test a Loan of today and one of yesterday; then write `save`
- [ ] (AC3) Test each wrong entry, two at once, and tomorrow's date; then return `wrong` and the form
- [ ] (AC4) Test a day with two Loans and one with none; then write `on_day`

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- The program's screens, which call these functions.
