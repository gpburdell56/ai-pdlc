---
paths:
  - "*/.apm/**"
  - "*/apm.yml"
---

# Rules for every package in this repo

Each comes from something that went wrong or worked in `bootstrap`; `bootstrap/tests/e2e-runs.md` has the runs.

## What goes in

1. **Prove it beats plain Claude first.** Before building a feature, give plain Claude the same task. Write down before the run what result would justify the feature, and drop the feature if it falls short. Bootstrap cost about ten times plain Claude before anyone measured it, and much of it was then cut.
2. **Keep always-on text short.** Each always-on rule has a word limit that the package's checks enforce. Everything else is scoped to the files it is about, or read by the skill that needs it.
3. **A script for anything mechanical,** and its output says what to do next. Sessions followed a script's output where they skipped the same words in a skill.
4. **Stand alone.** A package doesn't need another package of this repo, and doesn't edit its files. If it works better next to one, its README says so.

## In someone's project

5. **Ask before anything leaves the project** (an issue, a message, an upload), and show the exact text first. The commits, branches and pull requests its README describes are the exception. Never merge into the default branch, delete the user's work or overwrite a file that is already there.
6. **Fit the permission rules.** Write each command as the package's allow rules list it: one per call, from the project's root, with no chain, `$(…)` or `python3 -c`. The allow rules hold only what the skills need. Refused commands were among the faults found most often.
7. **Say what happens when nobody can answer.** An assumed answer is marked where the user will see it. One that goes against a recorded reason is never assumed: the work stops there.

## Changing one

8. **Test in proportion.** Write a failing check before changing a script, or anything two files must agree on. Run a changed skill with a model before the release. Log what each run showed, and what was not tested.

A new package has `apm.yml`, `.apm/` and `tests/` in its own folder. Its checks and test tools are its own until a second package shows which parts are worth sharing.
