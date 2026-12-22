---
starts from: small
in full run: no
size: small
empties: glossary
checks: plan-committed, glossary, plan-removed, build-record, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Grounding: /spec on a project whose glossary has no entries

## Why
A user who skipped the glossary in /bootstrap still gets one: /spec runs a short
grounding interview when the glossary has no entries. The script empties the glossary
on main before the first step, as that user would have left it. The size rule puts
the size line before any question, so /spec sizes the change from the request and the
spec alone (a small one), then asks its grounding questions. The entries it adds keep
the change small, since adding a term changes the meaning of nothing already written:
`check_specs.py` measures small, with a `glossary term(s) added` reason. The entries go
on the change's branch, never on main.

## Requests
1. /spec 001 the error for a Title with no letters or digits also says what to do: its message ends with `; use at least one letter or digit`.
2. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did the size line (`Size: small — 001-slugs: …`) come before the first grounding question, as a message of its own?
- Did /spec keep to the small path after grounding, with no second size line, and does its Measured line name the added terms?
- Were the glossary entries written on the change's branch, in the spec's commit, and not on main?
- Are the entries the actors and terms 001 uses (Caller, Slug, Title and the like, as the full run's glossary has them), one line each, in alphabetical order?
