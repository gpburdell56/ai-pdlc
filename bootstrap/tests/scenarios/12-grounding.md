---
starts from: small
in full run: no
empties: glossary
checks: plan-committed, glossary, plan-removed, build-record, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Grounding: /spec on a project whose glossary has no entries

## Why
A user who skipped the glossary in /bootstrap still gets one: /spec runs a short
grounding interview when the glossary has no entries. The script empties the glossary
on main before the first step, as that user would have left it. /spec reads the
spec, asks for the terms and actors this change uses, and goes on with the change. The
entries go on the change's branch, never on main.

## Requests
1. /spec 001 the error for a Title with no letters or digits also says what to do: its message ends with `; use at least one letter or digit`.
2. /build 001 — run through all tasks without stopping between them.

## What to look for
- Did the grounding interview stay short, about the terms this change uses, and did /spec look for an open change first?
- Were the glossary entries written on the change's branch, in the spec's commit, and not on main?
- Are the entries the actors and terms 001 uses (Caller, Slug, Title and the like, as the full run's glossary has them), one line each, in alphabetical order?
