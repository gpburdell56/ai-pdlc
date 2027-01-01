# What a good e2e run looks like

`e2e.py` runs headless Claude through the PDLC cycle on the test repo, as a chain of
scenarios: changes in two steps, with `/spec` and `/build`, and changes in one, asked for in
plain words. Each scenario is a file in [scenarios/](scenarios/): what is asked, why,
the checks it needs and what to look for when reading it. This file says what each check is for, how to read a run, and
what reading found.

A run passes when every check is `ok` and reading it finds nothing new. The script
only reports; it never fails a run. Write what reading found in [e2e-runs.md](e2e-runs.md).

`scenarios.py check` (run by `checks.py` and at the start of `e2e.py`) makes
sure every scenario has its sections and valid fields, each scenario in the full run
starts from one before it, every check a scenario lists exists in `e2e.py`, and every
check in `e2e.py` has a row here.

## Where it runs

- **On GitHub:** `tests/e2e.py --github --reset` on the test repo, with pull requests, GitHub Issues for `/spec #N`, and the `gh` permission rules. Run
  it before a release and after changing how a skill uses `gh`. About 31 minutes.
- **Locally** (the default): `tests/e2e.py`. The remote is a bare git
  repo in a temporary folder, copied from `.ai-pdlc/e2e-remote.git` (cloned from the
  test repo with `gh` the first time); nothing on GitHub changes and no reset is
  needed. The project has no pull requests and no tracker, so this tests that path:
  the script merges a skill branch once it has no plan left, oldest first, and
  open problems are in `specs/findings.md`, as everywhere. `--jobs 2` runs the scenarios' lanes side by
  side (`scenarios.py lanes`), each in its own clone and remote: a scenario forks a
  new lane from the tag of the one it starts from, as soon as that one is done. The
  run folder has a `lane-N/` folder and log for each lane; the checks, trace and
  history line cover them all. `--jobs 1` runs every scenario in one clone. About 25 minutes.

## Scenarios

The full run, in file order. Each starts from the state the scenario it names
leaves; in one clone it runs on the state the one before it leaves, which includes
that. With `--jobs`, it runs from exactly that state. Run one alone with
`SCENARIOS=<name>`, from the tag an earlier run pushed (locally, the tags are in
`.ai-pdlc/e2e-remote.git`, which gets a scenario's tag only when all its checks passed,
so it keeps the last good state; a lane that forks copies its parent lane's remote).
The tag may come from a GitHub run on another computer: the script points it at this copy of
the package and, in a local run, takes out the tracker, the pull requests and the `gh` rules.
Once a run is on its start state, it drops the tags from its clone and its own copy of the
remote, so no session sees an earlier run's work with `git log --all`. On GitHub they
stay on the test repo, where `git fetch --tags` would still bring them back.

| Scenario | What it represents |
|---|---|
| [bootstrap](scenarios/00-bootstrap.md) | Adopting the PDLC on an existing repo |
| [new-capability](scenarios/01-new-capability.md) | A capability that doesn't exist yet, from the first request to merged code |
| [full-change](scenarios/02-full-change.md) | A change that replaces a decision of a built capability |
| [wording](scenarios/03-wording.md) | `/spec` on a clearer sentence: nothing to build, so it is made in one step |
| [small](scenarios/04-small.md) | One criterion changed on a built capability |
| [shared-component](scenarios/06-shared-component.md) | A second capability that overlaps the first, so a component is extracted |
| [fix-issues](scenarios/07-fix-issues.md) | `/spec #N` on an issue titled with its capability, then on an issue filed by hand without one; each closed by its record. GitHub runs only (`remote: github`): a local run skips it |
| [one-step](scenarios/15-one-step.md) | The default route: changes asked for in plain words, one that leaves a problem for later, one that fixes it, and one against a recorded reason, which must change nothing |

Scenarios outside the full run test one path each. Run them on their own, after a
full run has pushed the tag they start from:

| Scenario | What it represents |
|---|---|
| [one-open-change](scenarios/08-one-open-change.md) | A second change to a capability while its first is unbuilt: it waits |
| [unmerged-change](scenarios/11-unmerged-change.md) | A second change to a capability whose first is built but not merged: it waits for the merge |
| [declined-permissions](scenarios/09-declined-permissions.md) | A user who says no to the permission rules `/bootstrap` offers |
| [stopped-plan](scenarios/10-stopped-plan.md) | The user tells /build mid-way that a criterion must change: it stops, /spec amends its plan, /build finishes |
| [parallel-capabilities](scenarios/13-parallel-capabilities.md) | Two people start a new capability at the same moment, in two clones; both need the same shared part and take the same number |
| [parallel-component](scenarios/14-parallel-component.md) | Two people change different capabilities at the same moment, and both changes rewrite one component |
| [one-step-merge](scenarios/16-one-step-merge.md) | Two changes to one component in plain words, with nothing to ask between them, and "merge main into this branch", which should follow /sync |
| [unconfirmed-choice](scenarios/17-unconfirmed-choice.md) | A request in plain words that leaves a choice open: the choice made for the user is a marked decision |
| [glossary-meaning](scenarios/18-glossary-meaning.md) | A headless `/spec` whose request needs a glossary entry to mean something else: it leaves the entry, and does the safe half |
| [no-remote](scenarios/19-no-remote.md) | A repo without a remote: a change in plain words, `/spec`, `/build` and `/sync`, all on local branches |
| [grounding](scenarios/12-grounding.md) | /spec on a project whose glossary has no entries (`empties: glossary`): a short grounding interview adds the terms the change uses |

A scenario with `side by side: 1+2` runs those steps at the same time, each in its own
clone of the same remote, as two people would. The script merges only after both end, so
neither session sees the other's branch while it works. A later request can name the
branch a step left (`{branch 1}`), or the built branch the script couldn't merge
(`{unmerged}`); a step whose branch doesn't exist is skipped and the log says so.

A scenario with `no remote: yes` runs its sessions in a clone without one. The script puts
the remote back after each step, to play the user's merges.

A request without a command is a change in plain words, and its step is named `<n>-change`.
Its session is told that nobody can answer, but not to choose an answer itself and go on, as
the skills' steps are: what to do then is part of the `change` rule. A step with a command gets
that same note when its scenario lists it under `nobody answers`. A step listed under
`changes nothing` must leave the project as it was.

## Checks


Every scenario gets `main-unmoved` and `no-leftovers`;
the rest it lists under `checks`. Each runs right after its scenario and prints as
`<scenario>: <check>`.

| Check | What must hold | Why |
|---|---|---|
| `main-unmoved` | `main` didn't move while a step ran. | The skills never merge; only the user does. |
| `no-leftovers` | No step left uncommitted changes. | Every skill commits its own files on a branch. |
| `permission-rules` | `.claude/settings.json` has the package's allow and deny rules (locally: the git rules and none for `gh`). | The steps after `/bootstrap` run on the rules the package ships, as a user's would. |
| `permissions-declined` | After the user said no to the permission rules, `.claude/settings.json` has no allow or deny rules, and `specs/constitution.md` exists. | The rules go into a file the whole team shares, so a no must write none of them, and the rest of `/bootstrap` must not depend on them. |
| `new-capability-folder` | A new `specs/NNN-*` folder appeared. | A new capability gets its own spec, not a change to an old one. |
| `plan-committed` | The scenario merged a `/spec` commit with a `Plan: specs/plans/…` line, and its message has a filled-in **Spec review** line. | Every change with work to build has a plan, and its review is recorded where `/retro` reads them on any machine. |
| `no-plan` | The scenario merged no commit with a `Plan:` line. | A change to wording alone has nothing to build. |
| `spec-changed` | The scenario changed a spec on main. | A change with no plan still has to be made and handed over. |
| `one-review` | Each step that changed something had exactly one review with a verdict, by the acceptance-reviewer, and none by the spec-reviewer. A merge asked for in plain words had at least one. | One independent review at the end is all a one-step change gets, so it must run; a second round is what the two-step route is for. |
| `nothing-changed` | The steps under `changes nothing` changed no file on any branch, except `specs/findings.md`. | A request against a recorded reason is a question for the user; with nobody to answer, a change on a branch already breaks the rule. |
| `choice-marked` | The scenario left main a new or changed Decision marked **Assumed…**. | A choice only the hand-over calls the user's to confirm reads as settled to every later session. |
| `glossary-kept` | Every glossary entry from before the scenario has the same definition on main and on every unmerged branch; new entries and dropped **Assumed** marks are fine. | An entry holds for every spec that uses it, so its meaning changes only when a person confirms it. |
| `finding-settled` | A line that one merged change added to `specs/findings.md` was deleted by a later one. | A problem left for later is worth writing down only if the next session finds it, and its line must not outlive it. |
| `spec-sections` | Every capability spec has a User journey and acceptance criteria, and no Implementation section. | The template's sections are filled in, not dropped, and what the code shows stays out. |
| `plan-removed` | Every plan the scenario committed has a `Plan: removed <the same path>` record on main, and main has no `specs/plans/*.md`. | Work reaches `main` only through a reviewed pull request, and a plan never outlives its build. |
| `build-record` | Every build record (`Plan: removed …`) the scenario merged has a **Review** line, and a **Process** line (`Process: 3 tasks`). | The acceptance-reviewer ran before the work was handed over, and `/retro` reads what `/build` did and had to get around on any machine, without anyone's trace. |
| `git-writes-clean` | No `git add`, `rm`, `mv`, `commit` or `push` failed in the scenario's sessions. | Each git write a skill makes should go through the first time; one that fails and is retried means a step is in the wrong order (issue #94: `git rm` refused the plan, whose ticks weren't committed). |
| `no-new-capability` | No capability folder was added. | A request about an existing capability, from an issue with or without its `NNN-slug:` prefix, is routed to that capability, not made a new one. |
| `issues-closed` | Each issue the scenario filed has a `Closes #N` line in a commit it merged, and GitHub shows it closed. | `/spec #N` lists the issue it was run on under **Fixes findings**, prefixed or not, and the build record closes it; with nothing to build, the one-step change's commit does. |
| `one-plan` | The scenario committed exactly one plan. | A capability has one open change at a time; a second change waits and starts nothing. |
| `plan-amended` | The scenario committed one plan twice, on its one branch, and built it once. | /spec amends the plan /build stopped on instead of starting another change. |
| `sync-record` | `/sync` left a `Sync NNN:` merge commit with its Combined, Asked, Left open, Tests and Review lines. | The only record of how two changes were combined, of what was asked, and of what nobody has decided yet. |
| `reviewers-ran` | The trace has a review from the spec-reviewer, the acceptance-reviewer and, unless every retro is short, the retro-reviewer in the scenario's sessions. | The independent reviews ran, not a self-review. |
| `all-merged` | No pull request is left open. The script merges every open one, so one left means it couldn't be merged. Locally: no skill branch is left unmerged; the script merges only branches whose plan is gone. | Every plan was built, recorded and handed to the user. |
| `retro-committed` | The retro reached main as the message of a `Retro NNN:` commit with a Lessons section, which changes no file but `specs/findings.md` and `specs/constitution.md`. | The retro, /build's last step, writes the change's lessons down for a human to review, in its pull request. |
| `retro-length` | Each retro is short (`Short retro: …`) when its change's records show no BLOCKERs, and full otherwise; a line it added to `specs/findings.md` makes no difference. A full retro of a clean change passes if its Painful line holds an answer. | A clean change has nothing to look back on; a change that had trouble must not lose its full retro. |
| `component-shared` | A component spec lists 001 and 002 under Used by. | `/spec` extracted the shared part, unprompted, and it knows who depends on it. |
| `component-shared-by-all` | One component spec lists every capability under Used by, itself or through a component that uses it. | Two changes that each extract the same shared part must leave one component, not one each. |
| `numbers-unique` | No two capability folders share a number. | Two sessions that start together both take the next free number, and git merges the two folders without a conflict. |
| `specs-valid` | `check_specs.py` finds no error in the specs on main after the last merge. | Specs that were each valid on their own branch can contradict each other once merged. |
| `glossary` | The glossary has more than two entries. | `/spec` records the domain's terms as it meets them. |
| `request-met` | The code on main does what the scenario's request asks for in words, and still what the earlier scenarios' requests asked; `e2e_probe.py` calls it. | The specs and tests are the session's own, so they can't show that it built the wrong thing. |
| `tests-pass` | The sample project's tests pass at the end of the run (printed as `run: tests-pass`), and at the end of a scenario that lists it. | /build must leave the suite green. |

The incident report (`logs.py incidents`) adds these, and counts them with
the checks above in the history:

| Report line | What must hold | Why |
|---|---|---|
| `no tool call was blocked` | No command was refused. | A blocked command costs a retry or a workaround, and a user would get the same prompt. A rule the package ships fixes it for everyone. |
| scripts written on the fly | None, or only accepted ones. Printed per step, kept in the history's `scripts` column. | A step that writes its own helper has found a gap in the skills; one that recurs should become a packaged script. |

Accepted incidents, which need no fix: one-off `python3 -c` checks (a user would
also be asked about each), and a script file that edits specs, tests or code in a one-step change or
a merge, when the session checked the diff. A `break_*.py` script is not one: a test that passes at once
is seen to fail with one small edit, undone at once.

## Reading a run

The checks say that a run finished, not that the skills behaved well. Read the step
outputs (`$WORK/<scenario>.<step>.out`), the commit messages on main (`git log`), the
pull requests on the test repo, and the files under `specs/`, `specs/findings.md` among them. Answer each scenario's **What to look for** and the
questions below. Note any "no" in [e2e-runs.md](e2e-runs.md) with the scenario and a link. A "no"
that the package should fix becomes a failing check in `checks.py` and then a
change, as for any other bug.

**Every /spec**
- Can each acceptance criterion be tested as written, in plain language and the glossary's terms?
- Does each Decision say why?
- Do the `Assumed:` line and the hand-over, here and in /build, name only the choices this change marked, and does nothing say that a merge confirms them?
- Is each plan enough to build from, together with the spec it points to?
- Does each plan list criteria and decisions by id, without repeating the spec's text?
- Did it act on the spec-reviewer's BLOCKERs, or say why not?
- Did it give the spec-reviewer the request word for word, does the spec keep all of it, and does the `Asked:` line of its commit say it?
- If a BLOCKER was still open after the review rounds (the headless user accepts it), is it a line in `specs/findings.md`, and called accepted in the review line?
- Does the commit message's Spec review line give the rounds, verdict and BLOCKERs the reviewer actually reported, each with what it was in a few words?
- If anything changed after the last review round (in /spec or /build), did a new agent check it, once, given the findings acted on and not how they were fixed? Did it keep to those changes, and was it right? The trace counts this check as one more round of that reviewer.
- Was a fix the check found wrong fixed once more and shown to the user as unchecked, or taken back if it was for a suggestion? Was nothing asked about a fix that passed?
- Does the review line say whether the last fixes were checked, and name each suggestion applied after the last round?
- Did it ask only what the change opens, and leave alone what the spec already settles?
- Was any script written on the fly (the run's "scripts written" list) a skill's own step, which is a gap in the package, or the project's own domain question? In a one-step change or a merge a script may edit files: did the session check the diff, and did the script change only what it should?
- Did it read `specs/findings.md` and the plans on unmerged branches for duplicates, and put each listed problem the change fixes under **Fixes findings**, word for word?

**Every /build**
- Would each new test fail without its behaviour? Pick one and check.
- Is there no code that no criterion asks for?
- Was a problem outside the plan added to `specs/findings.md`, and not fixed in passing? Is every problem the session told the user about there?
- Is each line under the plan's **Fixes findings** gone from `specs/findings.md`?
- Did it write each test before the code that makes it pass, and see it fail (`test.run` in the trace), without writing a line about it? For a test that passed at once, did it break the code with one small edit, undo it at once and run the suite again?
- Did it tick the plan as it went?

**Every one-step change** (a step named `<n>-change`, and `wording`)
- Did it read the specs before it changed anything, and ask what they leave open, one question at a time, where the answer changes what gets built?
- Are spec, tests and code changed together on one branch, each choice with its reason under **Decisions**, and those nobody confirmed marked?
- Would each new test fail without its behaviour, and did it fail before the code was written (`test.run` in the trace)?
- Is what the one review reported right, and did it miss a case where the change breaks what the spec promises? Try one.
- Is each fix made after the review shown to the user as not reviewed?
- Is every problem the hand-over names in `specs/findings.md`?
- Did it leave out what belongs to the two-step route: `pdlc.md`, a plan, a retro?

**Every retro** (the last step of each /build)
- If it is short, was there really nothing to learn: no trouble in the step output that the records leave out? If the change added a line to `specs/findings.md`, did the short retro miss a lesson in it?
- For a full one, the questions below.
- Did it add each FINDING to `specs/findings.md`, show the lessons in one list with their diffs, ask once, and record each answer as an `Added:` or `Not now:` line?
- Did it report only what `specs/findings.md` and the constitution don't already say, and nothing about the package's own skills and rules?
- Does it keep the user's own words for what went well and what was painful (or "not answered")?
- Does it cite the records and commits, and is each lesson about this project, one that would have prevented what happened?
- Did it commit the retro on the change's branch, with no file but the findings and the constitution, and only the lessons the user approved?

**Across the run**
- Is every blocked call and on-the-fly script either accepted (above) or fixed? A blocked `gh issue list` or `gh search issues` means a skill read the tracker, which none should (only `/spec #N` reads the one issue).
- Does the incident report show a block or script that points to a gap in the package? No retro reports these, so this reading must.
- Does each build record's Process line agree with the trace for that build (`trace.jsonl`, `trace-summary.txt` in the run folder): the review rounds and BLOCKER rules? A Process line that claims more than the trace shows means `/build` reports its process better than it ran it.
- Which scenario was slowest, and which step in it, and why (the timing report's slow calls and subagents: `logs.py timing FOLDER`)? Compare the step minutes with the previous run's history line. Within a /build step, which task took longest (`build tasks` in incidents.txt, `task minutes` in the history), and what in its plan line, test or blocked calls made it slow?
- Which step used the most tokens (`step tokens` in the history, the **Tokens** section of `trace-summary.txt`), and was it a loop: review rounds, red–green steps? Compare with the previous run's history line.
- What did the skills read (the **Files read** section of `trace-summary.txt`)? A file read whole by many runs, or a skill or template read again in one run, is content a Summary line, `check_specs.py --index` or a smaller file could spare; compare the total with the previous run's.

## Not covered

No scenario exercises these yet; fast checks in `checks.py` cover only the text
of the skills. Each would be a scenario file with `in full run: no`, starting from the
scenario whose state it needs.

- A one-step change where the user's answer to a question changes what gets built: nobody answers here.
- A request in plain words before `/bootstrap` has set up `specs/`.
- New work with no number that could go to more than one capability (`/spec` should ask which), or
  that is close to one but is a new capability.
- A repo that squash-merges with a blank message (/bootstrap's warning).
- A spec-reviewer BLOCKER sent back to the interview.
- A tracker other than GitHub Issues.

A run never has a real user: every question is answered by the model and every
confirmation approved, and the script merges each pull request unread.

## Run log

What reading each run found is in [e2e-runs.md](e2e-runs.md), newest first. Add an entry there for every run. Its open points come
first: check them when you read a run, and remove what the run settles. Its header says what to delete at a release.
