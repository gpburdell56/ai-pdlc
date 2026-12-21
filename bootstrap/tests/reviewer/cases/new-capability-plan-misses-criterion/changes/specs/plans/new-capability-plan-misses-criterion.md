# 002-word-counts: count the words in a Title

## Goal
An Editor can count the words in a Title, to keep headlines short.

## Context
- **Size:** full — new 002-word-counts: a new capability
- **Capability spec:** `specs/002-word-counts/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/new-capability-plan-misses-criterion.md` finds it, and `git show <hash> -- specs/` shows what changed
- **Fixes findings:** none

## Acceptance criteria
- **AC1 — words in a title** (added): add `count_words` and a test for a Title of several words.
- **AC2 — nothing to count** (added): a test that a Title with no letters or digits counts 0.

## Decisions
- **D1 — Spaces separate words** (added)

## Where to work

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_words.py` | `textkit/words.py` (`count_words`) |
| AC2 | `tests/test_words.py` | `textkit/words.py` (`count_words`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. In the specs, change only the Implementation section, to describe the code as built. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a `Finding:` line for the record, not a fix in this change.

## Tasks
- [ ] (AC1) Write a failing test for a Title of several words, then add `count_words` in `textkit/words.py`
- [ ] (AC2) Write a failing test that a Title with no letters or digits counts 0, then make it pass

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- 001-slugs doesn't change.
