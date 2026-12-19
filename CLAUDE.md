# ai-pdlc

APM packages for an AI product development lifecycle. Each package lives in its own folder (`bootstrap/`) with an `apm.yml` and its primitives under `.apm/`.

## Testing a package

- **Fast checks, after every change:** `bootstrap/tests/install.test.sh`. Write a failing check here before changing a skill or template, then make it pass.
- **End-to-end, before tagging a release or after changing how a skill behaves:** `bootstrap/tests/e2e.sh --reset`. It runs headless Claude through a chain of scenarios (`bootstrap/tests/scenarios/`, one file each) against the test repo **gpburdell56/pdlc-e2e-test** (private), using its GitHub Issues as the tracker for findings. `--reset` deletes that repo's issues and force-pushes `main` back to the `e2e-baseline` tag; only ever use it on that repo. The script checks that the run finished, not that the skills behaved well: read the step outputs and the issues afterwards with the questions in `bootstrap/tests/e2e.md` and each scenario file, and add an entry to its Run log. Add a row there for every check you add to `e2e.sh`, and a scenario file for every new path to test.
- **End-to-end while iterating, faster and off GitHub:** `E2E_REMOTE=local bootstrap/tests/e2e.sh --jobs 2` (about 20 minutes, against about 31 for the GitHub run). The remote is a local bare repo copied from `.ai-pdlc/e2e-remote.git`, the project has no pull requests and no tracker, and independent scenarios run side by side. It doesn't test the `gh` paths, so the GitHub run is still the check before a release.
- **Size selection, after changing how a skill or the pdlc rule sizes a change:** `python3 bootstrap/tests/selection.py` runs each case in `bootstrap/tests/selection.md` headless and read-only on a clone of the test repo, and stops it at the size line, so it changes nothing there. It needs the tags a full e2e run pushes.
- **Reviewer cases, after changing a reviewer agent or what it is given:** `python3 bootstrap/tests/reviewer.py` runs the spec-reviewer on each fixed case in `bootstrap/tests/reviewer/cases/` (a spec change over a small fixture project, and a drafted issue) and checks which BLOCKERs it reports. It runs locally and needs no test repo.
- **Some scenarios, while iterating on one skill:** `SCENARIOS=shared-component bootstrap/tests/e2e.sh --reset` starts from the tag the scenario it starts from left in a full run (`e2e-after-full-change`), with the current package reinstalled. Findings filed by earlier scenarios aren't restored, so finish with a full run.

## Changing a package

- Before adding or changing an agent in a package, read `.claude/rules/package-agents.md`.
