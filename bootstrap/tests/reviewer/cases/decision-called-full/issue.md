# 001-slugs: a Title with no letters or digits is an error

## Goal
A Title with no letters or digits raises an error instead of giving an empty Slug, because a post can't have an empty URL.

## Context
- **Size:** full — AC2 changes and decision D2 is added
- **Capability spec:** `specs/001-slugs/spec.md` on the branch below (the spec wins if it and this issue ever disagree)
- **Component specs:** none
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **Branch:** `spec/001-empty-title-error`
- **Stacks on:** none
- **Spec change:** <filled in at filing>; `git show <hash> -- specs/` shows what changed, old wording included
- **Related issues:** none found

## Acceptance criteria
- **AC2 — nothing usable** (changed): `slugify` raises ValueError with the Title in its message instead of returning ""; change `test_ac2_no_letters_or_digits_gives_an_empty_slug` to expect the error.

## Decisions
- **D1 — Hyphen separator**
- **D2 — An empty Slug is an error** (added)

## Where to work

| AC | Test location | Code |
| --- | --- | --- |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` (`slugify`) |

## How to work
- **Run the tests:** `python3 -m unittest`
- **Lint / typecheck:** none configured
- Test first, as `/build` and `.claude/rules/coding.md` say. Don't change `specs/` or work outside this issue's scope: if the spec looks wrong or a decision gets in the way, stop and comment here. A problem this issue doesn't cover becomes a proposed issue labelled `finding`, not a fix in this change.

## Tasks
- [ ] (AC2) Change the AC2 test to expect a ValueError that includes the Title, watch it fail, then raise it in `slugify`

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] A closing comment lists the tests added, files changed and workarounds
- [ ] A pull request for the branch says `Closes #<this issue>` (the issue closes when it merges); skip this box without pull requests

## Out of scope
- AC1 and the hyphen separator (D1) don't change.
