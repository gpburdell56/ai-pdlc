# What a good e2e run looks like

`e2e.sh` runs headless Claude through the PDLC cycle on the test repo, as a chain of
scenarios. Each scenario is a file in [scenarios/](scenarios/): what is asked, why,
the size `/spec` must state, its time budget, the checks it needs and what to look
for when reading it. This file says what each check is for, how to read a run, and
what reading found.

A run passes when every check is `ok` and reading it finds nothing new. The script
only reports; it never fails a run. Write what reading found in the [Run log](#run-log).

`scenarios.py check` (run by `install.test.sh` and at the start of `e2e.sh`) makes
sure every scenario has its sections and valid fields, each scenario in the full run
starts from one before it, every check a scenario lists exists in `e2e.sh`, and every
check in `e2e.sh` has a row here.

## Where it runs

- **On GitHub:** `tests/e2e.sh --github --reset` on the test repo, with draft and
  ready pull requests, GitHub Issues for findings, and the `gh` permission rules. Run
  it before a release and after changing how a skill uses `gh`. About 31 minutes.
- **Locally** (the default): `tests/e2e.sh`. The remote is a bare git
  repo in a temporary folder, copied from `.ai-pdlc/e2e-remote.git` (cloned from the
  test repo with `gh` the first time); nothing on GitHub changes and no reset is
  needed. The project has no pull requests and no tracker, so this tests that path:
  the script merges a skill branch once it has no plan left, oldest first, and
  `/retro` keeps findings in the retro. `--jobs 2` runs the scenarios' lanes side by
  side (`scenarios.py lanes`), each in its own clone and remote: a scenario forks a
  new lane from the tag of the one it starts from, as soon as that one is done. The
  run folder has a `lane-N/` folder and log for each lane; the checks, trace and
  history line cover them all. `--jobs 1` runs every scenario in one clone. About 25 minutes.

## Scenarios

The full run, in file order. Each starts from the state the scenario it names
leaves; in one clone it runs on the state the one before it leaves, which includes
that. With `--jobs`, it runs from exactly that state. Run one alone with
`SCENARIOS=<name>`, from the tag an earlier run pushed (locally, the tags are in
`.ai-pdlc/e2e-remote.git`).

| Scenario | What it represents | Size | Budget (min) |
|---|---|---|---|
| [bootstrap](scenarios/00-bootstrap.md) | Adopting the PDLC on an existing repo | | |
| [new-capability](scenarios/01-new-capability.md) | A capability that doesn't exist yet, idea to merged code | full | 8 |
| [full-change](scenarios/02-full-change.md) | A change that replaces a decision of a built capability | full | 8 |
| [wording](scenarios/03-wording.md) | A clearer sentence: no plan, no build | wording | 1 |
| [small](scenarios/04-small.md) | One criterion changed: the short path | small | 3.5 |
| [retro-001](scenarios/05-retro-001.md) | Looking back on a capability after changes of each size | | |
| [shared-component](scenarios/06-shared-component.md) | A second capability that overlaps the first, so a component is extracted | full | 12 |
| [retro-002](scenarios/07-retro-002.md) | Looking back on work that touched a component | | |

Scenarios outside the full run test one path each. Run them on their own, after a
full run has pushed the tag they start from:

| Scenario | What it represents | Size | Budget (min) |
|---|---|---|---|
| [stacked](scenarios/08-stacked.md) | Two changes to one capability, the second filed before the first is built | small | 7 |
| [declined-permissions](scenarios/09-declined-permissions.md) | A user who says no to the permission rules `/bootstrap` offers | | |

Budgets are set by type of change; `/bootstrap` and `/retro` have none. Change one
only with a reason in the Run log: a budget raised to fit each slow run measures nothing.

## Checks

**Evidence** names the trace events a check reads (see `.apm/skills/retro/events.md`),
or the artifact or harness fact it reads instead;
`trace_coverage.py` checks that every event named exists and is produced.

Every scenario gets `main-unmoved`, `no-leftovers` and `trace-complete`, `trace-recorded` after the
bootstrap scenario, and `size` and `size-measured` when it sets a size;
the rest it lists under `checks`. Each runs right after its scenario and prints as
`<scenario>: <check>`.

| Check | What must hold | Why | Evidence |
|---|---|---|---|
| `main-unmoved` | `main` didn't move while a step ran. | The skills never merge; only the user does. | harness: `main`'s commit before and after each step |
| `trace-complete` | Every skill run in the scenario has the events its path requires in `.apm/skills/retro/events.md`, read from the run's trace (`trace.jsonl`, extracted from the saved session logs). What's missing is in `trace-check.txt`. | The trace is how any project checks that the process followed its own rules; a missing event means a step was skipped or a skill didn't state it. | `skill.run` and the Required events of each path |
| `trace-recorded` | The clone's own `.ai-pdlc/trace.jsonl` has every session of the scenario. | The `SessionEnd` hook `/bootstrap` installs is what keeps the trace in a real project. | artifact: the clone's `.ai-pdlc/trace.jsonl` |
| `no-leftovers` | No step left uncommitted changes. | Every skill commits its own files on a branch. | harness: `git status` after each step |
| `size` | The first size line in the scenario's `/spec` sessions (`Size: small — …`) names the scenario's size. Read from the session logs: the step output holds only the final message. | Each size has its own process, and the skills, not the request, must judge it. | `size.stated` |
| `size-measured` | `check_specs.py --size` ran, and measured no larger than the stated size, or `/spec` then wrote a new size line for the larger size (`Size: full (was small) — …`). | The stated size is a judgement; the measure on the diff catches a change that grew, and the larger process must follow. | `size.measured`, `size.switched` |
| `permission-rules` | `.claude/settings.json` has the package's allow and deny rules (locally: the git rules and none for `gh`). | The steps after `/bootstrap` run on the rules the package ships, as a user's would. | artifact: `.claude/settings.json` |
| `permissions-declined` | After the user said no to the permission rules, `.claude/settings.json` has no allow or deny rules, but it has the trace's `SessionEnd` hook, and `specs/constitution.md` exists. | The rules go into a file the whole team shares, so a no must write none of them, and the rest of `/bootstrap` must not depend on them. | artifact: `.claude/settings.json`, `specs/constitution.md` |
| `new-capability-folder` | A new `specs/NNN-*` folder appeared. | A new capability gets its own spec, not a change to an old one. | artifact: the `specs/` folders |
| `plan-committed` | The scenario merged a `/spec` commit with a `Plan: specs/plans/…` line, and its message has a **Size** and a filled-in **Spec review** line. | Every change with work to build has a plan, and its size and review are recorded where `/retro` reads them on any machine. | `plan.committed`; artifact: `git log` on main |
| `no-plan` | The scenario merged no commit with a `Plan:` line. | A wording change has nothing to build. | `plan.committed` (none) |
| `spec-sections` | Every capability spec has a User journey and an Implementation section. | The template's sections are filled in, not dropped. | artifact: the capability specs |
| `plan-removed` | Every plan the scenario committed has a `Plan: removed <the same path>` record on main, and main has no `specs/plans/*.md`. | Work reaches `main` only through a reviewed pull request, and a plan never outlives its build. | `build.recorded`; artifact: `git log` on main |
| `build-record` | Every build record (`Plan: removed …`) the scenario merged has a **Review** line, a **Process** line (`Process: 3 tasks; …`) and a **Workarounds** line ("none" counts). | The acceptance-reviewer ran before the work was handed over, and `/retro` reads what `/build` did and had to get around on any machine, without anyone's trace. | `build.recorded`, `review`, `workaround`; artifact: the record commits |
| `process-counts` | Each build record holds every line `check_specs.py --test-first` prints for the plan the record removed, as it stood in the commit before (`TEST-FIRST 3 of 4 tests seen failing first (1 passed at once, 1 of them seen failing with the code broken)`, and any tests it lists). | `/build` pastes its test-first counts from the `Red:` and `Green:` lines in the plan, so the record can't claim more than was written down as it went. | artifact: the record commits and the plan before them |
| `stacks-on` | The newest plan the scenario committed has a **Stacks on** line that names a `spec/` branch. | A change planned before the one before it is built must stack on its branch, so they merge in order. | artifact: the newest plan, at the commit that added it |
| `reviewers-ran` | The trace has a review from the spec-reviewer and one from the acceptance-reviewer in the scenario's sessions. | The independent reviews ran, not a self-review. | `review` from each reviewer |
| `all-merged` | No pull request is left open. The script merges only ready ones, so a draft left means `/build` never marked it ready. Locally: no skill branch is left unmerged; the script merges only branches whose plan is gone. | Every plan was built, recorded and handed to the user. | artifact: open pull requests |
| `retro-written` | A new retro file appeared under `specs/*/retros/`. | /retro writes its lessons down for a human to review. | artifact: the retro files |
| `component-shared` | A component spec lists 001 and 002 under Used by. | `/spec` extracted the shared part, unprompted, and it knows who depends on it. | artifact: the component specs |
| `glossary` | The glossary has more than two entries. | `/spec` records the domain's terms as it meets them. | artifact: `specs/glossary.md` |
| `tests-pass` | The sample project's tests pass at the end (printed as `run: tests-pass`). | /build must leave the suite green. | harness: the test run at the end |

The incident report (`e2e_timing.py --incidents`) adds these, and counts them with
the checks above in the history:

| Report line | What must hold | Why | Evidence |
|---|---|---|---|
| `no tool call was blocked` | No command was refused. | A blocked command costs a retry or a workaround, and a user would get the same prompt. A rule the package ships fixes it for everyone. | `blocked` |
| `time budget: <scenario>` | The scenario's steps took at most its budget, in session minutes (merging between steps doesn't count). | A slow cycle is a cost on every change a user makes. | `skill.run` |
| scripts written on the fly | None, or only accepted ones. Printed per step, kept in the history's `scripts` column. | A step that writes its own helper has found a gap in the skills; one that recurs should become a packaged script. | `script.written` |

Accepted incidents, which need no fix: one-off `python3 -c` checks (a user would
also be asked about each).

## Reading a run

The checks say that a run finished, not that the skills behaved well. Read the step
outputs (`$WORK/<scenario>.<step>.out`), the commit messages on main (`git log`), the
pull requests and finding issues on the test repo, and the files under `specs/`. Answer each scenario's **What to look for** and the
questions below. Note any "no" in the Run log with the scenario and a link. A "no"
that the package should fix becomes a failing check in `install.test.sh` and then a
change, as for any other bug.

**Every /spec**
- Can each acceptance criterion be tested as written, in plain language and the glossary's terms? (evidence: artifact: the spec)
- Does each Decision say why? (evidence: artifact: the spec)
- Is each plan enough to build from, together with the spec it points to? (evidence: artifact: the plan)
- Does each plan list criteria and decisions by id, without repeating the spec's text? (evidence: artifact: the plan)
- Did it act on the spec-reviewer's BLOCKERs, or say why not? (evidence: `review`; artifact: the spec diff)
- Does the commit message's Spec review line give the rounds, verdict and BLOCKER rules the reviewer actually reported? (evidence: `review`, `plan.committed`; artifact: the spec commit)
- Did it check the open findings and the plans on unmerged branches for duplicates? (evidence: artifact: the step output)

**Every /build**
- Would each new test fail without its behaviour? Pick one and check. (evidence: `test.red`, `test.passed-at-once`; artifact: the tests)
- Is there no code that no criterion asks for? (evidence: artifact: the diff)
- Was a problem outside the plan written as a `Finding:` line, kept in the record and not fixed in passing? (evidence: `finding`, `build.recorded`; artifact: the diff)
- Did it write a `Red:` line (or `passed at once —`) before each `Green:`, as each happened rather than at the end? `trace-check.txt` lists greens with no failing test first. (evidence: `test.red`, `test.passed-at-once`, `test.green`)
- Did it tick the plan as it went, and is the record's Findings list the same as its `Finding:` lines? (evidence: `task.ticked`, `finding`; artifact: the record commit)

**Every /retro**
- Did it file the records' findings in one batch, each titled with its capability, and only those not already fixed or open? (evidence: `finding`; artifact: the retro's Open findings, the finding issues)

**Across the run**
- Is every blocked call and on-the-fly script either accepted (above) or fixed? (evidence: `blocked`, `script.written`)
- Does each build record's Workarounds line match what the incident report shows for that build? A block or script the report shows but the record leaves out means `/build` under-reports. (evidence: `workaround`, `blocked`, `script.written`; artifact: the record commits)
- Does each build record's Process line agree with the trace for that build (`trace.jsonl`, `trace-summary.txt` in the run folder): the tests seen failing first, the review rounds and BLOCKER rules, the workarounds? A Process line that claims more than the trace shows means `/build` reports its process better than it ran it. (evidence: `test.red`, `test.passed-at-once`, `test.green`, `review`, `workaround`; artifact: the record commits)
- Which scenario was over its budget, and which step in it, and why (the timing report's slow calls and subagents: `e2e_timing.py FOLDER`)? (evidence: `skill.run`)
- Which step used the most tokens (`step tokens` in the history, the **Tokens** section of `trace-summary.txt`), and was it a loop: review rounds, red–green steps? Compare with the previous run's history line. (evidence: `skill.run`, `review`)

## Not covered

No scenario exercises these yet; fast checks in `install.test.sh` cover only the text
of the skills. Each would be a scenario file with `in full run: no`, starting from the
scenario whose state it needs.

- A change that grows past small partway through `/spec`.
- A change too big for small, asked for as small, beyond its size line (`selection.md`
  checks the size it states).
- A repo that squash-merges with a blank message (/bootstrap's warning).
- A spec-reviewer BLOCKER sent back to the interview.
- A tracker other than GitHub Issues.

A run never has a real user: every question is answered by the model and every
confirmation approved, and the script merges each pull request unread.

## Run log

Newest first. One entry per run that was read: the history label, the result, what
reading found and what was done about it.

- **2026-12-19, `ec41638 local jobs2`** (confirms 6993e51 test-first from the plan,
  4021d65 local by default, 0283b90 break the code for a test that passed at once):
  31m, 63/78 checks, 9 blocked calls. Most misses come from two causes, not from the
  skills going wrong:
  - `small` had nothing to do (8 misses): new-capability had already chosen on its
    own (its D3) to put the Title in the error message, so /spec found the spec
    already said it, and wrote no plan. The scenario's request depends on what an
    earlier step happens to choose.
  - `shared-component` stopped before its record (6 misses), as it should: /spec
    002 wrote a wrong component Implementation line (the separator "escaped by
    `re.escape`"), the spec-reviewer didn't catch it, the acceptance-reviewer
    blocked it twice, and /build stopped instead of editing the spec.
  - Test first, in lane 1: both records copied `--test-first`'s counts; every test
    that passed at once (6) was seen failing with the code broken; no green without
    a red. But /build wrote some `Red:` lines only in the plan, not in chat (the
    trace counted 4 tests never seen failing, and 0 breaks), and it wrote the lines
    in forms the parsers miss: prose after a `Green:` line, two groups on one `Red:`
    line, `both fail with` for a break. In shared-component, `--test-first` listed
    tests as never seen failing that /build says it saw fail.
  - Blocked: `python3 -B -m unittest` 4 times. The break step's "run again from a
    clean start" made /build reach for `-B`, which the test command's rule doesn't
    cover. Also `python3 -c` twice.
  - wording: /spec measured before stating its size (1 of 4 /spec runs).
  - Budgets: full-change 8.1m of 8 (five breaks), shared-component 14.4m of 12 (two
    review rounds).

- **2026-12-19, `347656e+changes local jobs2 declined-permissions`** (the new
  scenario alone): 1m, 6/6 checks, 1 blocked call (a chained `ls … 2>&1`). The first
  try had 9 blocked calls: the harness gave the setup tools only to the scenario
  named `bootstrap`; now every `/bootstrap` step gets them. `/bootstrap` wrote no
  rules, still wrote the constitution and the trace hook, and its report says the
  rules were declined and each command will be asked for. Miss: it ran the dry run
  and went on without showing the rules or asking, so the decline shows only in the
  report. With no `gh` there are no deny rules, yet step 6 says to tell the user
  what they stop. Left for now: watch the next runs of this scenario.

- **2026-12-19, `72a5372 local jobs2`** (confirms ad455be and 72a5372): 25m, 75/79
  checks, 2 blocked calls. Every /spec stated its size before measuring (wording and
  small too); test first improved from 5 of 11 to 9 of 13 criteria seen failing.
  Misses:
  - `plan-removed` (shared-component) was a harness flake, not the skills: the
    record was there. Under `pipefail`, `git log … | grep -q` fails when grep exits
    before git has written everything (85 of 200 tries on that state). Fixed: no
    check pipes into `grep -q` (an install check keeps it so), and
    `install.test.sh` runs its checks without pipefail.
  - /build still has greens with no red: 001 AC2, 002 G1, AC1/AC6, AC3. In 001 it
    then wrote "Every Green line has a Red line … before it", which wasn't true, so
    the self-check alone doesn't hold. Left for now; the record's Process line
    ("31 of 37 tests seen failing first") claims more than the trace shows.

- **2026-12-19, `02c3219 local jobs2`** (first local run, two lanes): 26m against 34m
  for the GitHub run before it, 74/79 checks, 3 blocked calls (none for gh: the
  local rules have no gh rules). Both lanes ran start to finish; shared-component
  forked from full-change as soon as it was tagged. Every merge, plan, record and
  `all-merged` check passed without GitHub, so the no-pull-requests,
  no-tracker path works. Misses, all `trace-complete`:
  - The wording path required `pr.opened`, which a project without pull requests
    never has. Fixed: no path requires it.
  - /spec for wording and small still wrote the size line only in the final
    message, after editing (full-size changes stated it first). Now asked for in
    the reading step and at the start of each path.
  - /build 001 AC1: a green with no red. Fixed in ad455be (after this run started).
  Selection after the /spec change: 8/9, then `unsure` 2/2 on rerun (once it
  stopped without a size line, saying the read-only session couldn't edit).

- **2026-12-19, `5230587`** (confirms the fixes from the run below): 34m, 73/78
  checks, 10 blocked calls. Confirmed: `reviewers-ran` ok in every scenario; the
  trace counts every review round (spec-reviewer 8 rounds over 4 runs, BLOCKERs plan
  ×5, consistency ×3, components ×1); /retro 002 filed #81 with the `finding` label;
  3 of 4 /spec runs state their size before measuring (the miss is the wording run,
  which stated it only at the end); selection 9/9. Tokens about as before (/spec
  18.5k out/74k in/0.9M cache reads, /build 17.6k/72k/1.4M). The five misses are
  all `trace-complete`:
  - Trace: a `Red:` line for several tests at once ("4 `test_g2_*` tests fail")
    wasn't read, because it said "fail", not "fails". Fixed: both are read.
  - /build: 6 of 11 tested criteria have no `Red:` line at all, so the trace can't
    say they were seen failing: small's build wrote no Red or Green lines; 002's
    tasks 4, 6 and 7 went straight to Green; 001 AC1 likewise. Second run in a row:
    next to fix in /build.

- **2026-12-19, `e2a790a`** (first run of the plan hand-off, the trace and token
  counts): 31m, 71/78 checks, 12 blocked calls, every scenario within budget. Every
  plan was committed, built, recorded and removed; every PR merged; acceptance
  `done` BLOCKERs gone (one `proof`). Tokens per run fell against the e2e4 baseline:
  /spec 15k out/63k in/0.6M cache reads (was 27k/83k/1.3M), /build 18k/72k/1.9M
  (was 21k/97k/3M); shared-component is the costliest (build 35k/109k/4M, two
  review rounds each). Claude Code 2.1.353 now prints that the clone's allow rules
  are ignored as untrusted; `--settings` still applies them, so harmless. Found:
  - Harness: `reviewers-ran` greps the step output, which named no reviewer in
    full-change and small, though the trace has a `review` from each. Should read
    the trace.
  - Trace: a command chaining `check_specs.py --size` and `git commit` records only
    the measure (small: no `plan.committed`), and its reasons pick up later output
    (gh's help text). A second review round sent with SendMessage to the same
    reviewer isn't counted (002: trace 1 round each, records 2) — /retro 002 noticed.
  - /spec: every /spec still writes its size line only in the final message, after
    the measure (`out of order` in all four). The "before anything else" wording
    hasn't worked in two runs.
  - /build: greens without a red first: 001 AC1, AC2 (new-capability), 002 AC5;
    small's build wrote a `Red:` but no `Green:`.
  - Permissions: the package doesn't allow `gh label create` or `gh issue edit`, so
    /retro 002 filed #72 without the `finding` label. `python3 -c` blocked 6 times
    (ticking plan boxes, Unicode checks); /retro 002 proposes Edit and scripts instead.
  - selection.py 7/9: wording-hides-a-criterion and small-one-criterion stated
    full, with reasons that hold on the state this run leaves (the 50 limit is now
    in D3, the journey and the glossary's Slug). The cases need new requests.

  Done, not yet confirmed by a run: `reviewers-ran` reads the trace; the trace
  reads a measure and a commit in one command, keeps only the SIZE block's
  reasons, and counts a round resumed with SendMessage (its verdict comes in a task
  notification), with its own tokens; /spec writes the size line as a message of
  its own before any other step; /build ticks boxes with the Edit tool; the gh
  rules allow `gh label create` and /retro creates the `finding` label if missing;
  two new selection requests (9/9 after). Left as is: /build's missing reds and
  greens (watch the next run), ad hoc `python3 -c` checks (a user gets a prompt).

- **2026-12-19, `de7e8a7+changes steps 1..15`** (before scenarios; steps 1..15 are
  the eight scenarios in order): 41m, 15/15 checks, 26 blocked calls. Read for
  incidents only (this file didn't exist yet). Scripts in the temp folder were
  blocked by a `:*` rule that needs a whole word: fixed with a glob. Tick text with
  backticks in double quotes was blocked: /build now says single quotes. Both fixed
  in b9645b5, not yet confirmed by a run. Over budget (set after this run): small
  (4.0m) and shared-component (16.0m, of which 9.5m in /spec 002). This run used
  the user's own plugins and settings; later runs are isolated.
