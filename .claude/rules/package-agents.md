---
paths:
  - "bootstrap/.apm/agents/**"
---

# Adding or changing an agent in a package

Agents ship in `bootstrap/.apm/agents/<name>.agent.md` and install to `.claude/agents/<name>.md` in a consumer repo.

## When a check deserves its own agent

Make an agent only when all of these hold:

- **It judges work Claude just produced** in the same session: a spec, a plan, code and tests, or a finished change and its records.
- **Its review must not be anchored** on the author's reasoning. The author reads its own wording as clear and its own tests as sufficient; a fresh agent that sees only the files does not.
- **Neither a script nor the user does it better.** A check that a script can make reliably belongs in a script (like `check_specs.py`). A choice that is the user's to make stays with the user.

Keep these in the main session:

- **Mechanical checks:** scripts, run by the skill.
- **Work that needs the context in progress:** the red–green–refactor loop, drafting a spec with the user.
- **Decisions the user approves:** scope, glossary entries, splits, filing findings.
- **Reflection with the user:** `/retro` asks the user its questions in the main session and passes their answers word for word; the `retro-reviewer` only reads the records.

Prefer adding a check to an existing agent over a new agent. Every agent costs time and tokens on every run of its skill.

## Conventions

- **Name:** a role noun in lowercase with hyphens that says what it judges (`spec-reviewer`, `acceptance-reviewer`). Not the name of a skill, and not one that overlaps a built-in command such as `/code-review`.
- **One caller:** exactly one skill calls it, at one fixed step (the `acceptance-reviewer` has three: `/build`, `/sync` for a merge, and the always-on `change` rule at the end of a one-step change, which need the same checks of tests and specs). Its `description` names that skill and step, allows a run when the user explicitly asks for that review, and says never on your own initiative. Claude Code reads the description to decide whether to delegate, so it is the guard against starting the agent at other times.
- **When it runs is policy:** list the review point in principle **Independent review** in `pdlc.md`. Projects may add review points or rounds in their constitution, never remove one.
- **Read-only:** `tools: Read, Grep, Glob, Bash`, never Write or Edit. The body limits Bash to running tests, checkers and read-only git commands, and says it never edits files, commits or changes the issue tracker. The skill passes it what it needs (such as the plan's path, or the open findings it read) in the prompt, so it needs no tracker access.
- **No anchoring:** the calling skill passes only files, the plan and data it read (such as open findings), never its own reasoning.
- **Report format:** an agent that gates a step reports one line per finding, `BLOCKER|SUGGESTION <rule> <file>:<line> <what is wrong> → <fix>`, with the rule names listed in the agent, then `VERDICT: ...`, and reports only problems. One that gates nothing and reports what a change taught (`retro-reviewer`) reports `FINDING` and `PROPOSAL` lines instead, then its text, then `VERDICT: <counts>`.
- **The skill acts on the report:** it files FINDINGs once the user agrees, and it fixes BLOCKERs (in `/build`, each as its own red–green–refactor step), applies the suggestions it agrees with, and lists the rest for the user. It stops after a fixed number of rounds and tells the user what is left.
- **Fallback:** if the agent can't be started, the skill does the review itself from `.claude/agents/<name>.md` and says it wasn't independent.
- **Record:** if the result matters later, the skill writes it where `/retro` reads it: the commit message record of the change.

## Tests

- Add failing checks to `bootstrap/tests/checks.py` first. The agent loop there checks every file in `.apm/agents/`: name, description, read-only tools, the never-edit line, the report format, and that a skill calls it with a fallback. Add checks for what the new agent must examine, and an install check that it deploys to `.claude/agents/`.
- List the agent in `bootstrap/README.md` ("What gets installed") and in the principle **Independent review** in `.apm/instructions/pdlc.instructions.md` if it is a review step.
- Allow the `Agent` tool in `bootstrap/tests/e2e.py` (already done) and add an end-to-end check that the calling step used it.
