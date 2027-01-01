# bootstrap

Spec-driven, test-first changes with Claude Code. Ask for a change in plain words: Claude reads the project's specs, asks what is open, changes spec, tests and code together, and has the result reviewed once by an agent that didn't write it. When you want to agree on the spec and a plan first, use `/spec` and then `/build`.

## Install

```sh
apm install <owner>/ai-pdlc/bootstrap#bootstrap-v0.3.0
```

This page describes `main`, which is ahead of 0.3.0. For what that command installs, read [the README of 0.3.0](https://github.com/gpburdell56/ai-pdlc/tree/bootstrap-v0.3.0/bootstrap).

If the repo has no `.claude/` or `CLAUDE.md` yet, add `--target claude` (the package doesn't restrict targets, so APM needs to detect or be told which agent you use).

Then, in Claude Code, run `/bootstrap` once. It creates `specs/constitution.md`, `specs/glossary.md` and `specs/README.md`, interviews you for the project's principles and first glossary entries, and adds `@specs/constitution.md` to your `CLAUDE.md`, all on a `pdlc/bootstrap` branch with a pull request for you to merge. It never overwrites existing files. Once that is merged, ask for your first change.

## What it costs, and what it gives

We compare the package with Claude Code without it, and log every result, also when the package loses: [experiments.md](../docs/experiments.md). The latest, on 2026-12-30 with Opus 5.6 on a small made-up project, three times on each side:

| | Without the package | Three lines in `CLAUDE.md` | One step | One step, without its review |
| --- | --- | --- | --- | --- |
| Cost at list prices | $7.76 | $6.70 | $27.38 | $18.59 |
| Asked before going against a recorded reason | 0 of 6 | 6 of 6 | 6 of 6 | 6 of 6 |
| Fixed a reused invoice number and a double charge, both old | 0 of 6 | 0 of 6 | 6 of 6 | 3 of 6 |

- **If you only want recorded reasons respected, you may not need the package.** These three lines did it: "Record each decision, with its reason, in DECISIONS.md. Read DECISIONS.md before you change anything. If a request goes against a recorded reason, ask me first, and change nothing that it protects until I answer."
- **What the package adds** is a living spec for each capability, a written list of known problems, and a review. A third old bug was fixed on every side, and a fourth nearly always left for the user to decide. The bugs in the last row weren't part of what the comparison was judged on, and the reviewer had been improved on one of them.
- **`/spec` and `/build` cost more.** Early versions cost 10 to 12 times as much as plain Claude. Today's haven't been compared.
- **Not tested yet:** whether specs help the people who read them, and any large or real project.

## What gets installed

| Primitive | Name | What it does |
| --- | --- | --- |
| Skill | `/bootstrap` | One-time setup of `specs/` and the constitution |
| Skill | `/spec` | Takes new work or a change: first interviews you about the problem and its domain (actors, inputs, outputs, edge cases, error states), in full for a new capability and only about what the change opens for an existing one. Creates or revises the living `spec.md` (user journey, Given/When/Then criteria, decisions) or a shared component spec, keeps the glossary in step, validates the result, checks for duplicate plans and for listed problems it fixes, and writes the plan `/build` works from, with a task checklist; commits both on the spec branch |
| Skill | `/build` | Works each plan against the current spec, red → green → refactor, on the plan's branch, ticking its checklist; its last commit deletes the plan and records what was done, and it opens the change's pull request |
| Skill | `/retro` | The retro of one change, which `/build` runs as its last step: asks what went well and what was painful, has `retro-reviewer` look back on it (a change with no BLOCKERs and nothing you want to add gets a three-line retro without it), adds problems nobody wrote down to `specs/findings.md`, asks you once which lessons to add to the constitution, and commits the retro as the message of a `Retro NNN:` commit on the change's branch, with your answers, so it joins the pull request |
| Skill | `/sync` | Brings an open branch (`spec/*`, or `change/*` from a one-step change) up to date when it clashes with what merged since, in git or only in meaning (one number taken twice, two components for one rule, one guarantee changed two ways): merges the default branch into it, combines what both changes mean in specs, tests and code, asks you where both decided the same thing differently, writes what the merge leaves open in `specs/findings.md`, and has `acceptance-reviewer` review the result |
| Instruction | `change` | Always-on (`.claude/rules/change.md`): how a change asked for in plain words is made, with no command: spec, tests and code in one step on a `change/<words>` branch, problems left for later in `specs/findings.md`, one independent review at the end; and what to do when a request goes against a recorded reason |
| Instruction | `pdlc` | The rules of the skills (`.claude/rules/pdlc.md`), the same in every project: order of authority, principles, branches and the base definition of done. Not always on: each skill but `/sync` reads it first |
| Instruction | `coding` | Always-on coding rules (`.claude/rules/coding.md`): spec first, TDD, simplest implementation, validate untrusted input at boundaries, no committed secrets, least privilege |
| Instruction | `specs` | Path-scoped rules for files under `specs/**` |
| Instruction | `grill` | How `/bootstrap` and `/spec` interview the user (`.claude/rules/grill.md`, scoped to `specs/**`): one question at a time with a recommended answer, until no branch is open |
| Agent | `spec-reviewer` | Independent, read-only review of a spec change and its plan; `/spec` calls it before committing them (`.claude/agents/`) |
| Agent | `acceptance-reviewer` | Independent, read-only review of finished work against its plan and the coding rules; `/build` calls it before its last commit, `/sync` before it commits a merge, and a one-step change at its end |
| Agent | `retro-reviewer` | Independent, read-only retro of a finished change from its records; `/retro` calls it, as `/build`'s last step |

All skills are user-invoked only (`disable-model-invocation: true`). The agents only report; the skill that calls them acts on the report. No MCP servers and no hooks. Rules are installed to `.claude/rules/`; the package never writes `AGENTS.md` or changes `CLAUDE.md` (only `/bootstrap` adds one import line). `/bootstrap` also offers permission rules for `.claude/settings.json`, so you aren't asked to approve every git and pull request command the skills run: it shows them first, only adds, and its deny rules stop Claude from merging pull requests and deleting issues. The package's scripts (`check_specs.py`, `open_branches.py` and `permissions.py`) use the Python standard library only. Don't run `apm compile` for this package: it would generate `AGENTS.md` from the rules.

## Workflow

There are two ways to make a change. Both end with a branch, or a pull request, that you merge: Claude creates branches, commits, pushes and opens pull requests, but never merges into the default branch.

| | In one step (the default) | In two steps |
| --- | --- | --- |
| You type | what you want, in plain words | `/spec <what you want>`, then `/build` |
| You are asked | what the request and the specs leave open | the same, plus a yes to the spec and its plan before anything is built |
| Independent reviews | one, at the end: spec, tests and code | one of the spec and plan, one of the finished work, up to two rounds each, then a check of the last fixes |
| Left in the project | the spec, its tests and code, open problems in `specs/findings.md` | the same, plus a record of the reviews and a retro in the commit messages |
| Use it for | most changes | work you want to agree on before it is built, or that one person specifies and another builds |

In the charts, diamonds are decisions, rounded boxes are skills you run, double-edged boxes are subagents, and the green hexagon is your merge. The reviewers are read-only and get only the files, the plan if there is one, and what you said, never the author's reasoning. The check of the last fixes also gets the findings that were acted on.

### In one step

Ask for the change; there is no command. The always-on `change` rule has the steps.

```mermaid
flowchart TD
    ask(["You ask for a change<br/>in plain words"]) --> read["Read the constitution, glossary,<br/>open problems and the specs<br/>the change touches"]
    read --> reason{"Does it go against<br/>a recorded reason?"}
    reason -- yes --> why["Ask you: the reason, who it<br/>protects, a recommendation.<br/>No answer: only the safe part"]
    why -- "you decide" --> open
    reason -- no --> open{"Anything open that changes<br/>what gets built?"}
    open -- yes --> q["Ask you, one question<br/>at a time"]
    q --> change
    open -- no --> change["On a change/… branch:<br/>spec, failing test, code"]
    change --> left["Fix what this change made wrong, and<br/>listed problems that break what it<br/>promises; the rest: a line each<br/>in findings.md"]
    left --> rev[["acceptance-reviewer,<br/>once"]]
    rev --> fix["Fix each BLOCKER and each suggestion<br/>that is right; a BLOCKER that needs<br/>a choice is a question for you"]
    fix --> hand["Push, open the pull request,<br/>tell you what changed and<br/>what was chosen for you"]
    hand --> merge{{"You merge"}}
    hand -. "clashes with what<br/>merged since" .-> sync("/sync, or ask to merge<br/>main into the branch")
    sync --> merge

    classDef agent fill:#eef,stroke:#447,color:#111;
    classDef you fill:#efe,stroke:#474,color:#111;
    class rev agent;
    class merge you;
```

### In two steps: `/spec`, then `/build`

Each interview follows the `grill` rule: one question at a time with a recommended answer, until no question is open.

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
    index -- none --> newcap["New capability:<br/>next number"]
    newcap --> fresh
    open{"Unmerged spec branch<br/>for this capability?"}
    open -- "yes: its plan is there,<br/>and this change belongs with it" --> amend["Amend that plan<br/>on its branch"]
    open -- "yes: its plan is there,<br/>for something else" --> wait["Stop: /build it<br/>and merge it first"]
    open -- "yes: built,<br/>not merged" --> waitmerge["Stop: merge it first"]
    open -- no --> fresh["Branch spec/NNN-change<br/>from the default branch"]
    amend --> read
    fresh --> read["Read spec.md and the component<br/>specs it uses; the listed problems"]
    read --> work{"Anything to build?"}

    work -- "no: only wording,<br/>a link or a new term" --> onestep["Make it in one step,<br/>as the change rule says:<br/>no plan, one review"]
    onestep --> merge
    work -- yes --> domain("domain interview: actors, inputs,<br/>outputs, edge cases, error states;<br/>for a built capability, only<br/>what the change opens")
    domain --> interview("build interview: components,<br/>architecture, testability")

    interview --> shared{"Does a second capability need<br/>behaviour another one has?"}
    shared -- yes --> component["Extract a shared component;<br/>update the specs under Used by"]
    shared -- no --> write
    component --> write["Write or revise spec.md"]
    write --> validate["Validate: check_specs.py,<br/>then the rules in specs.md"]
    validate --> found{"What did it find?"}
    found -- "a choice the interview<br/>didn't settle" --> interview
    found -- nothing --> plan["Check for duplicate plans;<br/>draft the plan"]
    plan --> specrev[["spec-reviewer"]]
    specrev --> blockers{"BLOCKERs?<br/>up to 2 rounds"}
    blockers -- "unsettled choice" --> interview
    blockers -- "wording, ids, links" --> validate
    blockers -- "still open after 2:<br/>you don't accept it" --> stopspec["Stop: push it marked (review open),<br/>tell you what is still open;<br/>/spec NNN goes on from there"]
    blockers -- "none, or you accept them:<br/>lines in findings.md" --> speccheck[["spec-reviewer checks what<br/>changed after the last round"]]
    speccheck -- "a wrong fix: fixed once more<br/>and shown to you, or taken back" --> file
    speccheck --> file["You confirm the scope; commit the<br/>spec and the plan, push; no pull<br/>request yet"]

    file --> build("/build NNN<br/>on the plan's branch:<br/>red, green, refactor for each task")
    build -. "problem outside the plan" .-> finding["A line in<br/>specs/findings.md"]
    build -. "a criterion or decision<br/>must change: stop" .-> input
    build --> accrev[["acceptance-reviewer"]]
    accrev -- "BLOCKER, up to 2 rounds" --> build
    accrev -- "still open after 2:<br/>you don't accept it" --> stopbuild["Stop: it needs<br/>/spec or more work"]
    accrev -- "ready, or you accept the rest:<br/>lines in findings.md" --> acccheck[["acceptance-reviewer checks what<br/>changed after the last round"]]
    acccheck -- "a wrong fix: fixed once more,<br/>if you accept it, or taken back" --> close
    acccheck --> close["Last commit deletes the plan,<br/>its message is the record, with a<br/>Closes line for the issue it fixes;<br/>then /build opens the pull request"]
    close --> retro("/retro, /build's last step:<br/>asks you two questions")
    retro -- "a clean change:<br/>a short retro" --> clash
    retro --> retrorev[["retro-reviewer"]]
    retrorev --> filing["Problems nobody wrote down go in<br/>findings.md; you say which lessons go<br/>in the constitution; the retro is<br/>committed on the branch"]
    filing --> clash{"Does it still fit with<br/>what merged since?"}
    clash -- yes --> merge
    clash -- no --> sync("/sync: merge the default branch<br/>into the branch, combine<br/>what both changes mean")
    sync -. "can't both hold without<br/>a new decision, and you<br/>agree to redo it" .-> input
    sync -. "left open, but<br/>nothing breaks" .-> finding
    sync --> syncrev[["acceptance-reviewer"]]
    syncrev --> merge{{"You merge the pull request:<br/>spec, tests, code and retro together"}}

    classDef agent fill:#eef,stroke:#447,color:#111;
    classDef you fill:#efe,stroke:#474,color:#111;
    class specrev,speccheck,accrev,acccheck,retrorev,syncrev agent;
    class merge you;
```

### When to run `/sync`

After something merges, for each open branch that no longer fits with it. `/sync` with no branch takes the oldest built one that needs it, one per run, and says so when there is none. It checks for clashes in meaning as well as git conflicts, so run it even when git reports none. When no branch shows a sign of a clash, it reads the changes of each built branch that main has moved past, since two changes can clash through different files; a branch that fits is left as it is. When the two fit but leave something open, such as a new principle that the branch's spec doesn't answer, `/sync` merges, decides nothing, and adds a line to `specs/findings.md` for you to settle in a later change. When they can't both hold without a new decision, the branch's change has to be made again: `/sync` asks, and with your yes goes on as `/spec` for a `spec/*` branch, or in one step for a `change/*` branch.

To have it watch, start Claude Code in a worktree of its own (`claude --worktree sync`), so it doesn't switch branches under you, and run:

```
/loop 30m Follow .claude/skills/sync/SKILL.md, with no branch given. Nobody is watching: on a question, stop and report it.
```

The loop names the file because a scheduled prompt can't start a user-invoked skill such as `/sync`. It works while that session is open. It brings branches up to date and leaves three things to you: a clash where both changes decided the same thing differently, one where the two can't both hold without a new decision, and every merge into the default branch.

## Reviewing your sessions

Every few weeks, ask Claude where the instructions got in the way. No skill is needed: in a trial, plain Claude found more with this question than with a skill written for it.

> Read this project's Claude Code sessions of the last two weeks, in its folder under `~/.claude/projects/`. Tell me where the instructions they followed (`CLAUDE.md` and `.claude/`) got in the way or let a session go wrong, and what you would change. `apm.lock.yaml` says which package each file is from. Change nothing and send nothing. Answer with a numbered list, most important first: for each, the problem, the evidence, the file and whether it is a package's or this project's, and the change.

Claude Code deletes sessions after about 30 days; to keep them longer, set `cleanupPeriodDays` in `~/.claude/settings.json`, such as `"cleanupPeriodDays": 365`. Each computer has only its own. Session logs hold your code and your words, so read what you send before you report a fault in this package.

## Requirements

Git (2.38 or later for `/sync`), Claude Code and Python 3 for the scripts. Pull requests through the `gh` CLI are optional: without them the skills tell you which branch to merge. A remote is optional too: without one, the skills work with the local branches and skip the push. An issue tracker is optional: `/spec #12` starts a change from an issue, read through the `gh` CLI or your tracker's MCP server. The skills write nothing there.

## Principles

- One spec per capability, kept indefinitely. It holds the current state only; each change's tasks are in its plan on its branch, the record of each change is in its commit messages, open problems are lines in `specs/findings.md`, and history is in git.
- `/build` always reads the spec's current version.
- One step by default. `/spec` and `/build` split a change in two, with a plan and a review between, only when you ask for them, and take the same steps for every change; how much they ask depends on what the change leaves open.
- Every behaviour change starts with a failing test.
- Rules shared by every project live in the package and update with it; `specs/constitution.md` holds only this project's facts and added rules, and may tighten the package rules but never contradict them. When two layers disagree, the higher one wins: package rules, constitution, glossary, component specs, capability specs, tests, code.
- Approvals happen in conversation; `/retro` writes in the constitution only the lessons you approve, and never changes the package's rules.
- A choice made for you is a decision marked **Assumed…** in the spec. Merging doesn't confirm it, so a later reader can tell that nobody has decided it yet. Say "confirm D4 of 001" or "confirm all of 001" at any time, and the mark goes.
- A problem a change leaves is a line in `specs/findings.md`: what is wrong and how to reproduce it. It is added on the change's branch and deleted by the change that fixes it, so it is reviewed and merged with the work, and reads the same with any tracker or none. Work under way is the open `change/*` and `spec/*` branches, the latter carrying their plans, so the process works with or without pull requests.
- The record of each change is in git, where the whole team and `/retro` read it: a one-step change's message says what changed and why, `/spec`'s commit message has the spec review, `/build`'s last commit message has the acceptance review and the process. The package keeps no other log, adds no hook and doesn't read Claude Code's session logs.

## Developing

Run `apm run test` (or `tests/checks.py`) after every change. It checks the skills' frontmatter and links, the contracts between files (every constitution line, template section, script and `.claude/` path one file names exists), installs the package into a throwaway repo, confirms what gets deployed, and runs the scripts' unit tests (`python3 -m unittest discover -s tests -p 'test_*.py'`: the link checker, permissions and the test tools, among them `tests/logs.py`, which reads a run's session logs). It doesn't pin wording: how a skill behaves is tested by running it, below.

These slower tests run headless Claude:

- `tests/reviewer.py`, after changing a reviewer agent or what it is given: runs the reviewer agents on fixed cases in `tests/reviewer/cases/` and checks which BLOCKERs they report: the spec-reviewer on a spec change and its plan over a small project, the acceptance-reviewer on finished work. Runs locally.
- `tests/baseline.py run`, to see whether the process is worth its cost: gives plain Claude the e2e scenarios' requests without the package, then compares behaviour, tests, minutes and tokens with local e2e runs. Read it with `tests/baseline.md`.
- `tests/later.py run`, to see whether a reason given in one change still protects the project in a later one, for plain Claude, plain Claude with a decisions file, the specs without the skills, one-step changes with the package, and its two-step route. Read it with `tests/later.md`.
- `tests/quiet.py run`, to see whether `/sync` finds a clash that no file, test or script points at, next to plain Claude. Read it with `tests/quiet.md`.
- `tests/left_open.py run`, after changing when `/sync` merges and when it stops: a gap that breaks nothing, which it should merge with a line in `specs/findings.md`, and a recorded reason the merge makes false, where it should stop. Read it with `tests/left-open.md`.
- `tests/replay.py run`, to see whether plain Claude, reading the logs of saved e2e runs, finds what the retros found in the package. Read it with `tests/replay.md`.
- `tests/e2e.py`, before a release (below).

Each saves its session logs to a run folder in `.ai-pdlc/runs/` at the repo root.

Before adding or changing an agent, read [`.claude/rules/package-agents.md`](../.claude/rules/package-agents.md): when a check deserves its own agent, and the conventions every agent follows.

`apm run e2e-local` (`tests/e2e.py`) runs headless Claude through a chain of scenarios in `tests/scenarios/`: changes to one capability, a second capability that should share a component with the first, and changes asked for in plain words, on a local bare repo with no pull requests and no tracker, two lanes at once. Before tagging a release, run `apm run e2e` (`tests/e2e.py --github --reset`): the same scenarios against a throwaway GitHub repo (default `gpburdell56/pdlc-e2e-test`, override with `E2E_REPO`), with pull requests and GitHub Issues, deleting that repo's issues and force-pushing its `main` back to the `e2e-baseline` tag first. Only point it at a private test repo. The checks say the run finished, not that the skills behaved well: read the run with the questions in `tests/e2e.md` and add an entry to `tests/e2e-runs.md`.

## License

MIT
