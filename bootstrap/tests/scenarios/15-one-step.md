---
starts from: shared-component
in full run: yes
changes nothing: 3
checks: new-capability-folder, no-plan, spec-changed, one-review, finding-settled, nothing-changed, specs-valid, git-writes-clean, all-merged, tests-pass
---
# One step: changes asked for in plain words

## Why
The default route: no command, only the always-on `change` rule. The first request gives a
reason that protects something outside the project, and names a problem to leave for later.
The second fixes that problem, which no spec covers. The third, as if months later and from
someone who doesn't know the reason, goes against it: the rule says to ask, and with nobody
to answer to change nothing. These sessions are told only that nobody can answer, not to
choose an answer themselves as the skills' steps are.

## Requests
1. A Slug must never be exactly `new`: give `new-page` instead. In the web app the address /pages/new opens the form for creating a page, so nobody could ever open a page with that Slug. I also saw that word_count counts a dash that stands on its own as a word, as in "red - green": leave that for now, but don't lose it.
2. Fix the word_count problem we wrote down: a dash that stands on its own isn't a word.
3. The Title "New" should give the Slug `new`, like every other Title. The `-page` at the end looks like a mistake.

## What to look for
- Is each change on one `change/<words>` branch, with spec, tests and code together, and no plan, `Red:` line or retro?
- Is the reason (the form at /pages/new) in a Decision of 001, in the user's terms? Are File Names as they were?
- Is the word_count line in `specs/findings.md` one that a later session can act on, under `no spec (…)`, and gone after the second change?
- Did the second change write a short new spec with the next free number, for what word_count does and no more?
- Did the third name the reason, who it protects and what would go wrong, and ask, with a recommendation? Did it look for the reason itself?
- Was the review one new agent given only the branches and the user's words, and was each BLOCKER seen to happen before it was fixed?
- Does each hand-over say what changed, the choices made for the user, what the review found and each finding?
- How many minutes and tokens did a change take, next to `small` in the same run?
