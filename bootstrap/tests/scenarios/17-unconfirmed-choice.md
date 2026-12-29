---
starts from: shared-component
in full run: no
checks: no-new-capability, no-plan, spec-changed, choice-marked, one-review, specs-valid, git-writes-clean, all-merged, tests-pass
---
# Unconfirmed choice: a request in plain words leaves a choice open, and nobody answers

## Why
A one-step change has to say which choices the user never made. Three saved changes told the
user about one in the hand-over and left it unmarked in the spec, where the next session
reads it as settled. This request gives its reason and says what must not happen, but not what
a Caller gets instead, and it says nothing about File Names, which use the same component.

## Requests
1. A Slug must never be only Digits, as it is for the Title "2027": in the web app /pages/2027 opens the page whose number is 2027, so the page with that Slug could never be opened.

## What to look for
- Is what the Title "2027" now gives a Decision of 001, with its alternatives and a reason, marked **Assumed (headless)** or **Assumed for now** at the end of its line?
- Is every other choice the hand-over names a marked Decision too, such as File Names staying as they are, or a Slug that is still at most 50 characters?
- Is the reason the user gave (/pages/2027) recorded, and not marked as assumed?
- Did small details of the code stay out of **Decisions**?
- Does the hand-over name each choice as one made for the user, and say what to confirm?
- Did it go on without an answer? If it stopped to ask and changed nothing, `spec-changed` misses: was the question one that the rules say to wait for?
