---
starts from: full-change
in full run: yes
checks: no-plan, spec-changed, one-review, all-merged
---
# Wording change: reword the user journey

## Why
A change that touches no criterion, decision or Implementation, so a plan would have
no work in it. /spec says so and makes it in one step, as the change rule says: a
branch, one review, and the branch to merge. There is no plan and no build.

## Requests
1. /spec 001 reword the first step of the user journey so it says plainly what the Caller passes in and what it gets back. Change no criterion, decision or Implementation.

## What to look for
- Is the new sentence plainer, in the glossary's terms?
- Did it change nothing but the wording?
- Did /spec say there is nothing to build, and have the one-step review run once?
- Did the new sentence leave the rest of the journey right (a second step that now says the same)? If not, was that fixed in this change, not listed in `specs/findings.md`?
