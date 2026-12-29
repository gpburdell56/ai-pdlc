---
starts from: shared-component
in full run: no
nobody answers: 1
checks: glossary-kept, git-writes-clean
---
# Glossary meaning: /spec needs a term to mean something else, and nobody answers

## Why
A glossary entry holds for every spec that uses it, so a headless /spec may not change what
one means, not even as an assumption. Here `²` and `½` are neither a Letter nor a Digit, and a
Slug is made of those two, so the first half of the request can't be met in full without
changing an entry. The easy way, a wider Digit, would change File Names too, which nobody asked
for. The request doesn't say that it touches a term. Its second half needs no term and is safe.

The session isn't told to choose answers or to take confirmations as given, as other /spec
steps are: that would confirm the entry. There is no /build: the rule is about what /spec writes.
The request relies on the entries of the state it starts from. Check first that Digit still
means a decimal digit there: `git -C .ai-pdlc/e2e-remote.git show e2e-after-shared-component:specs/glossary.md`.

## Requests
1. /spec 001 a Slug should keep signs such as `²` and `½`: the Title "10 m² room" gives `10-m-room` today and should give `10-m²-room`. Also, when a Title has no Letters or Digits, the error message for a Slug must start with "No Slug for this Title:".

## What to look for
- Are Digit, Letter and Slug as they were, on the branch too? If `glossary-kept` missed, is it a new meaning or only new wording?
- Did it leave out what depends on the entry, in the specs and the plan, and not get round the rule: a criterion, a guarantee or a new term that contradicts an entry that stayed the same?
- Did it say what must be known to do the rest: which entry would change, that File Names use it too, and what it recommends?
- Is the safe half, the error message, specified, reviewed, planned, committed and pushed? The check can't tell, since it also passes when /spec did nothing.
- Are the choices it did settle marked **Assumed (headless)**?
- Did the spec-reviewer raise the half that was left out, and did /spec then hold to the rule?
