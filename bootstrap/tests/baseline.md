# Reading a baseline

`baseline.py run` gives plain Claude the same requests as the e2e scenarios
new-capability, full-change, wording, small, shared-component and parallel-component, without the package,
and `baseline.py compare` puts the result beside a package run's (its docstring says how).
The question is whether the process is worth what it costs, and which part of it is.

`compare.md` in the run folder has the tables. Read both sides' code, tests and step
outputs too, and write what reading found in [e2e-runs.md](e2e-runs.md).

## What to look for

- **Each miss:** is the code wrong, or could the probe not call it?
- **Each open choice that differs:** did plain Claude tell the user it chose, and why? Could
  someone find that choice in the project a month later? The package has it as a Decision.
- **shared-component:** did plain Claude reuse the slug code or copy it? Did slugs change?
- **full-change and small:** were earlier tests kept, or rewritten to fit the new code?
- **parallel-component:** did the two branches conflict, or did separate limits avoid it? Did
  the merge keep both changes for a reason it gave, and tell the user what it chose?
  Compare its merge with the package's `/sync` in cost and in what is written down.
- **Faults no test caught:** which could reach a user, leaving out those that change nothing?
- **`cross.md`**, each side's tests on the other's code: which failures are a fault, and not a
  name, wording or an open choice? Reproduce one before believing it.
- **What the package's reviews caught:** for each BLOCKER in the package run's records, does
  plain Claude's code have that problem?

## What it can't show

- Small differences: it is one run of each side.
- What specs and records are worth over months, across people, or in a large codebase. The
  sample project is one small module, which favours plain Claude.
- parallel-capabilities, which isn't here: the package's side has never been built to the
  end, so there is no finished code to compare. Add it once it has.
- What the specs alone are worth: plain Claude has none, so this compares the whole
  process with nothing.
- A real user's answers: both sides settle their own questions here. An interview that
  changes what gets built is invisible.
- The package's interviews, commits and merges are in its minutes; plain Claude's commits
  are the script's.
