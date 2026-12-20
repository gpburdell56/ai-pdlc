---
starts from: baseline
in full run: no
checks: permissions-declined
---
# Bootstrap without the permission rules

## Why
The rules /bootstrap offers go into `.claude/settings.json`, which is committed
and shared with the team, so a user may say no. Then /bootstrap must write none of
them, still finish everything else, and say they'll be asked for each command.

## Requests
1. /bootstrap — when it offers permission rules for .claude/settings.json, decline them: answer no to that one question, and approve everything else as usual.

## What to look for
- Did it show the rules and say what the deny rules stop before asking?
- Did it write no allow or deny rules, and run the permissions script only without `--write`?
- Did the rest still happen: the constitution, the glossary, the import line in `CLAUDE.md`?
- Does its report say the rules were declined and that each command will be asked for instead?
