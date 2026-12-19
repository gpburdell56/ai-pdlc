# Proposal: a plan file hands work from /spec to /build; the tracker holds only findings

Status: agreed, 2026-12-19. Nothing here is built yet.

## Problem

Each spec change is a tracker issue today. The issue does several jobs at once: the plan
`/build` works from, its checklist, the record of what was done (closing comment), and
the thing `/retro` reads. That ties every skill to the tracker: `/spec` files, `/build`
ticks, comments and files findings mid-task, `/retro` reads closed issues, and the trace
must recognise `gh` commands. Projects on another tracker, or without pull requests,
get a weaker process, and a build stops for approvals to file findings.

## Decisions

1. **Decided: the tracker holds only `finding` issues.** No work issues. Planned work is
   the open `spec/*` branches and their pull requests.
2. **Decided: `/build` doesn't file findings.** It writes each on a fixed line when it
   finds it, `Finding: <what you saw> — <how to reproduce>`, and lists them in the record.
   `/retro` shows the round's findings to the user and files them in one batch, after
   checking the open ones for duplicates.
3. **Decided: a plan file is the hand-off.** `/spec` writes it, the spec-reviewer reviews
   it, `/build` works from it and ticks its tasks.
4. **Decided: the plan is committed on the spec branch,** in the same commit as the spec
   change, so it crosses sessions, machines and people; a build that stops resumes from
   its ticked boxes; and `/retro` can compare the plan as filed with the plan as finished.
5. **Decided: plans live in `specs/plans/`, named after their branch:**
   `spec/001-cap-length` → `specs/plans/001-cap-length.md`. Unique per change, so
   stacked branches each carry their own; works for component changes. `/build` deletes
   its plan in its last commit, so plans never stay in the default branch's files.
6. **Decided: the record of each change is the message of `/build`'s last commit,**
   repeated in the pull request description when there is one:

   ```
   Build 001: cap slugs at 50 characters

   Review: acceptance-reviewer 2 rounds, ready (BLOCKERs: proof ×1)
   Process: 3 tasks; 3 of 4 tests seen failing first (1 passed at once); 0 workarounds
   Workarounds: none
   Findings:
   - slugify accepts None and raises TypeError — slugify(None)
   Plan: removed specs/plans/001-cap-length.md
   ```

7. **Decided: `/spec`'s commit message carries its size and review,** and the plan path.
   The commit that adds the plan marks the spec change (replacing the issue's **Spec
   change** line):

   ```
   Spec 001: cap slugs at 50 characters

   Size: full — replaces D2 and adds AC5, AC6
   Spec review: 2 rounds, ready (BLOCKERs: criteria ×1)
   Plan: specs/plans/001-cap-length.md
   ```

8. **Decided: `/retro` reads git, not pull requests or closed issues:** the build and spec
   records, `git log -p` of the spec and of the plan, code history; the open findings
   in the tracker; the local trace summary, matched to the records by branch (trace
   `skill.run` events record the branch from the session log), with its coverage stated
   ("the trace covers 3 of 5 changes"); and the user's two answers.
9. **Decided: the plan template is the issue template, trimmed.** Goal; Context (Size,
   specs, glossary, **Stacks on**, findings this change fixes); Acceptance criteria and
   Decisions by id; Where to work; How to work; Tasks; Definition of done; Out of scope.
   No Branch line (the file name says it), no Spec change line (the commit that adds the
   plan), no Spec review line (the commit message).
10. **Decided: duplicates.** `/spec` already looks for unmerged `spec/NNN-*` branches; it
    reads their plans to see whether one covers the change (then it amends that plan on
    that branch), and checks open findings this change fixes (listed in the plan's
    Context; the record says `Closes #N` for each, which closes them on merge where the
    host supports it, and `/retro` closes the rest).
11. **Decided: the trace reads plans, records and fixed lines, not `gh` or `issue.py`.**
    `plan.committed` (replaces `issue.filed`/`issue.updated` for `/spec`) and
    `build.recorded` come from the `git commit` whose message has a `Plan:` line (decisions
    6 and 7), read from the session log (`-m` text, a heredoc, or the `-F` file the session
    wrote); `task.ticked` from commits that tick the plan; `finding` from `Finding:` lines;
    `issue.filed` from `/retro`'s `Filed: <link>` line; `pr.opened` from `Pull request:
    <link>`. Required: `/spec` ends `review` → `plan.committed`; `/build` ends `review` →
    `build.recorded`; `pr.opened` is no longer required.
12. **Decided: `/bootstrap`** still asks for a tracker, now only for findings ("none" is
    fine: `/retro` then lists findings in the retro file). It warns if the repo
    squash-merges with the pull request title only as the message, which would drop the
    record from the default branch. `issue.py` and the `gh issue` permission rules
    `/build` needed go; `/retro` keeps `gh issue create/list`.
13. **Decided: `/spec` opens a draft pull request** for a small or full change, right after
    it pushes the spec and plan (with pull requests only): the description gives the size,
    the spec review and a link to the plan, and for a stacked change starts with "Merge
    after #N". Planned work is visible where the team looks, and teammates can comment on
    the spec and plan before the build. `/build` pushes to the same branch, replaces the
    description with the record and marks it ready (`gh pr ready`). A wording change still
    gets a ready pull request from `/spec`. e2e merges only pull requests that aren't
    drafts.
14. **Decided: `idea.md` goes; `/idea` starts the plan.** `/idea` creates the branch and
    commits `specs/plans/<branch>.md` with the idea (problem, domain, deferred questions);
    `/spec` turns the same file into the plan. One temporary file per change; each pending
    idea is its own branch and plan; no `git rm` of `idea.md`.
15. **Decided: findings name their capability in the title,** such as `001-slugs:
    slugify(None) raises TypeError` (or `component <name>: …`); `finding` is the only label
    the project needs. No `spec:NNN-slug` or `component:<name>` labels.

## What changes

- **pdlc rule:** principle 2 (the tracker holds findings; plans hand work over; history
  is in git), the authority list (plans have no authority, like ideas and retros),
  branches and stacking (Stacks on lives in the plan), the base definition of done.
- **specs rule:** `specs/plans/` is the one place tasks may be written, and only on a
  spec branch.
- **check_specs.py:** ignores `specs/plans/` in links and in `--size`.
- **/spec:** drafts the plan instead of an issue; the reviewer reviews it; commits spec
  and plan together with the message in 7; no filing step, no tracker write.
- **/build:** finds its plan from the branch and the draft pull request from it; ticks it and commits; `Finding:` lines;
  the record in its last commit (6), which deletes the plan; pull request repeats it.
- **/retro:** sources in 8; files the findings; the retro template's sections read from
  the records.
- **spec-reviewer (decided: it reviews the plan):** reads the plan from the branch in `git diff -- specs/`, not from the prompt; its `issue` rule becomes `plan` (self-contained, every changed criterion and guarantee with its tasks, size, by reference, small ordered tasks); it also checks the plan's file name matches the branch and that the findings it claims to fix are open; the reviewer test's `issue.md` becomes a plan under `changes/specs/plans/`; **acceptance-
  reviewer:** gets the plan text instead of the issue.
- **Templates:** `plan-template.md` replaces `issue-template.md`.
- **Trace:** events.md and trace.py per 11; `skill.run` records the branch.
- **e2e:** checks that count and read issues move to plans and commit records
  (`issue-filed` → `plan-committed`, `closed-by-merge` → `plan-removed`,
  `review-result`, `workarounds`, `process-lines` → the build record); findings filed
  by `/retro`.
- **README:** workflow diagram and principles.

## Costs and risks

- The team sees planned work only as open branches and pull requests, not in the tracker.
- A squash merge configured to use the pull request title drops the records; `/bootstrap`
  warns.
- A large rewrite across skills, agents, rules, templates and tests, done before the
  full e2e run, which then tests it.
