---
name: retro
description: Run the retrospective of one change once it is built, before it merges, write specs/NNN-slug/retros/<change>.md on its branch, file its findings and propose improvements to the constitution and the package. /build runs it as its last step; use it when the user runs /retro.
disable-model-invocation: true
argument-hint: "[NNN or branch]"
---

# /retro — learn from each change

A retro looks back on one change, on its branch, once `/build` has written its record: `/build` runs these steps as its last one, in the same session. Run on its own, `/retro NNN` works on the capability's open `spec/NNN-*` branch whose plan `/build` has removed, or on the branch given in $ARGUMENTS. If there's none, say so: a change is ready for its retro once `/build` has written its record.

## 1. Ask

Ask the user two questions: what went well, and what was painful. They may skip them; then the answers are "not answered". Keep their words.

## 2. Review

If the constitution names an **Issue tracker**, list the open `finding` issues whose title starts with this capability's folder name (or `component <name>:`). Ask the `retro-reviewer` agent for the retro. Give it the branch, the plan's path and the commit that removed it, the user's answers word for word, and the open findings you listed (number and title), nothing else: it reads the records, the specs and the session counts itself, and you don't pass on your reasoning, so its retro isn't anchored on yours. If the agent can't be started, do the retro yourself from `.claude/agents/retro-reviewer.md`, and say in the retro that it wasn't independent.

## 3. Write `retros/<change>.md`

Create `specs/NNN-slug/retros/<change>.md`, `<change>` being the branch name without `spec/`, number included (`spec/001-length-cap` → `retros/001-length-cap.md`; for a component change, in the folder of the capability its branch is named after), from [assets/retro-template.md](assets/retro-template.md), with the agent's text for each section. Put each PROPOSAL under **Proposed changes** as a fenced diff, and say for a `package` one that it must be made in the package's own repo and released: edits to `.claude/` in this project are replaced on the next install.

**Do not edit `spec.md`, `specs/constitution.md`, `CLAUDE.md` or `.claude/`.** A human reviews and applies the proposals.

## 4. File the findings

The agent's FINDING lines are open problems no one has filed yet. Show them to the user in one list and file them in one batch once they agree. If the tracker has no `finding` label yet, create it first (on GitHub, `gh label list` and `gh label create finding`). File one issue each, labelled `finding`, titled `<NNN-slug>: <what's wrong>` (or `component <name>: <what's wrong>` for a component), with what was seen, how to reproduce it and the commit it came from, and list their links in the retro under **Open findings**. With no tracker, write them in the retro under **Open findings** instead. This is the only time a skill changes the tracker.

## 5. Commit

Commit only the retro file on the change's branch, with the message `Retro NNN: <the plan's title>`, and push it: it joins the change's pull request and merges with it. Never merge.
