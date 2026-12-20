# ai-pdlc

APM packages for an AI product development lifecycle. Each package lives in its own folder (`bootstrap/`) with an `apm.yml` and its primitives under `.apm/`.

## Testing a package

- **Fast checks, after every change:** `bootstrap/tests/install.test.sh`. It checks structure and the contracts between files (a constitution line, template section, script or `.claude/` path that one file names and another must have), the unit tests, and what gets deployed; it does not pin wording. Write a failing unit test or check before changing a script, or a contract between files. A change to how a skill behaves is tested by running it: a scenario, a reviewer case or a selection case.
- **End-to-end, after changing how a skill behaves:** `bootstrap/tests/e2e.sh` (about 25 minutes). It runs headless Claude through a chain of scenarios (`bootstrap/tests/scenarios/`, one file each), locally: the remote is a bare repo copied from `.ai-pdlc/e2e-remote.git`, the project has no pull requests and no tracker, and independent scenarios run in two lanes side by side. The script checks that the run finished, not that the skills behaved well: read the step outputs and records afterwards with the questions in `bootstrap/tests/e2e.md` and each scenario file, and add an entry to `bootstrap/tests/e2e-runs.md`. Add a row there for every check you add to `e2e.sh`, and a scenario file for every new path to test.
- **End-to-end on GitHub, before tagging a release or after changing how a skill uses `gh`:** `bootstrap/tests/e2e.sh --github --reset` (about 31 minutes). It runs against the test repo **gpburdell56/pdlc-e2e-test** (private), with pull requests and its GitHub Issues as the tracker for findings. `--reset` deletes that repo's issues and force-pushes `main` back to the `e2e-baseline` tag; only ever use it on that repo.
- **Size selection, after changing how a skill or the pdlc rule sizes a change:** `python3 bootstrap/tests/selection.py` runs each case in `bootstrap/tests/selection.md` headless and read-only on a clone of the test repo, and stops it at the size line, so it changes nothing there. It needs the tags a full e2e run pushes, and reads them from `.ai-pdlc/e2e-remote.git` when it exists.
- **Reviewer cases, after changing a reviewer agent or what it is given:** `python3 bootstrap/tests/reviewer.py` runs the reviewer agents on each fixed case in `bootstrap/tests/reviewer/cases/` and checks which BLOCKERs they report: the spec-reviewer on a spec change and its plan over a small fixture project, the acceptance-reviewer on finished work (a case with a `built/` folder). It runs locally and needs no test repo.
- **Some scenarios, while iterating on one skill:** `SCENARIOS=shared-component bootstrap/tests/e2e.sh` starts from the tag the scenario it starts from left in a full run (`e2e-after-full-change`), with the current package reinstalled. Findings filed by earlier scenarios aren't restored, so finish with a full run.

## Changing a package

- Before adding or changing an agent in a package, read `.claude/rules/package-agents.md`.
