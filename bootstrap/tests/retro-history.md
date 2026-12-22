# What the retro has done for the package

Read on 2026-12-22 from every retro in the saved run logs, 2026-12-20 (when each change got its own
retro, `4444f7c`) to 2026-12-22, against the package's commits. It counts faults in the package
that were fixed, by whether a retro named the fault in a run before the fix. The list is also the
known answers for a later test of the retro.

"List" says whether a plain list of refused commands, failed commands and scripts written on the fly shows the
fault, with no model. "Today" says whether today's `/retro` would look at it: since `d1a0acd` it looks at the
package only after package trouble.

## Named by a retro first, and still in the package

| Fault | Fixed in | List | Today |
|---|---|---|---|
| /build's first failing test failed on an import, not its assertion | db89dbc | no | no |
| /spec left the Summary and goals behind a changed criterion | 67ee954 | no | no |
| /build's last commit failed: the plan's ticks weren't committed | d5db8e4 | yes | yes |
| Glossary terms written as plain words cost a second review round | ebb92b7 | no | no |
| Commands in a form the permission rules refuse | c41637c | yes | yes |
| Records gave a BLOCKER's rule, not what it was | 2530e2f | no | no |
| Fixes after the last review round weren't shown to the user | 2530e2f | no | no |
| /build wrote a script for the pull request's text | 2530e2f | yes | yes |
| /build searched with a tool the session didn't have | 2947dfa | partly | perhaps |
| The branch lookup failed in zsh | 11e163e | yes | perhaps |
| The spec review's record left out open suggestions | b7b54cc | no | no |
| /spec edited specs with a script | ddf7d3d | yes | yes |

The branch lookup's harm, a second change started beside an open one, was found by an e2e check; the retros saw
only the failed command.

## Named by a retro first, in something since removed

Scripts to break the code (720e09e), `--test-first` miscounts (73e7b69 and later), break_run.py on several lines
(fa0a900), the measured size in the record (2530e2f), the plan and /build disagreeing about `Red:` lines
(ddf7d3d), seeing a test fail again when only its call changed (4a2c4a5).

## Named by a retro first, in the retro's own tools

A counted FAILED line read as a pass (1e52956), open_items.py missing package items (2d7df2a), reviewers' refused
commands left out of the counts (470fc36), `gh` called in a project without it (fa0a900), task labels (1494614), a
BLOCKER rule in backticks (a41734c).

## Not named by a retro first

- By an e2e check or scenario: the size line written late or not at all, /build finishing though told a criterion must
  change (9140738), two parallel changes that could never merge (7ebb66c).
- By reading the outputs or the skills: reviewers' chained commands, the spec-reviewer told to use a diff that shows no
  new files (54e9949), an amended plan measured in part (4ce7916), applied suggestions left out of the
  record (79c558f), steps left over from an older design.
- By baseline.py, later.py and the user: the double charge, which reasons survive without the package, and that the
  process cost far more than it gave, which led to the cut.

## Also true

- About twenty more package proposals were never taken up. None was tried, so whether they were good isn't known.
- All seven issues in the package's repo came from e2e runs and were moved there by hand. None came from a real project.
- Every retro was headless, so none had a user's answer, except where later.py played one.
- The retro-reviewer alone took 5 to 11% of the output tokens of the last four full runs, `be55273` to `d561234`.

## Limits

Whoever fixed the faults read the retros and the outputs together, so a fault credited to a retro might have been
seen without it. "First" goes by the runs' times and the retros' words, judged by hand.

The replay that followed is in [e2e-runs.md](e2e-runs.md) (2026-12-22, replay) and [replay.md](replay.md).
