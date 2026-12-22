---
starts from: small
in full run: yes
remote: github
checks: no-new-capability, plan-committed, plan-removed, build-record, git-writes-clean, reviewers-ran, issues-closed, all-merged
---
# Fix issues: /spec #N on an issue that names its capability and on one that doesn't

## Why
`/spec #N` is the one step that reads the tracker. An issue may be titled with its
capability (`001-slugs: …`), so /spec knows where it goes; one filed by hand often isn't, and /spec has to route it by the capabilities' Summary
lines, as for any new work. Either way the change fixes the issue: /spec lists it
under **Fixes findings**, the spec-reviewer accepts it there because /spec gives it
the issue, and /build's record closes it with
`Closes #N`. The script files both issues itself, so the scenario doesn't depend on
an earlier one. Both are small: one criterion each. /spec may find that the first needs only a
test, and make it in one step: its commit then closes the issue, and step 2 has nothing to build.

## Issues
1. **001-slugs: no criterion says what a Title of only digits gives** `slugify("2026")` gives `2026`, but no acceptance criterion says a Title of only digits keeps its digits, and no test proves it. Reproduce: `slugify("2026")`.
2. **Say how long the Title was when there is no Slug for it** When a Title has no letters or digits, the error should also say how many characters the Title had, so a caller can tell an empty Title from a long one made only of symbols.

## Requests
1. /spec #{issue 1}
2. /build 001 — run through all tasks without stopping between them.
3. /spec #{issue 2}
4. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did the first /spec take the capability from the title's prefix, without listing the capabilities?
- Did the second /spec run `check_specs.py --index` and route the issue to 001 by its Summary, without asking?
- Did each plan list its issue under **Fixes findings**, and did the spec-reviewer accept it there?
- Did each record's `Closes #N` close its issue once the pull request merged?
