#!/usr/bin/env python3
"""The fast checks: structure, the contracts between files, decisions that must not
come back, the unit tests, and what APM deploys into a fresh consumer repo.

They don't pin wording: how a skill behaves is checked by running it (tests/e2e.py,
tests/reviewer.py).

Usage: tests/checks.py [workdir]    the consumer repo goes in workdir/consumer
                                    (default: a new temporary folder)
"""
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
S = PKG / ".apm" / "skills"
I = PKG / ".apm" / "instructions"
A = PKG / ".apm" / "agents"
AGENTS = ("spec-reviewer", "acceptance-reviewer", "retro-reviewer")
REPORTING = ("retro-reviewer",)  # agents that report what a change taught, and gate nothing
fails = 0


def check(name, ok):
    """Report one check; `ok` is a bool or a function that returns one."""
    global fails
    try:
        ok = ok() if callable(ok) else ok
    except Exception as e:  # a check that can't run has failed
        print(f"  FAIL {name} ({type(e).__name__}: {e})")
        fails += 1
        return
    print(f"  {'ok  ' if ok else 'FAIL'} {name}")
    fails += not ok


def text(path):
    return Path(path).read_text()


def files(*roots, suffixes=(".md", ".py")):
    """Every file under roots with one of these suffixes, bytecode caches left out."""
    for root in roots:
        root = Path(root)
        if root.is_file():
            if root.suffix in suffixes:
                yield root
            continue
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix in suffixes and "__pycache__" not in p.parts:
                yield p


def mentions(pattern, *roots, flags=re.I, suffixes=(".md", ".py")):
    """The files under roots whose text matches pattern."""
    rx = re.compile(pattern, flags)
    return [p for p in files(*roots, suffixes=suffixes) if rx.search(text(p))]


def frontmatter(path, key):
    m = re.search(rf"^{key}: (.*)$", text(path), re.M)
    return m.group(1) if m else None


def section(path, title):
    """The lines of a `## title` section, up to the next `## ` heading."""
    m = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", text(path), re.M | re.S)
    return m.group(1) if m else ""


def run(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def package_lint():
    print(f"== package lint ({PKG})")
    for d in sorted(p for p in S.iterdir() if p.is_dir()):
        skill = d / "SKILL.md"
        check(f"skill {d.name}: SKILL.md name matches folder", frontmatter(skill, "name") == d.name)
        check(f"skill {d.name}: has a description", bool(frontmatter(skill, "description")))
        check(f"skill {d.name}: user-invoked only", frontmatter(skill, "disable-model-invocation") == "true")
        for link in re.findall(r"\]\((assets/[^)]*)\)", text(skill)):
            check(f"skill {d.name}: link {link} resolves", (d / link).is_file())
    for agent in AGENTS:
        check(f"agent {agent}: exists", (A / f"{agent}.agent.md").is_file())
    skills_text = "\n".join(text(p) for p in files(S))
    for f in sorted(A.glob("*.agent.md")):
        agent = f.name[:-len(".agent.md")]
        desc, tools, body = frontmatter(f, "description") or "", frontmatter(f, "tools"), text(f)
        check(f"agent {agent}: name matches file", frontmatter(f, "name") == agent)
        check(f"agent {agent}: description says which skill calls it", bool(re.search(r"/(spec|build|sync)", desc)))
        check(f"agent {agent}: description allows an explicit user request, never self-starting",
              "user explicitly asks" in desc.lower() and "never on your own initiative" in desc.lower())
        check(f"agent {agent}: read-only tools (no Write or Edit)",
              tools is not None and not re.search(r"Write|Edit", tools))
        lines = ("FINDING", "PROPOSAL") if agent in REPORTING else ("BLOCKER", "SUGGESTION")
        check(f"agent {agent}: report format with {lines[0]}, {lines[1]} and VERDICT",
              all(w in body for w in lines + ("VERDICT",)))
        check(f"agent {agent}: named under Independent review in the pdlc rule",
              f"`{agent}`" in section(I / "pdlc.instructions.md", "Principles"))
        check(f"agent {agent}: a skill calls it and falls back when it can't start",
              f"`{agent}`" in skills_text and f".claude/agents/{agent}.md" in skills_text)
    apm = text(PKG / "apm.yml")
    check("apm.yml declares MIT license", "\nlicense: MIT\n" in apm)
    check("apm.yml does not restrict targets", not re.search(r"^targets:", apm, re.M))
    for r in ("change", "coding"):
        f = I / f"{r}.instructions.md"
        check(f"rule {r} applies everywhere (no applyTo)", f.is_file() and frontmatter(f, "applyTo") is None)
    for r in ("specs", "grill"):
        check(f"rule {r} is scoped to specs/**", frontmatter(I / f"{r}.instructions.md", "applyTo") == '"specs/**"')
    check("rule pdlc is loaded only for the work on a plan; every skill but /sync reads it first",
          frontmatter(I / "pdlc.instructions.md", "applyTo") == '"specs/plans/**"'
          and all("Read `.claude/rules/pdlc.md` first" in text(f) for f in S.glob("*/SKILL.md") if f.parent.name != "sync"))
    check("/sync does without the pdlc rule: it names the always-on change rule's Commands instead",
          "pdlc.md" not in text(S / "sync" / "SKILL.md")
          and "**Commands** in `.claude/rules/change.md`" in text(S / "sync" / "SKILL.md")
          and "\n## Commands\n" in text(I / "change.instructions.md"))
    # The maintainer rules load for any package's files, and CLAUDE.md names them for a package not started yet.
    for name, glob in (("packages", "*/.apm/**"), ("package-agents", "*/.apm/agents/**"), ("bootstrap", "bootstrap/**")):
        check(f"maintainer rule {name} exists, is scoped to the files it is about, and CLAUDE.md names it",
              lambda: re.search(rf'^paths:\n  - "{re.escape(glob)}"$', text(PKG.parent / ".claude" / "rules" / f"{name}.md"), re.M)
              and f".claude/rules/{name}.md" in text(PKG.parent / "CLAUDE.md"))
    readme = section(PKG / "README.md", "What gets installed")
    names = [f"`/{d.name}`" for d in S.iterdir() if d.is_dir()] + [f"`{f.name.split('.')[0]}`" for d in (I, A) for f in d.glob("*.md")]
    check("the README's table has a row for every skill, rule and agent, and no other",
          sorted(names) == sorted(re.findall(r"^\| (?:Skill|Instruction|Agent) \| (`[^`]+`) \|", readme, re.M)))
    root = PKG.parent
    packages = sorted(f.parent.name for f in root.glob("*/apm.yml"))
    check("the root README lists every package, by a link to its README, and no other",
          lambda: packages == sorted(re.findall(r"^\| \[[^]]+\]\(([\w-]+)/README\.md\) \|", text(root / "README.md"), re.M)))


def contracts():
    print("== contracts between files")
    named = files(*S.glob("*/SKILL.md"), I, A, suffixes=(".md",))
    corpus = "\n".join(text(p) for p in named)
    constitution = text(S / "bootstrap" / "assets" / "constitution.md")
    for line in sorted(set(re.findall(r"constitution's \*\*([A-Za-z ]+)\*\*", corpus))):
        check(f"constitution template has the {line} line the skills name", f"- **{line}:**" in constitution)
    # The sections check_specs.py reads are in the templates /spec fills.
    for tpl, sections in (("spec-template", ("User journey",)),
                          ("component-template", ("Used by",)),
                          ("plan-template", ("Tasks",))):
        for s in sections:
            check(f"{tpl} has the {s} section the link checker reads",
                  re.search(rf"^## {s}$", text(S / "spec" / "assets" / f"{tpl}.md"), re.M) is not None)
    for label in ("Outcome", "Without it", "Measured by"):
        check(f"the spec template's Goals, /spec and the specs rule all have {label}",
              f"**{label}:**" in text(S / "spec" / "assets" / "spec-template.md").split("## Non-goals")[0]
              and all(f"**{label}:**" in text(p) for p in (S / "spec" / "SKILL.md", I / "specs.instructions.md")))
    for tpl in ("spec-template", "component-template"):
        check(f"{tpl} has the Summary line right under its heading, where the link checker and --index read it",
              re.match(r"# .*\n\nSummary: ", text(S / "spec" / "assets" / f"{tpl}.md")) is not None)
    check("/spec hands a change with nothing to build to the one-step rule",
          re.search(r"nothing to build.*`\.claude/rules/change\.md`", text(S / "spec" / "SKILL.md"), re.I) is not None)
    check("/spec routes new work with check_specs.py --index", "check_specs.py --index" in text(S / "spec" / "SKILL.md"))
    check("/build marks a task it adds (added), as the plan template says",
          "(added)" in text(S / "build" / "SKILL.md") and "(added)" in text(S / "spec" / "assets" / "plan-template.md")
          and "(added)" in text(A / "acceptance-reviewer.agent.md"))
    # Open problems have one place, specs/findings.md, for every route (the cut, step (d), 2026-12-22).
    findings = "specs/findings.md"
    for name, path in (("/spec", S / "spec" / "SKILL.md"), ("/build", S / "build" / "SKILL.md"),
                       ("/retro", S / "retro" / "SKILL.md"), ("/sync", S / "sync" / "SKILL.md"),
                       ("the pdlc rule", I / "pdlc.instructions.md"), ("the plan template", S / "spec" / "assets" / "plan-template.md"),
                       *((f"the {a}", A / f"{a}.agent.md") for a in AGENTS)):
        check(f"{name} keeps open problems in the findings file", findings in text(path))
    check("/spec and /build write a BLOCKER the user accepts in the findings file",
          all(re.search(r"BLOCKER[^.]*accept[^.]*`specs/findings\.md`", text(S / k / "SKILL.md")) for k in ("spec", "build")))
    check("/build deletes the line of a problem the plan fixes, and the acceptance-reviewer looks for it",
          re.search(r"\*\*Fixes findings\*\*[^.]*delete", text(S / "build" / "SKILL.md")) is not None
          and "**Fixes findings**" in text(A / "acceptance-reviewer.agent.md"))
    # Every command a skill runs from the package is allowed by the rules /bootstrap offers.
    skills = "\n".join(text(p) for p in [*S.glob("*/SKILL.md"), *A.glob("*.agent.md"), *I.glob("*.md")])
    rules = text(S / "bootstrap" / "scripts" / "permissions.py")
    for script in sorted(set(re.findall(r"python3 (\.claude/skills/[a-z]+/scripts/[a-z_]+\.py)", skills))):
        check(f"permission rules allow {script}", script in rules or script.endswith("/permissions.py"))
    sync = text(S / "sync" / "SKILL.md")
    check("/sync has the acceptance-reviewer review the merge, and the agent says how",
          "`acceptance-reviewer`" in sync and "**A merge.**" in text(A / "acceptance-reviewer.agent.md"))
    check("/sync reads the branches open_branches.py lists on its READ line, not only those that show a clash",
          "`READ` line" in sync and 'print(f"READ ' in text(S / "sync" / "scripts" / "open_branches.py"))
    check("/spec's commit has the Replaces line open_branches.py reads",
          re.search(r"^\s*Replaces <branch>", text(S / "spec" / "SKILL.md"), re.M) is not None
          and "Replaces" in text(S / "sync" / "scripts" / "open_branches.py"))
    check("/sync hands a clash that needs a new decision to /spec, which doesn't wait for the branch it replaces",
          ".claude/skills/spec/SKILL.md" in sync and "`replaces <branch>`" in sync
          and "says this change replaces" in text(S / "spec" / "SKILL.md"))
    record = re.search(r"^Sync NNN: .*?(?=^```)", sync, re.M | re.S)
    needed = re.search(r'for line in \(("Combined".*?)\)', text(PKG / "tests" / "e2e.py"))
    check("/sync's record has each line the e2e check sync-record reads, `Left open` among them",
          record is not None and needed is not None and "Left open" in needed[1]
          and all(re.search(rf"^{line}: ", record[0], re.M) for line in re.findall(r'"([^"]+)"', needed[1])))
    merge_review = re.search(r"^\*\*A merge\.\*\*.*?(?=^\*\*A one-step change)", text(A / "acceptance-reviewer.agent.md"), re.M | re.S)
    check("what a merge leaves open is a line in specs/findings.md, for /sync and for the reviewer (issue 20)",
          "leaves something open" in sync and "`specs/findings.md`" in section(S / "sync" / "SKILL.md", "Merge")
          and merge_review is not None and "`specs/findings.md`" in merge_review[0])
    # A change asked for in plain words: one step, by the always-on rule.
    change = text(I / "change.instructions.md") if (I / "change.instructions.md").is_file() else ""
    check("the change rule asks the acceptance-reviewer once, with a fallback, and the agent says how it reviews it",
          "`acceptance-reviewer`" in change and ".claude/agents/acceptance-reviewer.md" in change
          and "**A one-step change.**" in text(A / "acceptance-reviewer.agent.md"))
    check("the change rule sends a merge to /sync's steps, and its branches are ones /sync's script lists",
          ".claude/skills/sync/SKILL.md" in change and "`change/<a-few-words>`" in change
          and "change/" in text(S / "sync" / "scripts" / "open_branches.py"))
    check("the change rule, the specs rule, the reviewer and the specs README name one findings file",
          all("findings.md" in t for t in (change, text(I / "specs.instructions.md"),
                                           text(A / "acceptance-reviewer.agent.md"),
                                           text(S / "bootstrap" / "assets" / "specs-readme.md"))))
    # The workflow trial (tests/e2e-runs.md, 2026-12-29): a listed fault was known to every session, and left.
    check("a listed fault that breaks what the change promises is the change's to fix, in the change rule and the reviewer",
          re.search(r"listed in `specs/findings\.md`[^.]*add or change", change) is not None
          and re.search(r"`specs/findings\.md` lists already[^.]*adds or changes",
                        text(A / "acceptance-reviewer.agent.md")) is not None)
    # The review package's trial (docs/session-review/trial/README.md): a reworded step left the next one saying the same, and it was only listed.
    check("a one-step change fixes what it made wrong itself, and says what to do with the reviewer's suggestions",
          re.search(r"^4\. [^\n]*[Ff]ix what this change itself made wrong", change, re.M) is not None
          and re.search(r"^5\. [^\n]*SUGGESTION", change, re.M) is not None)
    # Onestep's histories on aa2d759: a review read the list, raised one listed fault or none, and left the double charge.
    reviewer_text = text(A / "acceptance-reviewer.agent.md")
    check("the one-step review answers for each listed fault, in its section and in the report format",
          "`LISTED`" in reviewer_text.split("**A one-step change.**")[1].split("## Check")[0]
          and re.search(r"^LISTED ", reviewer_text.split("## Report")[1], re.M) is not None)
    # The review package's trial (docs/session-review/trial/README.md, fault 4): only /build said it, so a one-step change didn't.
    check("tests carry the criterion's id on both routes: the coding rule asks for what the reviewer looks for",
          "criterion id" in text(I / "coding.instructions.md") and "tagged with the criterion id" in reviewer_text)
    # Specs leave out what the code shows (2026-12-30): the link checker finds tests by id, so all must write ids one way.
    check("only the specs rule names the old Implementation section, to say it goes",
          [p.name for p in mentions(r"\bImplementation\b", S, I, A, flags=0, suffixes=(".md",))] == ["specs.instructions.md"])
    check("tests are named with the capability's number and the criterion's id wherever a name is given",
          all("test_001_ac3_" in text(p) for p in (I / "coding.instructions.md", S / "build" / "SKILL.md",
                                                   A / "acceptance-reviewer.agent.md"))
          and not mentions(r"test_ac\d", S, I, A, suffixes=(".md",)))
    check("the spec template has the Components used line the link checker and --index read",
          re.search(r"^\*\*Components used:\*\*", text(S / "spec" / "assets" / "spec-template.md"), re.M) is not None)
    # Faults the replays of saved logs found (tests/e2e-runs.md, 2026-12-22).
    spec, build, sync = (text(S / n / "SKILL.md") for n in ("spec", "build", "sync"))
    specs_rule, grill = text(I / "specs.instructions.md"), text(I / "grill.instructions.md")
    check("every review round starts a new agent, in /spec, /build and /sync",
          all("a new agent" in t and "SendMessage" in t for t in (spec, build, sync)))
    check("a spec whose review is still open is committed as such, and /build doesn't start on it",
          "(review open)" in spec and "(review open)" in build)
    check("an assumed answer has a place: its Decision, and /spec's record names it",
          "Open questions" not in grill and "**Decisions**" in grill
          and re.search(r"^   Assumed: ", spec, re.M) is not None)
    check("a choice Claude made without asking has a mark in the specs rule, and the change rule asks for it",
          re.search(r"\*\*Assumed for now\*\* \([^)]*without asking", specs_rule) is not None
          and re.search(r"\*\*Decisions\*\*[^.]*\*\*Assumed", change) is not None)
    # The review package's trial (docs/session-review/trial/README.md): one session said a merge confirms them, the next that it doesn't.
    check("a merge doesn't confirm an Assumed mark, in the specs rule and pdlc.md, and a record names only its own change's",
          re.search(r"\*\*Assumed for now\*\*.*[Mm]erging doesn't", specs_rule) is not None
          and re.search(r"\*\*The user merges\.\*\*.*doesn't confirm.*\*\*Assumed", text(I / "pdlc.instructions.md")) is not None
          and re.search(r"^   Assumed: <each decision this change marked", spec, re.M) is not None)
    check("the plan names a decision by id and short name, as the spec-reviewer asks",
          "**Dn — <short name>**" in text(S / "spec" / "assets" / "plan-template.md"))
    check("a finding no spec covers has a form, the same in the change rule and the specs rule",
          all("`no spec (<command or file>):`" in t for t in (change, specs_rule)))
    check("/bootstrap writes the faults it finds in the findings file",
          "specs/findings.md" in section(S / "bootstrap" / "SKILL.md", "Rules"))
    # Every rule a reviewer case expects is one an agent tells its reviewer to use.
    rule_names = set()
    for f in A.glob("*.agent.md"):
        for line in re.findall(r"^Use the rule names (.*)$", text(f), re.M):
            rule_names |= set(re.findall(r"`([a-z-]+)`", line))
    rule_names |= set(re.findall(r"^PROPOSAL (\w+) ", text(A / "retro-reviewer.agent.md"), re.M))
    for case in sorted((PKG / "tests" / "reviewer" / "cases").glob("*/expect")):
        for rule in sorted({r for line in text(case).split() for r in line[1:].split("|")}):
            check(f"reviewer case {case.parent.name}: an agent names the rule {rule}", rule in rule_names)
    named = run("git", "grep", "-hoE", r"docs/proposals/[a-z0-9-]+\.md", "--", ".", ":!docs/proposals",
                cwd=PKG.parent).stdout.split()
    check("every docs/proposals/ file the repo names exists",
          all((PKG.parent / f).is_file() for f in set(named)))


def decisions():
    print("== decisions that must not come back")
    pkg = (S, I, A)
    check("the always-on rule for a change stays short: at most 650 words (the pdlc rule was 2,100)",
          lambda: len(text(I / "change.instructions.md").split()) <= 650)
    check("what to do with a test that passes at once is written once, in the coding rule, and /build points there",
          set(mentions(r"passes at once", *pkg)) == {I / "coding.instructions.md", S / "build" / "SKILL.md"}
          and re.search(r"passes at once.*`\.claude/rules/coding\.md`", text(S / "build" / "SKILL.md")))
    check("the always-on coding rule stays short: at most 450 words",
          lambda: len(text(I / "coding.instructions.md").split()) <= 450)
    check("the package reads no session logs: that reader is the test harness's (tests/session_stats.py)",
          not mentions(r'"projects"|\.claude/projects|session_stats|session (logs?|counts)', S, I, A, flags=0)
          and (PKG / "tests" / "session_stats.py").is_file())
    check("the package installs no hook and keeps no trace",
          not mentions(r"trace|SessionEnd|AI_PDLC", *pkg)
          and not (S / "retro" / "scripts" / "trace.py").exists()
          and not (S / "bootstrap" / "scripts" / "trace_setup.py").exists())
    check("skills name gh only as the GitHub example of a step",
          not mentions(r"(with|run|open[a-z ]*with) `gh (pr|label|issue) [a-z]+", *S.glob("*/SKILL.md"), flags=0))
    check("no issue helper",
          not (S / "build" / "scripts" / "issue.py").exists() and not mentions(r"issue\.py", S, flags=0))
    check("the branch rules are written once, in the pdlc rule",
          mentions(r"git branch -r --no-merged", I / "pdlc.instructions.md", *S.glob("*/SKILL.md"), flags=0)
          == [I / "pdlc.instructions.md"])
    lookups = re.findall(r"`(git branch -r [^`]*)`", text(I / "pdlc.instructions.md"))
    check("the unmerged-branch lookup has no shell glob: zsh refuses one that matches nothing,"
          " and /spec read the error as no open branch (e2e be55273, unmerged-change)",
          lookups and not any(re.search(r"[*?\[]", c) for c in lookups))
    check("a file that names origin's branches says what to use without a remote (issue 8)",
          all(re.search(r"without a remote", text(p), re.I)
              for p in mentions(r"origin/<", *(p for r in pkg for p in files(r, suffixes=(".md",))), flags=0)))
    check("no stacked changes: one open change per capability, and no skill rewrites a pushed branch",
          not mentions(r"stacked|stacks? on|rebase|force-with-lease|Merge after|retarget", *pkg)
          and "One open change per capability" in text(I / "pdlc.instructions.md"))
    check("/spec captures new work: there is no /idea skill",
          not (S / "idea").exists() and not mentions(r"/idea", *pkg, flags=0)
          and "Domain interview" in text(S / "spec" / "SKILL.md"))
    check("one pull request per change, opened by /build once it is built: no drafts",
          not mentions(r"draft pull request|--draft|pr ready|marked ready|mark it ready|Draft:", *pkg)
          and "pr create" in text(S / "build" / "SKILL.md"))
    check("/build starts from its plan: no whole-spec reconcile before the tasks",
          not re.search(r"^## Reconcile", text(S / "build" / "SKILL.md"), re.M))
    check("no Workaround: lines", not mentions(r"workaround", *pkg))
    check("no spec limits or split procedure", not mentions(r"spec limits", *pkg, suffixes=(".md",)))
    check("the pdlc rule's Principles state only what no other rule or skill says",
          len(re.findall(r"^\d\.", section(I / "pdlc.instructions.md", "Principles"), re.M)) <= 5
          and not re.search(r"principles \d", text(S / "spec" / "SKILL.md")))
    check("/build changes no spec, and /spec amends a plan /build stopped on",
          "Change no spec" in text(S / "build" / "SKILL.md")
          and "spec-edit" in text(A / "acceptance-reviewer.agent.md")
          and not mentions(r"Don't edit `spec\.md`|amended while it isn't built|isn't built yet", S / "build",
                           S / "spec", I, flags=0))
    check("/spec fixes the checker's lower-case glossary warnings before the review",
          "`glossary/lower-case`" in section(S / "spec" / "SKILL.md", "Validate (after every create or revise)"))
    build_md = S / "build" / "SKILL.md"
    check("every reviewer reads files with its own tools and runs one command per Bash call",
          all("one command per Bash call" in text(f) and "never `git -C" in text(f) for f in A.glob("*.agent.md")))
    check("the pdlc rule gives the command forms the allow rules match",
          all(s in text(I / "pdlc.instructions.md") for s in ("git -C", "python3 -c", "one per call")))
    pdlc = text(I / "pdlc.instructions.md")
    check("the pdlc rule tells a gap in the package from the project's own script",
          "gap in the package" in pdlc and "project's own domain" in pdlc)
    check("/build writes the pull request description with Write and passes --body-file, no script",
          "--body-file" in section(S / "build" / "SKILL.md", "Finish") if "## Finish" in text(S / "build" / "SKILL.md")
          else "--body-file" in text(S / "build" / "SKILL.md"))
    check("both records say what each BLOCKER was",
          all("what it was, in a few words" in text(S / k / "SKILL.md") for k in ("spec", "build")))
    check("changes have no size: no size line, no measure and no path per size (the cut, 2026-12-22)",
          not mentions(r"\bSize:|\bSIZE\b|--size|\*\*Size\*\*|Size of a change|measured size|(wording|small|full) changes?\b"
                       r"|\((small|full) only\)", *pkg, flags=0))
    check("/spec and /build show the user each fix made after the last review round",
          all("after the last round" in text(S / k / "SKILL.md") for k in ("spec", "build")))
    # A real project, 2026-12-31: every review ended on round 2 with fixes nobody saw, and two of them were wrong.
    section_head, line = "**A check of the last fixes.**", r"^CHECKED <number> "
    for skill, agent in (("spec", "spec-reviewer"), ("build", "acceptance-reviewer")):
        skill_text, agent_text = text(S / skill / "SKILL.md"), text(A / f"{agent}.agent.md")
        check(f"/{skill} has a new agent check what it changed after the last review round, and the {agent} says how",
              "**Check the last fixes.**" in skill_text and section_head in agent_text
              and "`CHECKED`" in agent_text.split(section_head)[1].split("\n## ")[0]
              and re.search(line, agent_text.split("## Report")[1], re.M) is not None)
        check(f"/{skill}'s record says whether the last fixes were checked",
              re.search(r"^   (Spec review|Review): <rounds> rounds, <verdict>; last fixes: <", skill_text, re.M) is not None)
    check("/spec stages what the last round reviewed, and the spec-reviewer's full review reads staged changes too",
          "`git add`" in text(S / "spec" / "SKILL.md") and "`git diff HEAD -- specs/`" in text(A / "spec-reviewer.agent.md"))
    check("test first leaves no paperwork: no Red: lines, no counts, no script to break the code (the cut, 2026-12-22)",
          not mentions(r"\bRed:|TEST-FIRST|--test-first|break_run|passed at once|with the code broken", *pkg, flags=0)
          and not (S / "build" / "scripts").exists())
    check("/build commits the ticked Definition of done before the record's git rm, and finds unticked boxes with Grep or grep",
          re.search(r"commit the ticked plan[^.]*before[^.]*git rm", text(build_md), re.I) is not None
          and re.search(r"`- \[ \]` with the Grep tool, or with `grep", text(build_md)) is not None)
    check("/build runs every task without asking between them",
          not mentions(r"ask before starting the next|before starting the next (one|task)", S / "build"))
    check("/spec offers to start /build once the plan is committed",
          re.search(r"[Oo]ffer to (start|run) `/build", text(S / "spec" / "SKILL.md")) is not None)
    spec_md = S / "spec" / "SKILL.md"
    check("/spec asks to confirm the change once, after the spec review",
          not re.search(r"confirm", section(spec_md, "Create a capability spec (no spec.md yet)")
                        + section(spec_md, "Revise a capability spec (spec.md exists)"), re.I)
          and "confirm" in section(spec_md, "Write the plan"))
    check("/spec picks the capability new work belongs to, and asks only when it is unclear",
          not re.search(r"propose changing that capability and confirm", text(S / "spec" / "SKILL.md")))
    check("/spec takes an issue as its input, and lists it under Fixes findings",
          re.search(r"^- If the request names an issue.*\*\*Fixes findings\*\*",
                    section(S / "spec" / "SKILL.md", "Choose what to work on"), re.M) is not None)
    check("/spec lists the issue it was run on under Fixes findings, with or without a capability prefix",
          re.search(r"^- If the request names an issue.*no such prefix.*\*\*Fixes findings\*\*",
                    section(S / "spec" / "SKILL.md", "Choose what to work on"), re.M) is not None)
    check("/spec gives the spec-reviewer the issue it was run on, and the reviewer accepts it under Fixes findings",
          "the issue the request named" in section(S / "spec" / "SKILL.md", "Write the plan")
          and "the issue the change was asked for" in text(A / "spec-reviewer.agent.md"))
    # Faults the review package's trial found in saved logs (docs/session-review/trial/README.md, 2026-12-29).
    write_plan, spec_agent = section(S / "spec" / "SKILL.md", "Write the plan"), text(A / "spec-reviewer.agent.md")
    check("/spec gives the spec-reviewer the user's request and answers, and the agent holds the spec against them",
          re.search(r"`spec-reviewer` agent.*the user's request and answers, word for word", write_plan) is not None
          and "the user's request and answers, word for word" in spec_agent and "**What was asked:**" in spec_agent)
    check("/spec's record says what the user asked for, and both the spec-reviewer and the retro-reviewer read it there",
          re.search(r"^   Asked: ", write_plan, re.M) is not None
          and all("`Asked:`" in text(A / f"{a}.agent.md") for a in ("spec-reviewer", "retro-reviewer")))
    check("the record of each review gives the reason a suggestion was left open",
          all(re.search(r"suggestions left open: <each[^>]*why", text(S / k / "SKILL.md")) for k in ("spec", "build", "sync")))
    check("/bootstrap has no step to slim a constitution from an older template",
          not mentions(r"slim|older version of the template", S / "bootstrap"))
    retro_tpl = text(S / "retro" / "assets" / "retro-template.md")
    check("the retro template has at most six sections",
          len(re.findall(r"^## ", retro_tpl, re.M)) <= 6)
    # The retro is the message of its commit: no retro files, decisions in the message.
    retro_skill, retro_agent = text(S / "retro" / "SKILL.md"), text(A / "retro-reviewer.agent.md")
    package_text = "\n".join(text(f) for f in (PKG / ".apm").rglob("*.md"))
    check("no skill, rule or agent writes or reads a retros/ folder",
          "retros/" not in package_text)
    check("the retro is the message of the Retro commit; /retro edits no pull request",
          re.search(r"message of the `Retro NNN: [^`]*` commit", retro_skill) is not None
          and not re.search(r"pr edit|request.s description", retro_skill))
    check("/retro and its template give the short retro the same first line, which e2e.py reads",
          "Short retro:" in retro_skill and re.search(r"^Short retro: ", retro_tpl, re.M) is not None
          and "Short retro: " in text(PKG / "tests" / "e2e.py"))
    check("the retro's template has a pull request line, so /retro gives the reviewer the link, which its agent expects",
          "Pull request:" in retro_tpl
          and re.search(r"Give it the branch, [^.]*pull request's link", retro_skill) is not None
          and re.search(r"^The prompt gives you: [^.]*pull request's link", retro_agent, re.M) is not None)
    # The review package's trial (docs/session-review/trial/README.md): two of three such full retros found nothing.
    clean = re.search(r"^\*\*A clean change gets.*?(?=^If either)", retro_skill, re.M | re.S)
    check("a line in specs/findings.md alone doesn't start a full retro: /retro's conditions don't name the file",
          clean is not None and "findings" not in clean.group(0) and "no findings" not in retro_tpl)
    check("/retro is about the project only: nothing about the package, and nothing sent anywhere (the cut, 2026-12-22)",
          not mentions(r"package trouble|package repo|package-issue|gpburdell56|SEEN|Seen again:|Sent:|\bgh\b", S / "retro",
                       A / "retro-reviewer.agent.md", flags=0)
          and not (S / "retro" / "assets" / "package-issue.md").exists())
    check("/retro asks about each lesson, writes in the constitution only those the user approves, and records each answer",
          all(w in retro_skill for w in ("not now", "`Added: ", "`Not now: ", "specs/constitution.md"))
          and re.search(r"^Lessons:$", retro_tpl, re.M) is not None)
    check("no Dismissed or Not filed bookkeeping, and no promote proposals",
          not mentions(r"Dismissed:|Not filed:|promote", S, I, A))
    check("the retro-reviewer reads earlier retros from git", "--grep" in retro_agent)
    check("/build's last step runs the retro as /retro says; the retro-reviewer reads the records, not /retro",
          ".claude/skills/retro/SKILL.md" in text(S / "build" / "SKILL.md")
          and "`retro-reviewer`" in text(S / "retro" / "SKILL.md")
          and not re.search(r"^## Gather", text(S / "retro" / "SKILL.md"), re.M))
    check("/spec and /build write no Pull request: line (only the retro, written after both, may)",
          not mentions(r"Pull request: <", S / "spec", S / "build", flags=0))
    check("no open-items script, no labels, and no line in a commit that keeps a problem open: the findings file does",
          not (S / "spec" / "scripts" / "open_items.py").exists()
          and not mentions(r"open_items|`finding`|`proposal`|Filed:|\bOpen: |`?Finding:|^\s*Findings:$", *pkg, flags=re.M))
    check("no skill, rule or agent lists, files or edits issues: only /spec reads the one it is given",
          not mentions(r"issue (list|create|comment|edit|close)|label (list|create)|search issues", *pkg))

def harness():
    print("== scripts and the test harness")
    tests = PKG / "tests"
    # Each file in its own process, a few at once: one after the other they take most of this script's time.
    files = sorted(f.name for f in tests.glob("test_*.py"))
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda f: run(sys.executable, "-m", "unittest", "discover", "-s", str(tests), "-p", f), files))
    for f, r in zip(files, results):
        check(f"unit tests pass: {f}", r.returncode == 0)
        if r.returncode:
            print(r.stderr)
    for script in ("e2e.py", "checks.py", "logs.py", "scenarios.py", "runs.py", "reviewer.py",
                   "session_stats.py", "baseline.py", "baseline_probe.py", "later.py", "later/probe.py", "quiet.py", "left_open.py", "replay.py"):
        check(f"{script} compiles", run(sys.executable, "-m", "py_compile", str(tests / script)).returncode == 0)
    check("scenarios are valid, chain into one full run, and every check has a row in e2e.md",
          run(sys.executable, str(tests / "scenarios.py"), "check", str(tests / "e2e.py"),
              str(tests / "e2e.md")).returncode == 0)
    e2e_md = text(tests / "e2e.md")
    check("e2e.md links every scenario file",
          all(f"(scenarios/{f.name})" in e2e_md for f in (tests / "scenarios").glob("[0-9]*.md")))
    check("the full e2e run asks for a change in plain words, the default route",
          lambda: any(line.partition("\t")[0].endswith("-change")
                      for name in run(sys.executable, str(tests / "scenarios.py"), "order").stdout.split()
                      for line in run(sys.executable, str(tests / "scenarios.py"), "steps", name).stdout.splitlines()))
    check("the harness's log reader has no gh patterns: it works with any tracker",
          not re.search(r"gh issue|gh pr create", text(tests / "logs.py")))
    check("the test harness has no shell scripts", not list(tests.glob("*.sh")))
    # tests/README.md is the map of this folder: nothing in it is unexplained, and nothing it names is gone.
    readme = lambda: set(re.findall(r"`([\w./-]+)[^`\n]*`", text(tests / "README.md")))
    here = lambda: {p.name for p in tests.iterdir() if not p.name.startswith((".", "__")) and p.name != "README.md"}

    def explained(name):
        """Named there, or part of a named script's set: quiet.py has quiet.md, quiet/ and test_quiet.py."""
        script = re.sub(r"\.\w+$", "", name).removeprefix("test_").replace("-", "_") + ".py"
        return {name, name + "/", script} & readme()
    check("tests/README.md explains every file and folder in tests/", lambda: all(explained(n) for n in here()))
    check("every file of tests/ that tests/README.md names is there",
          lambda: all((tests / n).exists() for n in readme() if re.fullmatch(r"[\w-]+\.(py|md|tsv)", n)))
    check("tests/README.md explains every file a reviewer case can have",
          lambda: all({p.name, p.name + "/"} & readme() for c in (tests / "reviewer" / "cases").iterdir() if c.is_dir()
                      for p in c.iterdir() if not p.name.startswith(".")))


def install(work):
    print(f"== install into {work}")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    run("git", "init", "-q", cwd=work)
    run("apm", "init", "-y", cwd=work)
    r = run("apm", "install", str(PKG), "--target", "claude", cwd=work)
    (work / "install.log").write_text(r.stdout + r.stderr)
    check("apm install succeeds", r.returncode == 0 or "Installed 1 APM dependency" in r.stdout + r.stderr)
    c = work / ".claude"
    for s in ("bootstrap", "spec", "build", "retro", "sync"):
        check(f"deploys .claude/skills/{s}/SKILL.md", (c / "skills" / s / "SKILL.md").is_file())
    check("deploys skill assets", (c / "skills" / "bootstrap" / "assets" / "constitution.md").is_file())
    check("deploys the link checker", (c / "skills" / "spec" / "scripts" / "check_specs.py").is_file())
    check("deploys the open branches script", (c / "skills" / "sync" / "scripts" / "open_branches.py").is_file())
    settings = c / "settings.json"
    check("deploys no trace and no hook",
          not (c / "skills" / "retro" / "scripts" / "trace.py").exists()
          and not (c / "skills" / "retro" / "events.md").exists()
          and not (settings.exists() and "SessionEnd" in text(settings)))
    check("deploys the permission rules, and no issue helper",
          not (c / "skills" / "build" / "scripts" / "issue.py").exists()
          and (c / "skills" / "bootstrap" / "scripts" / "permissions.py").is_file())
    for a in AGENTS:
        check(f"deploys .claude/agents/{a}.md", (c / "agents" / f"{a}.md").is_file())
    rules = c / "rules"
    for r_, scoped in (("change", False), ("coding", False), ("pdlc", True), ("specs", True), ("grill", True)):
        f = rules / f"{r_}.md"
        if scoped:
            scope = "specs/plans/**" if r_ == "pdlc" else "specs/**"
            check(f"deploys the {r_} rule scoped to {scope}", f.is_file() and scope in text(f).split("---")[1])
        else:
            check(f"deploys the {r_} rule as always-on (no paths)",
                  f.is_file() and not re.search(r"^paths:", text(f), re.M))
    deployed = list(c.glob("skills/*/SKILL.md")) + list(c.glob("skills/*/assets/*")) \
        + list(rules.glob("*.md")) + list(c.glob("agents/*.md"))
    paths = set()
    for f in deployed:
        paths |= set(re.findall(r"\.claude/(?:skills|rules|agents)/[A-Za-z0-9_./-]*[A-Za-z0-9_]", text(f)))
    for p in sorted(paths):
        check(f"deploys {p}, which the package names", (work / p).exists())
    check("does not write AGENTS.md", not (work / "AGENTS.md").exists())
    check("does not write CLAUDE.md", not (work / "CLAUDE.md").exists())
    audit = run("apm", "audit", cwd=work)
    check("apm audit is clean", audit.returncode == 0 and "no issues found" in audit.stdout + audit.stderr)


def main(argv):
    work = Path(argv[1] if len(argv) > 1 else tempfile.mkdtemp()) / "consumer"
    package_lint()
    contracts()
    decisions()
    harness()
    install(work)
    print()
    if fails:
        print(f"{fails} check(s) failed")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
