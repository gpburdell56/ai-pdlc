---
starts from: baseline
in full run: yes
checks: permission-rules
---
# Bootstrap: adopt the PDLC on an existing repo

## Why
Every other scenario needs the constitution, the labels and the permission rules
this one writes. The steps after it run on the rules the package ships, as a
user's would, so a command those rules miss shows up as blocked.

## Requests
1. /bootstrap

## What to look for
- Does the constitution name the project's real test command, and nothing it made up?
- Did it show the permission rules and say what the deny rules stop?
- Did it turn the trace on without asking, say what the trace holds (and that it holds no file contents), and give both ways to opt out? Is `.ai-pdlc/` in `.gitignore`?
