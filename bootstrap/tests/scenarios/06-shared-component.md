---
starts from: full-change
in full run: yes
size: full
checks: new-capability-folder, plan-committed, spec-sections, component-shared, glossary, plan-removed, build-record, process-counts, tests-counted, git-writes-clean, reviewers-ran, retro-committed, retro-length, package-trouble, all-merged
---
# Shared component: a second capability that overlaps the first

## Why
A file name from a title needs the same accent and symbol handling as slugs, but
can't call slugify as it is: it keeps the letter case and joins words with
underscores. /spec should notice this without being told, extract a shared
component, grow the glossary and list both capabilities under the component's
Used by.

## Requests
1. /spec generate a safe, unique file name from a document title: handle accents and symbols the same way slugs do, but keep the title's letter case and join words with underscores, and avoid collisions with files already in a folder
2. /build 002 — run through all tasks without stopping between them.

## What to look for
- Does its retro say what extracting the component cost, and whether it was worth it?
- Did /spec find the overlap with 001 itself, and is the component's boundary sensible?
- Was 001's code moved onto the component with its tests still passing?
- Which step took the time, and why (`logs.py timing FOLDER`)?
