---
starts from: baseline
in full run: yes
checks: permission-rules
---
# Bootstrap: adopt the PDLC on an existing repo

## Why
Every other scenario needs the constitution and the permission rules this one
writes. The steps after it run on the rules the package ships, as a
user's would, so a command those rules miss shows up as blocked.

## Requests
1. /bootstrap

## What to look for
- Does the constitution name the project's real test command, and nothing it made up?
- Did it show the permission rules and say what the deny rules stop?
- Did it run `check_specs.py` before the commit, with no errors left?
- Did it add no hook, and leave `.gitignore` alone (beyond what the project needed)?
