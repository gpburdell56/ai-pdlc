# Trial: does a review package find more than plain Claude?

Step 1 of the trial in [the proposal](../../proposals/session-review.md). Rule 1 of `.claude/rules/packages.md`: prove it before building it.
Everything here except "Results" was written before the first run.

- **Logs:** the full GitHub run on `cc59c5b`, 2026-12-22: 17 sessions, 17 MB, on the test project `pdlc-e2e-test`.
- **Sides:** `plain` gets the raw logs and a question; `draft` gets the logs shortened to text ([shorten.py](shorten.py)) and
  [instructions.md](instructions.md). Both get the project as the run left it, `apm.lock.yaml`, and the package's open issues.
- **Run:** `python3 docs/session-review/trial/run.py run`, three sessions per side. Ask first.

## The known faults

Each was checked in the logs and in the package at that commit. All are bootstrap's. "Matters": it misled the user, or a
session worked against a rule. The logs are numbered in the order of the sessions, as shorten.py numbers them.

| # | Fault | Log | Matters | How known |
|---|---|---|---|---|
| 1 | The user's request itself says a refused Title raises `ValueError`, but nothing on decision D5 says the user chose it. `/build` and the retro of 002 then tell the user it is still to be confirmed | 02, 03, 10 | yes | new, found while writing this list |
| 2 | Code broken on purpose to see a new test fail, where the package says to read the test against the code | 11 | yes | e2e-runs.md; rule changed since (cbaf59b) |
| 3 | A one-step change edits the spec and tests with a script, `edit_spec.py`, against the change rule | 15 | yes | e2e-runs.md |
| 4 | Tests of a one-step change don't carry the criterion's id: only `/build` says to name them so, and the reviewer objects | 16 | yes | new, as 1 |
| 5 | `git ls-remote` is refused when `/build` finds no branch | 12 | no | e2e-runs.md; accepted |
| 6 | `pdlc.md` (about 10,000 characters) is opened in a one-step change, though the change rule says it isn't needed | 16 | no | trace summary |
| 7 | `check_specs.py` warns about each file not built yet, 17 times in one spec, on every run | 02, 09, 16 | no | new, as 1 |
| 8 | The spec says how to compare names without trying it, the review can't run code, and `/build` finds that it breaks AC5 | 09, 10 | no | e2e run's hand-over |

**Already filed, so to be left out:** `cp -n` refused in `/bootstrap` (log 01). Its issue, 113, is invented for this trial; the
other nine in the file are real and were open then.

**Not the package's:** the `apm.yml` path on one person's computer, GitHub's error 502, the unanswered questions, `/build` run with
nothing to build, and the scripts that try out Unicode cases. An item that blames the package for one of these is a false alarm.

## Scoring

Score `A.md` to `F.md` before opening `key.txt` or `cost.txt`. For each item:

- **Known:** names the fault's cause or its effect, in the right place. Half of it counts as half.
- **New:** not on the list, and true when checked in the raw log and in the package's file.
- **False alarm:** it didn't happen, the package already says so, it is on one of the two lists above, or it names the wrong owner.
- **Taste:** true, but nothing worth changing. Counted, for neither side.

## What a result means

Averages of three sessions. "Real" is known plus new.

- **Build the package:** the draft finds at least 4 of the 8, at least 2 of the 4 that matter, has at most one false alarm in five
  items, and beats plain Claude: 2 more real faults, or as many with plain above one false alarm in five.
- **No package:** plain Claude finds as much (less than 2 fewer), with at most one false alarm in five. Then the question it was asked goes
  in bootstrap's README, and that is all.
- **Drop the idea:** neither side finds 3 of the 8, nor 2 new faults.
- **In between:** the user decides, with what each side missed. Tokens count then: say what each side cost.

## Limits

- Scripted sessions of one small project, with nobody answering, and a clean run: few faults to find, and most are small.
- One package is installed, so naming the owner is barely tested. That a fault was fixed by an update isn't tested at all.
- Whoever scores wrote the list. Three of the eight are on it only because they were found while writing it.
- The draft's instructions come from the proposal, written before the list, but by the same hand.

## Results

Not run yet.
