# ai-pdlc

APM packages for an AI product development lifecycle. Each package lives in its own folder (`bootstrap/`) with an `apm.yml` and its primitives under `.apm/`.

## Testing a package

- **Fast checks, after every change:** `bootstrap/tests/install.test.sh`. Write a failing check here before changing a skill or template, then make it pass.
- **End-to-end, before tagging a release or after changing how a skill behaves:** `bootstrap/tests/e2e.sh --reset`. It runs headless Claude through the full cycle against the test repo **gpburdell56/pdlc-e2e-test** (private), using its GitHub Issues as the tracker. `--reset` deletes that repo's issues and force-pushes `main` back to the `e2e-baseline` tag; only ever use it on that repo. Read the step outputs and the issues afterwards: the script checks that the run finished, not that the skills behaved well.
- **Part of the cycle, while iterating on one skill:** `FROM=12 TO=14 bootstrap/tests/e2e.sh --reset` starts from the `e2e-after-11` tag a full run pushed, with the current package reinstalled. Issues from earlier steps aren't restored, so finish with a full run.

## Changing a package

- Before adding or changing an agent in a package, read `.claude/rules/package-agents.md`.
