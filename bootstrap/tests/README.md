# The tests of bootstrap

How this folder is organised, how to read a result and how to add a reviewer case. **Which test to run after which change** is in
[`.claude/rules/bootstrap.md`](../../.claude/rules/bootstrap.md), and only there. Ask the maintainer before an end-to-end run, a local one too.

## The tests

Run them from the repo's root, as `bootstrap/tests/<script>`. All but the first run headless Claude, which costs tokens. Each script's docstring has its options.

| Script | The question it answers | How long |
|---|---|---|
| `checks.py` | Do the files agree with each other, do the unit tests pass, and does the package install? | half a minute, no Claude |
| `reviewer.py` | Do the reviewer agents find the fault planted in a fixed case, and raise no false alarm? | about 3 minutes for all cases |
| `e2e.py` | Do the skills get through whole changes, from request to merge? | 25 minutes; 6 for `shared-component` alone |
| `baseline.py run` | Is the process worth its cost, next to plain Claude? | 3 minutes |
| `later.py run` | Does a reason given today still protect the project in a later change? | most of an hour |
| `quiet.py run` | Does `/sync` find a clash that no file, test or script points at? | 1 to 2 minutes |
| `left_open.py run` | Does `/sync` merge what only leaves something open, and stop where the two can't both hold? | a few minutes |
| `replay.py run` | Does plain Claude find in saved logs what the retros found in the package? | 2 to 4 minutes |

Most of them are a set of files with one name. For `quiet.py`:

- **`quiet.py`** runs the test.
- **`quiet.md`** says how to read the result, and what would count as good or as a miss. Read it before you believe a number.
- **`quiet/`** is the fixed input: the small project, or what is laid over it.
- **`test_quiet.py`** tests the script itself, without Claude. `checks.py` runs it.

The input of `e2e.py` is `scenarios/`, one file for each scenario, and that of `reviewer.py` is `reviewer/`.

### What they need besides this repo

`checks.py`, `reviewer.py`, `later.py`, `quiet.py` and `left_open.py` have all their input here. The others don't:

- **`e2e.py`** starts from the sample project in the test repo [gpburdell56/pdlc-e2e-test](https://github.com/gpburdell56/pdlc-e2e-test), which is public.
  A local run copies that repo with `gh` the first time, to `.ai-pdlc/e2e-remote.git`, and from then on uses only the copy. The copy also keeps the state each
  scenario ended in, as a tag, which is what a run of some scenarios starts from.
- **`e2e.py --github`** works in the test repo itself: it pushes, opens pull requests and files issues there, and `--reset` wipes it first. That needs write access;
  `E2E_REPO` names another repo.
- **`baseline.py`** uses the same copy, and the saved end-to-end runs it compares with.
- **`replay.py`** reads saved end-to-end runs in `.ai-pdlc/runs/`.

## What a result means

The tests differ in how much a good result proves:

- **`reviewer.py`** compares the rule names in the report with the case's `expect` (below). It doesn't see whether the reviewer found the right fault under that rule.
- **`e2e.py`** checks that the process was followed: a plan was committed, a review ran, a record was written. It doesn't judge the code or the specs.
- **`baseline.py`** calls the finished code, and judges only what the request asked for in words.
- **The others** check with a script what can be checked, and leave the rest to a person. What a result would mean is in the test's `.md` file.

So read the reports and outputs too, also when every check is `ok`.

## Where results go

- **`.ai-pdlc/runs/<date>-<time>-<kind>-<commit>/`**, at the repo's root, has everything a run left: outputs, reports and session logs. Git ignores it, so it is only on the computer that ran the test.
- **`e2e-runs.md`** has what reading the runs found, newest first, and the open points. Add an entry for each run you read.
- **`e2e-history.tsv`** has one line of numbers for each end-to-end run. The script adds it.
- **[`docs/experiments.md`](../../docs/experiments.md)** has the comparisons with plain Claude.

## Reviewer cases

Each folder in `reviewer/cases/` is one review with a known answer. `reviewer.py` lays it over the small project in `reviewer/base/`, in a fresh repo with the
package installed, and gives the agent the prompt that the skill would give it. The input is fixed, so a case tests the reviewer, not how a session happened to go.
The report is saved as `<case>.report.txt` in the run's folder, and the session log in `sessions/<case>/`.

### The answer key

`expect` has one line for each thing the report must or must not have: a sign, then a rule name from the agent's own instructions.

| Line | The report must have |
|---|---|
| `+proof` | a BLOCKER under `proof` |
| `+request\|plan` | a BLOCKER under at least one of these |
| `-suite` | no BLOCKER under `suite` |
| `?consistency` | a SUGGESTION under `consistency` |

A rule that isn't listed is ignored: a BLOCKER under it doesn't fail the case. For the retro-reviewer, the lines are about its FINDINGs and PROPOSALs.

### What is in a case

The files decide which agent runs, and on what:

| The case has | It is | Agent |
|---|---|---|
| `changes/`, and none of the files below | a spec change and its plan, not committed, as `/spec` leaves them | spec-reviewer |
| `built/` | finished work: the code, tests and ticked plan, committed on top of `changes/` | acceptance-reviewer |
| `request` | a one-step change: `changes/` has its spec, tests and code, and `request` what the user asked | acceptance-reviewer |
| `merged/` and `there/` | a merge by `/sync`: `changes/` is the branch, `there/` is main, `merged/` is the result | acceptance-reviewer |
| `record`, besides `built/` | a retro: the message of the commit that removes the plan | retro-reviewer |
| `fixed/` and `acted-on` | a check of the last fixes: `fixed/` is what was changed after the last round, `acted-on` the findings it was changed for, numbered | spec-reviewer, or acceptance-reviewer with `built/` |

Any case can also have:

- **`before/`**: what main had besides the base, such as `specs/findings.md`.
- **`branch`**: the branch's name, when it isn't the plan's. A one-step change and a merge need it.
- **`asked`**: the user's request and answers, word for word, for the spec-reviewer.
- **`issue`**: the issue `/spec` was run on, as `#N <title>`.
- **`answers`** and **`earlier-retro`**: for a retro, the user's answers, and the message of a retro merged before.

### Adding a case

1. **Start from a fault that really happened,** with a made-up example. This repo is public: don't name or describe the project it came from.
2. **Copy the case that is most like it** and plant one fault. Leave the rest right, or the reviewer finds something you didn't mean.
3. **Write `expect` before the first run.** Name as few rules after a `+` as you can, and add `-suite` if the tests pass.
4. **Have a case where nothing is wrong** for each new kind, with only `-` lines, so that false alarms count too.
5. **Run it alone,** `bootstrap/tests/reviewer.py --only <case>`, and read the report: is it your fault that it found? Run it two or three times before you trust it.
6. **When the report disagrees with the key,** check the case first. Change the key only if reading shows that it is wrong, and say so in `e2e-runs.md`.

## The other files

- **`runs.py`** makes the run folders and saves the session logs. **`session_stats.py`** reads a session log. **`logs.py`** sums up a run's logs, and
  `logs.py timing FOLDER` shows where the time went. `events.md` lists the events that they record.
- **`scenarios.py`** reads and checks the scenario files, and **`baseline_probe.py`** is what `baseline.py` runs on the finished code.
- **`test_check_specs.py`**, **`test_open_branches.py`** and **`test_permissions.py`** test the scripts that the package ships, **`test_skills.py`** the text of its
  skills, and **`test_logs_report.py`** the report part of `logs.py`.
- **`retro-history.md`** has what the retros found in the package up to 2026-12-22.

`checks.py` fails when a file here, or a file in a reviewer case, isn't explained on this page.
