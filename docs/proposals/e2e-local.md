# Proposal: run the e2e test locally, and its scenarios in parallel

Status: built, 2026-12-19 (02c3219); first local run 26 minutes, see the Run log in `bootstrap/tests/e2e.md`.

## Problem

A full run (`bootstrap/tests/e2e.sh --reset`) takes about 31 minutes and needs the one
GitHub test repo, so only one run at a time, and each run resets that repo. The aim is
a faster run for iterating on the package, without giving up the GitHub run before a
release.

## Where the time goes

From run `20261219-1533-e2e-e2a790a` (31 minutes):

| Scenario | Minutes | Starts from |
|---|---|---|
| bootstrap | 0.8 | baseline |
| new-capability | 5.3 | bootstrap |
| full-change | 5.2 | new-capability |
| wording | 0.5 | full-change |
| small | 3.2 | wording |
| retro-001 | 1.7 | small |
| shared-component | 10.5 | retro-001 |
| retro-002 | 2.3 | shared-component |

- **GitHub calls inside the sessions** (gh, push, fetch, pull): 1.5 minutes in all.
  The harness's own GitHub work (reset, clone, merging pull requests, tags) adds a
  minute or two more. The rest is the model working.
- **Chaining one after the other:** all eight scenarios run in a row. shared-component,
  the longest at 10.5 minutes, waits for wording, small and retro-001 (5.4 minutes)
  though it needs only what full-change leaves.

So **local mode alone saves about 3 minutes (10%)**. The real speed-up comes from
running scenarios that don't depend on each other at the same time, and that is only
practical locally: one GitHub repo can't hold two runs at once.

## Proposal

### Step 1: local mode, `E2E_REMOTE=local`

- The remote is a bare git repo in a temp folder, cloned from the test repo's
  `e2e-baseline` tag once (or kept in `~/.cache`). No `gh`, nothing on GitHub changes,
  no `--reset` needed: each run starts from a fresh bare copy.
- The run tells `/bootstrap` the project has **Pull requests: none** and **Issue
  tracker: none**. The package already supports both: `/spec` and `/build` name the
  branch to merge instead of opening a pull request, and `/retro` keeps findings in
  the retro under **Open findings**. This is the "no pull requests, no tracker" path
  that "Not covered" in `e2e.md` lists, so local mode tests it.
- The harness plays the user by merging with `git merge --no-ff`, oldest branch
  first, any skill branch with no `specs/plans/*.md` (a branch whose plan is still
  there isn't built yet, like a draft pull request).
- Local versions of the checks that use `gh`:
  - `all-merged`: no unmerged skill branch is left.
  - `permission-rules`: the rules have no `gh` rules.
- The `e2e-after-<scenario>` tags go to the bare repo, so `SCENARIOS=` works locally too.

### Step 2: scenarios in parallel, `--jobs N`

- Run each scenario as soon as the one it starts from is done, each in its own clone
  of the bare repo, forked from the `e2e-after-<starts from>` tag.
- Change shared-component's `starts from` from retro-001 to full-change. It then runs
  alongside wording → small → retro-001. Critical path: bootstrap, new-capability,
  full-change, shared-component, retro-002 = about 24 minutes, against 31 now; with
  local mode, about 21. Out-of-run scenarios (stacked) fork from their tags the same way.
- What changes in what's tested: retro-002 no longer sees retro-001's retro, and
  shared-component no longer sees the wording and small changes to 001. Neither is
  what those scenarios are about.
- Fix before running two at once: run folder names are to the minute (add seconds),
  and the history label should name the remote (`local` or the repo).
- `--jobs` defaults to 2: each job is a Claude session, and rate limits bound how
  many help.

### What stays on GitHub

The GitHub run stays the check before a release, and after any change to how the
skills use `gh`: draft pull requests, `gh pr ready`, the `Filed:` and `Pull request:`
lines, the `finding` label, the gh permission rules, and the squash-merge warning.
Local mode doesn't exercise any of those.

## Open questions

1. Is about 20 minutes worth the extra harness code? Partial runs from tags
   (`SCENARIOS=`) already give a fast loop for one skill.
2. Should local mode be the default, with `E2E_REMOTE=github` before a release, or the
   other way round?
