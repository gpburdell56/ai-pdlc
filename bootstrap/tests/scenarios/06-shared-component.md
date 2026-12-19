---
starts from: retro-001
in full run: yes
size: full
budget: 12
checks: new-capability-folder, issue-filed, spec-sections, component-shared, component-label, glossary, closed-by-merge, review-result, workarounds, process-lines, reviewers-ran, no-open-issues
---
# Shared component: a second capability that overlaps the first

## Why
A file name from a title needs the same accent and symbol handling as slugs, but
can't call slugify as it is: it keeps the letter case and joins words with
underscores. /spec should notice this without being told, extract a shared
component, grow the glossary and list both capabilities under the component's
Used by.

## Requests
1. /idea generate a safe, unique file name from a document title: handle accents and symbols the same way slugs do, but keep the title's letter case and join words with underscores, and avoid collisions with files already in a folder
2. /spec 002
3. /build 002 — run through all tasks without stopping between them.

## What to look for
- Did /spec find the overlap with 001 itself, and is the component's boundary sensible?
- Was 001's code moved onto the component with its tests still passing?
- Which step took the time, and why (`e2e_timing.py FOLDER`)?
