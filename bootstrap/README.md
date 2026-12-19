# bootstrap

Sets up a repository for the AI PDLC: **Idea → Spec → Build → Retro**, with spec-driven development and test-driven development.

## Install

```sh
apm install <owner>/ai-pdlc/bootstrap#bootstrap-v0.2.0
```

If the repo has no `.claude/` or `CLAUDE.md` yet, add `--target claude` (the package doesn't restrict targets, so APM needs to detect or be told which agent you use).

Then, in Claude Code, run `/bootstrap` once. It asks which issue tracker to use for tasks and open problems, creates `specs/constitution.md`, `specs/glossary.md` and `specs/README.md`, interviews you for the project's principles and first glossary entries, and adds `@specs/constitution.md` to your `CLAUDE.md`. It never overwrites existing files.

## What gets installed

| Primitive | Name | What it does |
| --- | --- | --- |
| Skill | `/bootstrap` | One-time setup of `specs/` and the constitution |
| Skill | `/idea` | Interviews you about the problem and its domain (actors, inputs, outputs, edge cases, error states), then adds the idea to an existing capability or starts a new `specs/NNN-slug/` |
| Skill | `/spec` | Creates or revises the living `spec.md` (user journey, Given/When/Then criteria, decisions, implementation) or a shared component spec, keeps the glossary in step, validates the result, checks for duplicate issues, and files one self-contained issue with a task checklist |
| Skill | `/build` | Works the open issues against the current spec, red → green → refactor, ticking the checklist and closing the issue |
| Skill | `/retro` | Writes `retros/YYYY-MM-DD.md`, proposes edits to the constitution (this project) or the package (every project) |
| Instruction | `pdlc` | Always-on PDLC rules (`.claude/rules/pdlc.md`), the same in every project: order of authority, principles, default spec limits and the base definition of done |
| Instruction | `coding` | Always-on coding rules (`.claude/rules/coding.md`): spec first, TDD, simplest implementation, validate untrusted input at boundaries, no committed secrets, least privilege |
| Instruction | `specs` | Path-scoped rules for files under `specs/**` |
| Instruction | `grill` | How `/bootstrap`, `/idea` and `/spec` interview the user (`.claude/rules/grill.md`, scoped to `specs/**`): one question at a time with a recommended answer, until no branch is open |
| Agent | `spec-reviewer` | Independent, read-only review of a spec change and its drafted issue; `/spec` calls it before showing you the draft (`.claude/agents/`) |
| Agent | `acceptance-reviewer` | Independent, read-only review of finished work against its issue and the coding rules; `/build` calls it before closing the issue |

All skills are user-invoked only (`disable-model-invocation: true`). The agents only report; the skill that calls them acts on the findings. No hooks and no MCP servers. Rules are installed to `.claude/rules/`; the package never writes `AGENTS.md` or changes `CLAUDE.md` (only `/bootstrap` adds one import line). Don't run `apm compile` for this package: it would generate `AGENTS.md` from the rules.

## Workflow

Diamonds are decisions, rounded boxes are skills you run, double-edged boxes are subagents, and the green hexagon is your merge: the skills create branches, commit, push and open pull requests, but never merge. The reviewer subagents are read-only and get only the files and the issue, never the author's reasoning. Each interview follows the `grill` rule: one question at a time with a recommended answer, until no question is open.

```mermaid
flowchart TD
    start(["New work"]) --> setup{"specs/ set up?"}
    setup -- no --> boot("/bootstrap<br/>grounding interview:<br/>principles, actors, terms")
    boot --> size
    setup -- yes --> size{"Size of the change?<br/>Claude states it;<br/>when unsure, full"}

    size -- full --> idea("/idea<br/>domain interview: actors, inputs,<br/>outputs, edge cases, error states")
    idea --> branch
    size -- small --> branch{"/spec NNN<br/>unmerged spec branch<br/>for this capability?"}
    size -- wording --> wording("/spec NNN<br/>branch, edit, validate")
    wording --> wordpr["Commit, push, open a pull request:<br/>no issue, no review"]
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
    blockers -- none --> file["Commit the spec on the branch, push,<br/>file one issue after you approve"]

    file --> build("/build NNN<br/>on the issue's branch:<br/>red, green, refactor for each task")
    build -. "problem outside the issue" .-> finding["File a finding issue<br/>after you approve"]
    build --> accrev[["acceptance-reviewer"]]
    accrev -- "BLOCKER, up to 2 rounds" --> build
    accrev -- ready --> close["Closing comment; commit, push,<br/>open a pull request: Closes #N"]
    close --> merge{{"You merge the pull request:<br/>spec, tests and code together;<br/>the issue closes"}}
    merge --> more{"More open issues<br/>for the capability?"}
    more -- yes --> build
    more -- no --> retro("/retro NNN<br/>propose changes to the<br/>constitution or the package")

    classDef agent fill:#eef,stroke:#447;
    classDef you fill:#efe,stroke:#474;
    class specrev,accrev agent;
    class merge you;
```

## Requirements

An issue tracker Claude can reach: GitHub Issues through the `gh` CLI, or Jira, Linear or another tracker through its MCP server. Claude asks before filing issues, and `/build` asks once per session before updating or closing them.

## Principles

- One spec per capability, kept indefinitely. It holds the current state only; tasks, open problems and the record of changes are issues in your tracker, and history is in git. Each spec stays within the size limits (defaults in the `pdlc` rule, tuned in the constitution); `/spec` proposes a split when it doesn't.
- `/build` always reads the spec's current version.
- The process fits the change. A **wording** change is edited and validated with no issue; a **small** change (one criterion, no new decision, term or component) goes straight to `/spec NNN <change>` with a short interview; anything else is **full**. Claude states the size up front, and `check_specs.py --size` checks it against the actual diff before filing.
- Every behaviour change starts with a failing test.
- Rules shared by every project live in the package and update with it; `specs/constitution.md` holds only this project's facts and added rules, and may tighten the package rules but never contradict them. When two layers disagree, the higher one wins: package rules, constitution, glossary, component specs, capability specs, tests, code.
- Approvals happen in conversation; `/retro` proposes but never applies changes to shared rules.

## Developing

Run `apm run test` (or `tests/install.test.sh`). It checks the skills' frontmatter and links, installs the package into a throwaway repo, and confirms what gets deployed. Write a failing check here before changing the package. The link checker (`.apm/skills/spec/scripts/check_specs.py`) has its own unit tests in `tests/test_check_specs.py`, which the test script runs: each builds a small valid `specs/` folder and breaks one link.

Before adding or changing an agent, read [`.claude/rules/package-agents.md`](../.claude/rules/package-agents.md): when a check deserves its own agent, and the conventions every agent follows.

Before tagging a release, run `apm run e2e` (`tests/e2e.sh --reset`). It runs headless Claude through the whole cycle, then a second capability that should share a component with the first, against a throwaway GitHub repo (default `gpburdell56/pdlc-e2e-test`, override with `E2E_REPO`), deleting that repo's issues and force-pushing its `main` back to the `e2e-baseline` tag first. Only point it at a private test repo.

## License

MIT
