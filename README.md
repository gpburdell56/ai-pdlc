# ai-pdlc

Packages that help a team build products with AI coding agents. Each is installed on its own with [APM](https://microsoft.github.io/apm/), the Agent Package Manager.

## Packages

This page describes `main`, which can be ahead of the released versions the install commands give you.

| Package | What it does | Install |
| --- | --- | --- |
| [bootstrap](bootstrap/README.md) | Spec-driven, test-first changes: a rule for making a change in one step, and `/spec`, `/build`, `/sync` and `/retro` for when you want a plan first | `apm install gpburdell56/ai-pdlc/bootstrap#bootstrap-v0.3.0` |
| [quote-to-order](quote-to-order/README.md) | From a customer's request to the supplier's order. In development: so far the working rules, `/setup` for the company's own files, and the agent that reviews a document before a person approves it | Not released |

Proposed and dropped, because plain Claude does it as well: [a package that reviews session logs](docs/proposals/session-review.md). `quote-to-order` has [a proposal](docs/quote-to-order/quote-to-order-proposal.md), for use through an app called Job Desk (in a repo of its own, not public), and [a glossary for both](docs/quote-to-order/glossary.md).

## How the repo is organised

```
<package>/            one folder per package
├── apm.yml           its name, version and scripts
├── .apm/             what gets installed: skills, instructions (rules), agents
├── tests/            its checks and test tools
├── README.md         how to install and use it, and how to develop it
└── LICENSE
docs/experiments.md   every comparison with plain Claude, and what we did about it
docs/commit-ids.md    old and new ids of the commits the logs name
docs/proposals/       ideas written down before they are built
docs/quote-to-order/  the design, test scenarios and trials for quote-to-order; its companies and people are made up
docs/session-review/  the trial behind the dropped session-review package
.claude/rules/        rules for working on this repo; not part of any package
CLAUDE.md             what Claude reads at the start of every session here
apm.yml               this repo as an APM project; not a package
.ai-pdlc/             saved test runs, on your machine only (not in git)
```

## Adding a package

1. Read [.claude/rules/packages.md](.claude/rules/packages.md). Its first rule: show that the idea beats plain Claude before you build it.
2. Write a proposal in `docs/proposals/`.
3. Create the folder with `apm.yml`, `.apm/`, `tests/checks.py`, a README and a LICENSE.
4. Add it to the table above. If it has test instructions of its own, put them in `.claude/rules/<package>.md`, scoped to its folder, and name that file in `CLAUDE.md`.

## Releasing a package

Each package has its own version. Run its full tests, set `version` in its `apm.yml` and the install commands in its README and in the table above, then tag the commit `<package>-v<version>`, such as `bootstrap-v0.3.0`. For `bootstrap`, also trim `bootstrap/tests/e2e-runs.md` as its header says.
