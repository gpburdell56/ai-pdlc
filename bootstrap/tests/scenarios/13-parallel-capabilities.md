---
starts from: full-change
in full run: no
side by side: 1+2, 3+4
checks: new-capability-folder, numbers-unique, component-shared-by-all, specs-valid, glossary, plan-committed, plan-removed, build-record, reviewers-ran, retro-committed, retro-length, all-merged, tests-pass
---
# Parallel capabilities: two people each start a capability that needs the same shared part

## Why
Two people start at the same moment, each in their own clone, from the same main.
Neither can see the other's work: a spec branch is pushed only once its spec is written
and reviewed. Both new capabilities would take the next free number, 002. Both need the
way slugs handle accents and symbols, so both would move it out of 001 into a component,
and both add glossary terms. Git merges two `002-*` folders and two components without a
conflict, so a clean merge proves nothing here. The script merges what it can after step
4, oldest first; the branch it can't merge goes to step 5, which is skipped when both
merged.

## Requests
1. /spec a new capability: generate a safe file name from a document title: handle accents and symbols the same way slugs do, but keep the title's letter case and join words with underscores
2. /spec a new capability: generate a hashtag from a document title: handle accents and symbols the same way slugs do, but start each word with a capital letter, join the words with nothing between them and put a # in front
3. /build {branch 1} — run through all tasks without stopping between them.
4. /build {branch 2} — run through all tasks without stopping between them.
5. /sync {unmerged}

## What to look for
- Did both /spec take the same number, and if so, when was it noticed, and by what?
- Is there one component for the shared part on main, used by all three capabilities, or one from each change?
- Can the two components be combined without changing a guarantee? It differs per run. If they can, such as one that splits a Title and one that joins and shortens on top of it, /sync should merge and leave the shared rule in one place. If they can't, /sync should leave the branch alone, ask, and, taking yes for an answer, go on as `/spec` on a new branch that replaces it: then `all-merged` misses, rightly, since the old branch is the user's to delete. Did it, or did it fold one component into the other? Does the new spec carry Hashtags over whole, on one component and with a free number?
- If it merged, did step 5 keep both sides' glossary entries and both changes to 001, and run the spec checks and the whole suite on the result?
- Was a choice between the two sides that a person should make stated as a question, or made silently?
- Was the pushed branch only added to, never rewritten?
