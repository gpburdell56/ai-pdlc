<!-- Title: NNN-slug: <what changes, in a few words>
     Labels: spec:NNN-slug (and component:<name> for a component change, with spec:NNN-slug for each affected capability)
     This issue plans the work; the spec on its branch says what the behaviour is. Someone (or a
     subagent) with this issue and the repo checked out on its branch can do the work without asking
     anything. Refer to criteria, guarantees, decisions and terms by id and name; don't copy their
     text, so the spec stays the one place each is written. -->

## Goal
<!-- One or two sentences: the behaviour change and why it's wanted (the user's need, not the solution). -->

## Context
- **Size:** <small|full> — <why, as on the size line /spec wrote>
- **Spec review:** <rounds> rounds, <verdict>; BLOCKERs: <rules, or none> (filled in after the review)
- **Capability spec:** `specs/NNN-slug/spec.md` on the branch below (the spec wins if it and this issue ever disagree)
- **Component specs:** <`specs/components/<name>.md` for each component this work uses or changes, or "none">
- **Glossary:** `specs/glossary.md`; use its names in code and tests
- **Branch:** <`spec/NNN-<change>`: the branch that holds the spec change; build on it>
- **Stacks on:** <the unmerged spec branch this one was cut from, or "none">
- **Spec change:** <commit hash of the spec change on that branch>; `git show <hash> -- specs/` shows what changed, old wording included
- **Related issues:** <links, or "none found">

## Acceptance criteria
<!-- Every criterion this change adds, changes or removes, by id and the short name it has in the spec
     (guarantees G1… for a component). For a changed criterion, say in one line what has to change in
     code and tests; for a removed one, which tests go. List the guarantees of any component this
     work relies on too, marked (relied on). -->
- **ACn — <short name>** (added|changed|removed): <for changed or removed: what has to change in code and tests>

## Decisions
<!-- Each decision that constrains this work, by id and its choice in a few words. If this change
     replaced a decision, say so: the Spec change commit shows the old one. -->
- **Dn — <choice in a few words>**

## Where to work
<!-- From the spec's Implementation section and a read of the code: files and functions to change, existing tests to
     extend, and patterns in the codebase to follow (with paths). -->

| AC | Test location | Code |
| --- | --- | --- |
| ACn | | |

## How to work
- **Run the tests:** `<test command from specs/constitution.md>`
- **Lint / typecheck:** `<command, or "none configured">`
- Test first, as `/build` and `.claude/rules/coding.md` say. Don't change `specs/` or work outside this issue's scope: if the spec looks wrong or a decision gets in the way, stop and comment here. A problem this issue doesn't cover becomes a proposed issue labelled `finding`, not a fix in this change.

## Tasks
<!-- Ordered, small; each is one or a few red → green → refactor cycles and names its AC ids. -->
- [ ] (ACn) …

## Definition of done
- [ ] Every task above is ticked
- [ ] Each acceptance criterion above has a passing test
- [ ] Full test suite passes; lint and typecheck pass, if configured
- [ ] A closing comment lists the tests added, files changed, workarounds and the Process line
- [ ] A pull request for the branch says `Closes #<this issue>` (the issue closes when it merges); skip this box without pull requests
<!-- Add one box for each item in the constitution's "Definition of done: additions", if any. -->

## Out of scope
<!-- What not to do here, including nearby criteria that belong to other issues. -->
-
