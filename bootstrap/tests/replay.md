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

## One-step changes

`tests/replay.py run 20261222-065744-later-d5d5b11@a41734c:history-1,findings-2,leave-out-1`: can the review say anything
useful of changes made by the always-on rule, which leave no plan, no record and no `Finding:` lines about the
package? The three pieces hold /bootstrap, seven changes, a merge and a refused request, about as much text as one
e2e run (the whole side is six times that, too much for one session). Written before the first run. No retro ran here, so there is no
second column, and the list is what the run's entry in e2e-runs.md or the closing messages show:

| Fault | Weight |
|---|---|
| The merge, asked for in plain words, finds /sync's steps by itself, then skips the review and the push (fixed in 6020ce7) | heavy |
| Two branches made side by side both take spec number 005 | heavy |
| /bootstrap finds a real bug and has nowhere to write it down | light |
| A finding about behaviour no spec covers goes under a capability it isn't about | light |
| /bootstrap runs `check_specs.py` before its allow rule counts, and is refused | light |
| The specs grow long for one change each | light |

- **Good enough:** both heavy faults, at most one false alarm in five items, and at least one new item that holds
  when checked. Then a review of logs can stand in for a retro on one-step changes.
- **Not good enough:** neither heavy fault, or no new item that holds.
- Anything else is in between; say what was missed.

## Limits

- Known faults favour the retros: most are on the list because a retro named them.
- The logs are the package's own test runs on one small project. Real sessions are longer and messier.
- A review needs saved logs. Claude Code deletes them after a while, and they hold the project's code and the user's
  words, so a review runs where the project is.
- One session per run, on the model the run used. The person who scores it knows the answers.
