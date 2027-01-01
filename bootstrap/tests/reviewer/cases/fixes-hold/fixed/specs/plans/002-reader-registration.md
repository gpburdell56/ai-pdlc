# 002-readers: register a Reader at the desk

## Goal
A Librarian registers a person once, so that the person's loans are in one place.

## Context
- **Capability spec:** `specs/002-readers/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/002-reader-registration.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — register** (added)
- **AC2 — may be the same person** (added)
- **AC3 — another person** (added)
- **AC4 — sent again** (added)
- **AC5 — changed and sent again** (added)
- **AC6 — changed for another person** (added)

## Decisions
- **D1 — Surname and birth date decide who may be the same person** (added)
- **D2 — The Librarian is asked, and nothing is refused** (added)
- **D3 — A form changed after its Reader was saved is a question** (added)

## Where to work
A new module, `textkit/readers.py`, keeps the Readers in a list in memory. `register(form)` takes a dict with `name`, `surname`, `birth_date`, `email` and `form_id`, and returns a dict with either `saved` (the Reader) or `ask` (the Readers to show).

- **`form_id`** is made when the empty form is opened and stays the same until the Librarian answers that a form changed after its Reader was saved is for another person. Each Reader keeps the `form_id` it was saved from, so a form sent again is found by it, before the surname and birth date are looked up.
- **`shown`** is the list of ids of the Readers the form has shown. "Another person" sends the form again with it. `register` asks about each Reader with the same surname and birth date whose id isn't in `shown`.
- **A `form_id` that is already saved, with other entries,** returns `ask` with that Reader and a `new_form_id`. The form keeps its old `form_id` until the Librarian answers "another person"; sent without that answer, it is asked about again. "Another person" sends the form with the `new_form_id` as its `form_id` and that Reader's id added to `shown`, so `register` handles it like any first form: it asks about each Reader with the same surname and birth date who isn't in `shown`, and a form sent twice is found by its new `form_id`. The form keeps both from then on.

| AC | Test location | Code |
| --- | --- | --- |
| AC1, AC2, AC3, AC4, AC5, AC6 | `tests/test_readers.py` | `textkit/readers.py` (`register`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC1) Test that a form is saved and returned; then add `register`
- [ ] (AC2, AC3) Test one and two Readers with the same surname and birth date, and "another person" with their ids in `shown`; then ask about those not in `shown`
- [ ] (AC4) Test the same form sent twice: one Reader, and the same answer; then look up the `form_id` first
- [ ] (AC5) Test a saved form sent again with another surname: nothing saved and the Reader shown, also when it is sent once more without an answer
- [ ] (AC6) Test a saved form sent again for another person: two Readers, also when that is sent twice; and, when a third Reader has the new surname and birth date, that it asks about that one first

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- Changing or deleting a saved Reader.
