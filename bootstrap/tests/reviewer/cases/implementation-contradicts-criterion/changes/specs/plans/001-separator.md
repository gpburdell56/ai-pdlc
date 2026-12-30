# 001-slugs: a caller chooses the Slug's separator

## Goal
A caller can choose the character that joins a Slug's words, because some sites use dots in their URLs.

## Context
- **Capability spec:** `specs/001-slugs/spec.md` on this branch (the spec wins if it and this plan ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **What changed:** the spec change is the commit that added this plan; `git log --diff-filter=A -1 --format=%h -- specs/plans/001-separator.md` finds it, and `git show <hash> -- specs/` shows what changed, old wording included
- **Fixes findings:** none

## Acceptance criteria
- **AC3 — chosen separator** (added)

## Decisions
- **D1 — Hyphen separator** (the default stays a hyphen)

## Where to work

`slugify(title, separator="-")` in `textkit/slug.py` passes `re.escape(separator)` to `re.sub` as the replacement for each run of other characters, so a separator such as `.` is taken literally.

| AC | Test location | Code |
| --- | --- | --- |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Change no spec. Don't work outside this plan's scope: if a criterion or decision gets in the way, stop and tell the user to run `/spec`. A problem this plan doesn't cover becomes a line in `specs/findings.md`, not a fix in this change.

## Tasks
- [ ] (AC3) Add a test that "Hello World" with `.` gives `hello.world`, watch it fail, then add the `separator` argument to `slugify`

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] The acceptance review is done and its BLOCKERs are fixed

Then `/build`'s last commit deletes this file, with the record as its message. `/build` then opens the pull request; without pull requests, the user is told which branch to merge.

## Out of scope
- AC1, AC2 and the default hyphen (D1) don't change.
