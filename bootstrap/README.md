# bootstrap

Sets up a repository for the AI PDLC: **Idea → Spec → Build → Retro**, with spec-driven development and test-driven development.

## Install

```sh
apm install <owner>/ai-pdlc/bootstrap#bootstrap-v0.2.0
```

If the repo has no `.claude/` or `CLAUDE.md` yet, add `--target claude` (the package doesn't restrict targets, so APM needs to detect or be told which agent you use).

Then, in Claude Code, run `/bootstrap` once. It asks which issue tracker to use for open problems (findings), if any, creates `specs/constitution.md`, `specs/glossary.md` and `specs/README.md`, interviews you for the project's principles and first glossary entries, and adds `@specs/constitution.md` to your `CLAUDE.md`, all on a `pdlc/bootstrap` branch with a pull request for you to merge. It never overwrites existing files.

## What gets installed

| Primitive | Name | What it does |
| --- | --- | --- |
| Skill | `/bootstrap` | One-time setup of `specs/` and the constitution |
| Skill | `/idea` | Interviews you about the problem and its domain (actors, inputs, outputs, edge cases, error states), then starts the change's plan in `specs/plans/` on a spec branch, for an existing capability or a new one |
| Skill | `/spec` | Creates or revises the living `spec.md` (user journey, Given/When/Then criteria, decisions, implementation) or a shared component spec, keeps the glossary in step, validates the result, checks for duplicate plans and open findings, and writes the plan `/build` works from, with a task checklist; commits both on the spec branch and opens a draft pull request |
| Skill | `/build` | Works each plan against the current spec, red → green → refactor, on the plan's branch, ticking its checklist; its last commit deletes the plan and records what was done, and it marks the pull request ready for you to merge |
| Skill | `/retro` | Reads the records in git, writes `retros/YYYY-MM-DD.md`, files the round's findings once you agree, proposes edits to the constitution (this project) or the package (every project) |
| Instruction | `pdlc` | Always-on PDLC rules (`.claude/rules/pdlc.md`), the same in every project: order of authority, principles, default spec limits and the base definition of done |
| Instruction | `coding` | Always-on coding rules (`.claude/rules/coding.md`): spec first, TDD, simplest implementation, validate untrusted input at boundaries, no committed secrets, least privilege |
| Instruction | `specs` | Path-scoped rules for files under `specs/**` |
| Instruction | `grill` | How `/bootstrap`, `/idea` and `/spec` interview the user (`.claude/rules/grill.md`, scoped to `specs/**`): one question at a time with a recommended answer, until no branch is open |
| Agent | `spec-reviewer` | Independent, read-only review of a spec change and its plan; `/spec` calls it before committing them (`.claude/agents/`) |
| Agent | `acceptance-reviewer` | Independent, read-only review of finished work against its plan and the coding rules; `/build` calls it before its last commit |

All skills are user-invoked only (`disable-model-invocation: true`). The agents only report; the skill that calls them acts on the findings. No MCP servers; one hook, for the trace (below), which you can turn off. Rules are installed to `.claude/rules/`; the package never writes `AGENTS.md` or changes `CLAUDE.md` (only `/bootstrap` adds one import line). `/bootstrap` also offers permission rules for `.claude/settings.json`, so you aren't asked to approve every git, pull request and tracker command the skills run: it shows them first, only adds, and its deny rules stop Claude from merging pull requests and deleting issues. The package's scripts (`check_specs.py`, `trace.py` and two `/bootstrap` helpers) use the Python standard library only. Don't run `apm compile` for this package: it would generate `AGENTS.md` from the rules.

## Workflow

Diamonds are decisions, rounded boxes are skills you run, double-edged boxes are subagents, and the green hexagon is your merge: the skills create branches, commit, push and open pull requests, but never merge. The reviewer subagents are read-only and get only the files and the plan, never the author's reasoning. Each interview follows the `grill` rule: one question at a time with a recommended answer, until no question is open.

```mermaid
flowchart TD
    start(["New work"]) --> setup{"specs/ set up?"}
    setup -- no --> boot("/bootstrap<br/>grounding interview: principles,<br/>actors, terms; pull request<br/>on pdlc/bootstrap, you merge it")
    boot --> size
    setup -- yes --> size{"Size of the change?<br/>Claude states it;<br/>when unsure, full"}

    size -- full --> idea("/idea<br/>domain interview: actors, inputs,<br/>outputs, edge cases, error states;<br/>starts the plan on spec/NNN-change")
    idea -- "/spec NNN continues on it" --> interview
    size -- small --> branch{"/spec NNN<br/>unmerged spec branch<br/>for this capability?"}
    size -- wording --> wording("/spec NNN<br/>branch, edit, validate,<br/>check_specs.py --size")
    wording --> wordpr["Commit, push, open a pull request:<br/>no plan, no review"]
    wordpr --> merge
    branch -- yes --> stack["Stack: branch from it"]
    branch -- no --> fresh["Branch spec/NNN-change<br/>from the default branch"]
    stack --> interview
    fresh --> interview("build interview: components,<br/>architecture, testability")

    interview --> shared{"Does a second capability need<br/>behaviour another one has?"}
    shared -- yes --> component["Extract a shared component;<br/>update the specs under Used by"]
    shared -- no --> write
    component --> write["Write or revise spec.md"]
    write --> validate["Validate: check_specs.py,<br/>then the rules in specs.md"]
    validate --> unsettled{"A choice the<br/>interview didn't settle?"}
    unsettled -- yes --> interview
    unsettled -- no --> measure{"check_specs.py --size:<br/>bigger than stated?"}
    measure -- "yes: switch to full" --> interview
    measure -- no --> specrev[["spec-reviewer"]]
    specrev --> blockers{"BLOCKERs?"}
    blockers -- "unsettled choice" --> interview
    blockers -- "wording, ids, links" --> validate
    blockers -- none --> file["Commit the spec and the plan,<br/>push, open a draft pull request"]

    file --> build("/build NNN<br/>on the plan's branch:<br/>red, green, refactor for each task")
    build -. "problem outside the plan" .-> finding["Finding: line,<br/>filed later by /retro"]
    build --> accrev[["acceptance-reviewer"]]
    accrev -- "BLOCKER, up to 2 rounds" --> build
    accrev -- ready --> close["Last commit deletes the plan,<br/>its message is the record;<br/>pull request marked ready"]
    close --> merge{{"You merge the pull request:<br/>spec, tests and code together"}}
    close --> more{"More plans to build<br/>for the capability?"}
    more -- yes --> build
    more -- "no, once merged" --> retro("/retro NNN<br/>reads the records in git; files the<br/>findings once you agree; proposes changes<br/>to the constitution or the package;<br/>pull request on retro/NNN-date")

    classDef agent fill:#eef,stroke:#447;
    classDef you fill:#efe,stroke:#474;
    class specrev,accrev agent;
    class merge you;
```

## Requirements

Git, Claude Code and Python 3 for the scripts. Pull requests through the `gh` CLI are optional: without them the skills tell you which branch to merge. An issue tracker is optional and holds only findings: GitHub Issues through the `gh` CLI, or Jira, Linear or another tracker through its MCP server. `/retro` shows you the round's findings before filing them; without a tracker it keeps them in the retro.

## Principles

- One spec per capability, kept indefinitely. It holds the current state only; each change's tasks are in its plan on its branch, the record of each change is in its commit messages, open problems are `finding` issues in your tracker, and history is in git. Each spec stays within the size limits (defaults in the `pdlc` rule, tuned in the constitution); `/spec` proposes a split when it doesn't.
- `/build` always reads the spec's current version.
- The process fits the change. A **wording** change is edited and validated with no plan; a **small** change (one criterion; no decision, glossary, component or constitution change) goes straight to `/spec NNN <change>` with a short interview; anything else is **full**. Claude states the size up front, and `check_specs.py --size` checks it against the actual diff before committing.
- Every behaviour change starts with a failing test.
- Rules shared by every project live in the package and update with it; `specs/constitution.md` holds only this project's facts and added rules, and may tighten the package rules but never contradict them. When two layers disagree, the higher one wins: package rules, constitution, glossary, component specs, capability specs, tests, code.
- Approvals happen in conversation; `/retro` proposes but never applies changes to shared rules.
- The tracker holds only `finding` issues. Planned work is the open `spec/*` branches, each carrying its plan, so the process works the same on any tracker, or none, and with or without pull requests.
- The session log is the one record of how work was done. Skills state their decisions on fixed lines rather than recording them a second time, and the trace is derived from the log, so it can't disagree with what happened; what the team needs from it goes into commits and the build record.

## The trace

`/bootstrap` turns on a trace unless you opt out: a `SessionEnd` hook in `.claude/settings.json` runs `.claude/skills/retro/scripts/trace.py`, which reads the session's log when it ends and keeps events about the work in `.ai-pdlc/trace.jsonl` (ignored by git, on your machine only). The events are the sizes stated and measured, review verdicts and BLOCKER rules, tests seen failing and passing, workarounds, refused tool calls, scripts written on the fly, plans committed, findings, pull requests opened, and time and tokens per skill run and per review; never file contents or command output. The skills state their decisions on fixed lines (`Size:`, `Red:`, `Green:`, `Workaround:`, `Finding:`) so they can be read back. The events each skill and size must produce are listed in `.claude/skills/retro/events.md`.

- `trace.py summary --since <date>` gives the counts `/retro` uses for its Process section; `trace.py check` lists, for each skill run, the steps its path requires that the trace doesn't show.
- What the whole team needs is in git: `/spec`'s commit message has the size and the spec review, and `/build`'s last commit message has the review, the **Process** line, workarounds and findings, so `/retro` works from them on any machine. Each trace run names its branch, so `/retro` can tell which changes the trace covers.
- Opt out for the whole project with `python3 .claude/skills/bootstrap/scripts/trace_setup.py --off`, or for yourself alone with `{"env": {"AI_PDLC_TRACE": "off"}}` in your `.claude/settings.local.json`.
- The hook runs in sessions started at the repository root.

## Developing

Run `apm run test` (or `tests/install.test.sh`) after every change. It checks the skills' frontmatter and links, installs the package into a throwaway repo, confirms what gets deployed, and runs the scripts' unit tests (`python3 -m unittest discover -s tests -p 'test_*.py'`: the link checker, the trace, permissions and the test tools). Write a failing check here before changing the package.

Three slower tests run headless Claude:

- `tests/reviewer.py`, after changing a reviewer agent or what it is given: runs the reviewer agents on fixed cases in `tests/reviewer/cases/` and checks which BLOCKERs they report: the spec-reviewer on a spec change and its plan over a small project, the acceptance-reviewer on finished work. Runs locally.
- `tests/selection.py`, after changing how a change is sized: runs each case in `tests/selection.md` read-only and stops at the size line.
- `tests/e2e.sh`, before a release (below).

Each saves its session logs to a run folder in `.ai-pdlc/runs/` at the repo root.

Before adding or changing an agent, read [`.claude/rules/package-agents.md`](../.claude/rules/package-agents.md): when a check deserves its own agent, and the conventions every agent follows.

`apm run e2e-local` (`tests/e2e.sh`) runs headless Claude through a chain of scenarios in `tests/scenarios/`, one change of each size and then a second capability that should share a component with the first, on a local bare repo with no pull requests and no tracker, two lanes at once. Before tagging a release, run `apm run e2e` (`tests/e2e.sh --github --reset`): the same scenarios against a throwaway GitHub repo (default `gpburdell56/pdlc-e2e-test`, override with `E2E_REPO`), with pull requests and GitHub Issues, deleting that repo's issues and force-pushing its `main` back to the `e2e-baseline` tag first. Only point it at a private test repo. The checks say the run finished, not that the skills behaved well: read the run with the questions in `tests/e2e.md` and add an entry to its Run log.

## License

MIT
