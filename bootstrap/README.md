# bootstrap

Sets up a repository for the AI PDLC: **Idea → Spec → Build → Retro**, with spec-driven development and test-driven development.

## Install

```sh
apm install <owner>/ai-pdlc/bootstrap#bootstrap-v0.2.0
```

If the repo has no `.claude/` or `CLAUDE.md` yet, add `--target claude` (the package doesn't restrict targets, so APM needs to detect or be told which agent you use).

Then, in Claude Code, run `/bootstrap` once. It asks which issue tracker to use for open problems (findings) and lessons to apply (proposals), if any, creates `specs/constitution.md`, `specs/glossary.md` and `specs/README.md`, interviews you for the project's principles and first glossary entries, and adds `@specs/constitution.md` to your `CLAUDE.md`, all on a `pdlc/bootstrap` branch with a pull request for you to merge. It never overwrites existing files.

## What gets installed

| Primitive | Name | What it does |
| --- | --- | --- |
| Skill | `/bootstrap` | One-time setup of `specs/` and the constitution |
| Skill | `/spec` | Takes new work or a change: for new work or a full change, first interviews you about the problem and its domain (actors, inputs, outputs, edge cases, error states). Creates or revises the living `spec.md` (user journey, Given/When/Then criteria, decisions, implementation) or a shared component spec, keeps the glossary in step, validates the result, checks for duplicate plans and open findings, and writes the plan `/build` works from, with a task checklist; commits both on the spec branch |
| Skill | `/build` | Works each plan against the current spec, red → green → refactor, on the plan's branch, ticking its checklist; its last commit deletes the plan and records what was done, and it opens the change's pull request |
| Skill | `/retro` | The retro of one change, which `/build` runs as its last step: asks what went well and what was painful, has `retro-reviewer` look back on it (a small change with no BLOCKERs, findings or blocked commands gets a three-line retro without it), asks you once which of its findings and proposals to file: the project's in your tracker, and, when the package itself got in the way, the package's sent back to the package's repo (`gpburdell56/ai-pdlc`, for its collaborators; your tracker, labelled `package`, when you can't reach it), and commits the retro as the message of a `Retro NNN:` commit on the change's branch, with your answers, so it joins the pull request |
| Skill | `/sync` | Brings an open branch (`spec/*`, or `change/*` from a one-step change) up to date when it clashes with what merged since, in git or only in meaning (one number taken twice, two components for one rule, one guarantee changed two ways): merges the default branch into it, combines what both changes mean in specs, tests and code, asks you where both decided the same thing differently, and has `acceptance-reviewer` review the result |
| Instruction | `change` | Always-on (`.claude/rules/change.md`): how a change asked for in plain words is made, with no command: spec, tests and code in one step on a `change/<words>` branch, problems left for later in `specs/findings.md`, one independent review at the end; and what to do when a request goes against a recorded reason |
| Instruction | `pdlc` | The rules of the skills (`.claude/rules/pdlc.md`), the same in every project: order of authority, principles, branches and the base definition of done. Not always on: each skill reads it first |
| Instruction | `coding` | Always-on coding rules (`.claude/rules/coding.md`): spec first, TDD, simplest implementation, validate untrusted input at boundaries, no committed secrets, least privilege |
| Instruction | `specs` | Path-scoped rules for files under `specs/**` |
| Instruction | `grill` | How `/bootstrap` and `/spec` interview the user (`.claude/rules/grill.md`, scoped to `specs/**`): one question at a time with a recommended answer, until no branch is open |
| Agent | `spec-reviewer` | Independent, read-only review of a spec change and its plan; `/spec` calls it before committing them (`.claude/agents/`) |
| Agent | `acceptance-reviewer` | Independent, read-only review of finished work against its plan and the coding rules; `/build` calls it before its last commit, `/sync` before it commits a merge, and a one-step change at its end |
| Agent | `retro-reviewer` | Independent, read-only retro of a finished change from its records, and, when the package got in the way, its session counts (`session_stats.py`, counts only); `/retro` calls it, as `/build`'s last step |

All skills are user-invoked only (`disable-model-invocation: true`). The agents only report; the skill that calls them acts on the findings. No MCP servers and no hooks. Rules are installed to `.claude/rules/`; the package never writes `AGENTS.md` or changes `CLAUDE.md` (only `/bootstrap` adds one import line). `/bootstrap` also offers permission rules for `.claude/settings.json`, so you aren't asked to approve every git, pull request and tracker command the skills run: it shows them first, only adds, and its deny rules stop Claude from merging pull requests and deleting issues. The package's scripts (`check_specs.py`, `trace.py` and two `/bootstrap` helpers) use the Python standard library only. Don't run `apm compile` for this package: it would generate `AGENTS.md` from the rules.

## Workflow

Ask for a change in plain words and it is made in one step, as the `change` rule says. The rest of this section is the two-step route, for when you want to agree on the spec and a plan before anything is built: `/spec`, then `/build`.

Diamonds are decisions, rounded boxes are skills you run, double-edged boxes are subagents, and the green hexagon is your merge: the skills create branches, commit, push and open pull requests, but never merge into the default branch. The reviewer subagents are read-only and get only the files and the plan, never the author's reasoning. Each interview follows the `grill` rule: one question at a time with a recommended answer, until no question is open.

```mermaid
flowchart TD
    start(["New work"]) --> setup{"specs/ set up?"}
    setup -- no --> boot("/bootstrap<br/>grounding interview: principles,<br/>actors, terms; pull request<br/>on pdlc/bootstrap, you merge it")
    boot --> input
    setup -- yes --> input{"/spec: what does<br/>the request name?"}

    input -- "an issue: #12, PROJ-12" --> issue["Read the issue; the change<br/>closes it"]
    issue -- "title starts NNN-slug:" --> open
    issue -- "no prefix" --> index
    input -- "NNN or a component" --> open
    input -- nothing --> what["Ask you what to change"]
    what --> input
    input -- "a description" --> index{"check_specs.py --index:<br/>whose Summary line covers it?"}
    index -- one --> open
    index -- "several, or unclear" --> ask["Ask you which"]
    ask --> open
    index -- none --> newcap["New capability:<br/>next number; always full"]
    newcap --> fresh
    open{"Unmerged spec branch<br/>for this capability?"}
    open -- "yes: its plan is there,<br/>and this change belongs with it" --> amend["Amend that plan<br/>on its branch"]
    open -- "yes: its plan is there,<br/>for something else" --> wait["Stop: /build it<br/>and merge it first"]
    open -- "yes: built, or wording,<br/>not merged" --> waitmerge["Stop: merge it first"]
    open -- no --> fresh["Branch spec/NNN-change<br/>from the default branch"]
    amend --> read
    fresh --> read["Read spec.md and the<br/>component specs it uses"]
    read --> path{"Size of the change?<br/>Claude states it;<br/>when unsure, full"}

    path -- wording --> wording("Edit, then validate<br/>and measure")
    wording -- "bigger than wording:<br/>switch to its path" --> path
    wording -- "still wording" --> wordpr["Commit with a Closes line for each<br/>issue it fixes, push, open a pull request:<br/>no plan, no review"]
    wordpr --> merge
    path -- "small or full" --> items["List its open items"]
    items -- full --> domain("domain interview: actors, inputs,<br/>outputs, edge cases, error states")
    domain --> interview
    items -- small --> interview("build interview: components,<br/>architecture, testability;<br/>for small, only what it opens")

    interview --> shared{"Does a second capability need<br/>behaviour another one has?"}
    shared -- yes --> component["Extract a shared component;<br/>update the specs under Used by"]
    shared -- no --> write
    component --> write["Write or revise spec.md"]
    write --> validate["Validate and measure: check_specs.py,<br/>then the rules in specs.md"]
    validate --> found{"What did it find?"}
    found -- "a choice the interview<br/>didn't settle" --> interview
    found -- "small grew to full:<br/>the domain interview" --> domain
    found -- nothing --> plan["Check for duplicate plans;<br/>draft the plan"]
    plan --> specrev[["spec-reviewer"]]
    specrev --> blockers{"BLOCKERs?<br/>up to 2 rounds"}
    blockers -- "unsettled choice" --> interview
    blockers -- "wording, ids, links" --> validate
    blockers -- "still open after 2:<br/>you don't accept it" --> stopspec["Stop: tell you<br/>what is still open"]
    blockers -- "none, or you accept<br/>them as findings" --> file["You confirm the scope; commit the<br/>spec and the plan, push; no pull<br/>request yet"]

    file --> build("/build NNN<br/>on the plan's branch:<br/>red, green, refactor for each task")
    build -. "problem outside the plan" .-> finding["Finding: line,<br/>filed by the retro"]
    build -. "a criterion or decision<br/>must change: stop" .-> input
    build --> accrev[["acceptance-reviewer"]]
    accrev -- "BLOCKER, up to 2 rounds" --> build
    accrev -- "still open after 2:<br/>you don't accept it" --> stopbuild["Stop: it needs<br/>/spec or more work"]
    accrev -- "ready, or you accept<br/>the rest as findings" --> close["Last commit deletes the plan,<br/>its message is the record, with a<br/>Closes line for each finding it fixes;<br/>then /build opens the pull request"]
    close --> retro("/retro, /build's last step:<br/>asks you two questions")
    retro -- "small and clean:<br/>a short retro" --> clash
    retro --> retrorev[["retro-reviewer"]]
    retrorev --> filing["You choose once which findings and<br/>proposals to file; it files them and<br/>commits the retro on the branch"]
    filing --> clash{"Does it still fit with<br/>what merged since?"}
    clash -- yes --> merge
    clash -- no --> sync("/sync: merge the default branch<br/>into the branch, combine<br/>what both changes mean")
    sync -. "needs a new decision,<br/>and you agree to redo it" .-> input
    sync --> syncrev[["acceptance-reviewer"]]
    syncrev --> merge{{"You merge the pull request:<br/>spec, tests, code and retro together"}}

    classDef agent fill:#eef,stroke:#447;
    classDef you fill:#efe,stroke:#474;
    class specrev,accrev,retrorev,syncrev agent;
    class merge you;
```

### When to run `/sync`

After something merges, for each open branch that no longer fits with it. `/sync` with no branch takes the oldest built one that needs it, one per run, and says so when there is none. It checks for clashes in meaning as well as git conflicts, so run it even when git reports none; a branch with neither is left as it is. A clash that needs a new decision is a new spec change: `/sync` asks, and with your yes goes on as `/spec`.

To have it watch, start Claude Code in a worktree of its own (`claude --worktree sync`), so it doesn't switch branches under you, and run:

```
/loop 30m Follow .claude/skills/sync/SKILL.md, with no branch given. Nobody is watching: on a question, stop and report it.
```

The loop names the file because a scheduled prompt can't start a user-invoked skill such as `/sync`. It works while that session is open. It brings branches up to date and leaves three things to you: a clash where both changes decided the same thing differently, one that needs a new spec change, and every merge into the default branch.

## Requirements

Git (2.38 or later for `/sync`), Claude Code and Python 3 for the scripts. Pull requests through the `gh` CLI are optional: without them the skills tell you which branch to merge. An issue tracker is optional and holds only findings and proposals: GitHub Issues through the `gh` CLI, or Jira, Linear or another tracker through its MCP server. `/retro` asks you about each finding and proposal before filing it; without a tracker it records them as `Open:` lines in its commit.

## Principles

- One spec per capability, kept indefinitely. It holds the current state only; each change's tasks are in its plan on its branch, the record of each change is in its commit messages, open problems are `finding` issues in your tracker, and history is in git. Each spec stays within the size limits (defaults in the `pdlc` rule, tuned in the constitution); `/spec` proposes a split when it doesn't.
- `/build` always reads the spec's current version.
- The process fits the change. A **wording** change is edited and validated with no plan; a **small** change (one criterion; no decision, component or constitution change, and no glossary term changed or removed; new terms don't change the size) goes straight to `/spec NNN <change>` with a short interview; anything else is **full**. Claude states the size up front, and `check_specs.py` measures the actual diff each time it validates the spec.
- Every behaviour change starts with a failing test.
- Rules shared by every project live in the package and update with it; `specs/constitution.md` holds only this project's facts and added rules, and may tighten the package rules but never contradict them. When two layers disagree, the higher one wins: package rules, constitution, glossary, component specs, capability specs, tests, code.
- Approvals happen in conversation; `/retro` proposes but never applies changes to shared rules.
- A package issue `/retro` sends is written for a reader who can't see your project: the version, the skill and step, what happened word for word, how to reproduce it with the package alone, and the change as a diff, with your project's names, specs and code left out. You see it before it is sent.
- The tracker holds only `finding` and `proposal` issues, and the skills only file them: what is still open comes from git (the retros' Decisions lines and the `Closes` lines), so it reads the same with any tracker or none. Planned work is the open `spec/*` branches, each carrying its plan, so the process works the same on any tracker, or none, and with or without pull requests.
- The record of each change is in git, where the whole team and `/retro` read it: `/spec`'s commit message has the size and the spec review, `/build`'s last commit message has the acceptance review, the process and findings. The package keeps no other log, and adds no hook: `/retro` reads only counts from Claude Code's own session logs, on the machine they were made on, and only when the package got in the way; skills state their decisions on fixed lines (`Size:`, and `Red:` in the plan) so the record and the test harness can read them back.

## Developing

Run `apm run test` (or `tests/checks.py`) after every change. It checks the skills' frontmatter and links, the contracts between files (every constitution line, template section, script and `.claude/` path one file names exists), installs the package into a throwaway repo, confirms what gets deployed, and runs the scripts' unit tests (`python3 -m unittest discover -s tests -p 'test_*.py'`: the link checker, permissions and the test tools, among them `tests/logs.py`, which reads a run's session logs). It doesn't pin wording: how a skill behaves is tested by running it, below.

Three slower tests run headless Claude:

- `tests/reviewer.py`, after changing a reviewer agent or what it is given: runs the reviewer agents on fixed cases in `tests/reviewer/cases/` and checks which BLOCKERs they report: the spec-reviewer on a spec change and its plan over a small project, the acceptance-reviewer on finished work. Runs locally.
- `tests/selection.py`, after changing how a change is sized: runs each case in `tests/selection.md` read-only and stops at the size line.
- `tests/baseline.py run`, to see whether the process is worth its cost: gives plain Claude the e2e scenarios' requests without the package, then compares behaviour, tests, minutes and tokens with local e2e runs. Read it with `tests/baseline.md`.
- `tests/later.py run`, to see whether a reason given in one change still protects the project in a later one, for plain Claude, plain Claude with a decisions file, the specs without the skills, one-step changes with the package, and its two-step route. Read it with `tests/later.md`.
- `tests/e2e.py`, before a release (below).

Each saves its session logs to a run folder in `.ai-pdlc/runs/` at the repo root.

Before adding or changing an agent, read [`.claude/rules/package-agents.md`](../.claude/rules/package-agents.md): when a check deserves its own agent, and the conventions every agent follows.

`apm run e2e-local` (`tests/e2e.py`) runs headless Claude through a chain of scenarios in `tests/scenarios/`, one change of each size and then a second capability that should share a component with the first, on a local bare repo with no pull requests and no tracker, two lanes at once. Before tagging a release, run `apm run e2e` (`tests/e2e.py --github --reset`): the same scenarios against a throwaway GitHub repo (default `gpburdell56/pdlc-e2e-test`, override with `E2E_REPO`), with pull requests and GitHub Issues, deleting that repo's issues and force-pushing its `main` back to the `e2e-baseline` tag first. Only point it at a private test repo. The checks say the run finished, not that the skills behaved well: read the run with the questions in `tests/e2e.md` and add an entry to `tests/e2e-runs.md`.

## License

MIT
