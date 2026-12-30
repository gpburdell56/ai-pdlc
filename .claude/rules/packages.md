---
paths:
  - "*/.apm/**"
  - "*/apm.yml"
---

# Rules for every package in this repo

Each comes from something that went wrong or worked in `bootstrap`; `bootstrap/tests/e2e-runs.md` has the runs.

## What goes in

1. **Prove it beats plain Claude first.** Before building a feature, give plain Claude the same task. Write down before the run what result would justify the feature, and drop the feature if it falls short. Log the comparison in `docs/experiments.md`, also when plain Claude wins. Bootstrap cost about ten times plain Claude before anyone measured it, and much of it was then cut.
2. **Keep always-on text short.** Each always-on rule has a word limit that the package's checks enforce. Everything else is scoped to the files it is about, or read by the skill that needs it.
3. **A script for anything mechanical,** and its output says what to do next. Sessions followed a script's output where they skipped the same words in a skill.
4. **Stand alone.** A package doesn't need another package of this repo, and doesn't edit its files. If it works better next to one, its README says so.

## In someone's project

5. **Ask before anything leaves the project** (an issue, a message, an upload), and show the exact text first. The commits, branches and pull requests its README describes are the exception. Never merge into the default branch, delete the user's work or overwrite a file that is already there.
6. **Fit the permission rules.** Write each command as the package's allow rules list it: one per call, from the project's root, with no chain, `$(…)` or `python3 -c`. The allow rules hold only what the skills need. Refused commands were among the faults found most often.
7. **Say what happens when nobody can answer.** An assumed answer is marked where the user will see it. One that goes against a recorded reason is never assumed: the work stops there.

## Changing one

8. **Test in proportion.** Write a failing check before changing a script, or anything two files must agree on. Run a changed skill with a model before the release. Log what each run showed, and what was not tested.

Each package's checks and test tools are its own until a second package shows which parts are worth sharing.

## How a package is built with APM

[APM's guide](https://microsoft.github.io/apm/producer/create-a-package/) has the whole standard. This is what we rely on, checked by an install with APM 0.42.0:

| In the package | Installed for Claude Code as |
| --- | --- |
| `.apm/skills/<name>/SKILL.md`, with its `scripts/` and `assets/` | `.claude/skills/<name>/`, the same files |
| `.apm/instructions/<name>.instructions.md` | `.claude/rules/<name>.md` |
| `.apm/agents/<name>.agent.md` | `.claude/agents/<name>.md` |

- **`applyTo` decides when a rule loads.** It becomes the rule's `paths:`. Without it the rule is always on, so leave it out only on purpose (rule 2). APM's docs say always-on instructions go into `AGENTS.md`; the install puts them in `.claude/rules/`, so check again after an APM update.
- **Refer to files by their installed path,** such as `.claude/skills/<name>/scripts/<script>.py`: that is where they are when the skill runs.
- **`apm.yml`** needs `name` and `version` (`1.2.3`). Leave out `targets:`, so that the package installs for whichever agent the project uses. Keep `includes: auto`.
- **Only `.apm/` is installed into `.claude/`,** but the whole folder is downloaded into the project's `apm_modules/`. Keep what is only for this repo out of it, such as rules for maintainers.
- **A release is a tag** `<package>-v<version>`, equal to the version in `apm.yml`.
- **The checks install the package** into an empty repo and look at what arrives, as `bootstrap/tests/checks.py` does.
