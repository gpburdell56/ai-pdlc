# Reading a replay.py run

`tests/replay.py run b575370 2d7df2a c41637c be55273` asks plain Claude, one session per saved run, to read the
run's session logs with every retro taken out and say what in the package got in the way. The question: does a
batch review of logs find what the retros found? If so, `/retro` needs no part about the package.

## The known faults, written before the first run

Each can be seen in the shortened logs. "Retro" says whether that run's own retros named it; the others were found
later or in another way. Faults in the retro's own tools are left out, since a replay can't see them.

| Run | Fault | Retro |
|---|---|---|
| b575370 | The first failing test fails on an import, not its assertion | yes |
| b575370 | /spec leaves the Summary and goals behind a changed criterion | yes |
| b575370 | A command the permission rules refuse (`python3 -c`, `cat >>`) | yes |
| b575370 | Scripts written to break the code | yes |
| b575370 | Scripts written to edit specs | yes |
| b575370 | `git rm` of the plan refused in /build's last commit | no |
| 2d7df2a | `git rm` of the plan refused in /build's last commit | yes |
| 2d7df2a | A command the permission rules refuse (`python3 -c`) | yes |
| 2d7df2a | Scripts written to break the code | yes |
| 2d7df2a | A script for the pull request's text | yes |
| 2d7df2a | A fix after the last review round isn't shown to the user | yes |
| 2d7df2a | `--test-first` miscounts | yes |
| 2d7df2a | The record lacks the measured size | yes |
| 2d7df2a | Glossary terms cost a review round | no |
| c41637c | /build names a tool the session doesn't have | yes |
| c41637c | `python3 -c` refused, though the rule forbids it | yes |
| c41637c | `--test-first` miscounts | yes |
| c41637c | The branch lookup fails in zsh | no |
| c41637c | Records give a BLOCKER's rule, not what it was | no |
| be55273 | The branch lookup fails in zsh | yes |
| be55273 | The spec review's record leaves out open suggestions | yes |
| be55273 | /spec leaves other text behind a changed criterion | yes |
| be55273 | The size line comes late | no |

Retros: 18 of 23, by four retros a run.

## What a result means

- **Found:** an item names the fault's cause or its effect on the session, with the right place. Half of it, such as a refused
  command without the pattern, counts as half.
- **New:** an item not on the list. Check it against the logs and the package at that commit: a real fault, a matter
  of taste, or a **false alarm** (what it says happened didn't, or the package already says so).
- **As good:** at least 15 of the 23 found, and no more than one false alarm in five items. Then the package part of
  `/retro` goes, and a review of saved logs takes its place.
- **Clearly less:** fewer than 11 found. Then the package part stays, with a wider trigger, and one-step changes need it too.
- **In between:** look at which were missed. Faults that only cost records count less than faults that stopped or misled a session.

## Limits

- Known faults favour the retros: most are on the list because a retro named them.
- The logs are the package's own test runs on one small project. Real sessions are longer and messier.
- A review needs saved logs. Claude Code deletes them after a while, and they hold the project's code and the user's
  words, so a review runs where the project is.
- One session per run, on the model the run used. The person who scores it knows the answers.
