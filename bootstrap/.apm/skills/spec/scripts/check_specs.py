#!/usr/bin/env python3
"""Check the links between specs in a repo that uses the AI PDLC.

Usage: python3 check_specs.py [repo_root]
       python3 check_specs.py --index [repo_root]
       python3 check_specs.py --size [repo_root]
       python3 check_specs.py --test-first specs/plans/NNN-<change>.md

Reads specs/glossary.md, specs/NNN-slug/spec.md and specs/components/*.md and
reports broken links between them, and headings that don't say which kind of
spec a file is, one per line:

    ERROR <rule> <path>:<line> <message>
    WARN <rule> <path>:<line> <message>

Then it measures the change, as --size does (below), and prints its SIZE block.

Exit status: 0 when there are no errors (warnings allowed), 1 when there are
errors, 2 when there is no specs/ folder. Standard library only.

Each spec has a Summary line right under its first heading (`Summary: ...`, one
line); a `## Summary` (or, in a component, `## Purpose`) section instead is a
warning to move it.

With --index, prints one line per capability and component, from their
headings, Summary lines, Components used and Used by, so new work can be routed
without reading every spec:

    INDEX <n> capabilities, <m> components; next folder number <NNN>
    001-slugs: Slugs — <summary> (components: title-normaliser)
    component title-normaliser: Title normaliser — <summary> (used by: 001-slugs)
    NEXT in /spec, once you know the capability: look for its open branch, read its spec, ...

With --size, only compares specs/ with where the branch left the origin's
default branch (with no origin, the last commit), so an amended plan is
measured with the commit it amends, and prints the size
of the change (the sizes are defined in .claude/rules/pdlc.md), then one line
per reason:

    SIZE wording|small|full
      - <reason>

  wording  no acceptance criterion, guarantee, decision or Implementation
           changed, in capability or component specs; glossary terms may be
           added, none changed or removed
  small    one capability spec; at most one criterion added, changed or
           removed; no decision changed; no glossary term changed or removed
           (adding one doesn't change the size); no constitution change; no
           component guarantee, decision or Implementation change
  full     anything more
Plans (specs/plans/), retros and specs/README.md are ignored.

With --test-first, reads the Red: lines /build wrote under the plan's tasks and
prints the counts for the record, then each test that passed at once and was
never seen failing with the code broken (`; fails with`):

    TEST-FIRST <k> of <n> tests seen failing first (<m> passed at once, <b> of them seen failing with the code broken)
      - Passed at once, never seen failing: test_ac3_blank

A line names its tests exactly, then says why they fail; a name with a space or
comma goes in backticks. A name seen twice is one test:

    Red: test_ac3_empty, test_ac3_blank — no ValueError raised
    Red: test_ac3_tabs — passed at once; fails with the strip() call removed

It lists a line it can't read, such as a count or a pattern (`3 test_ac3_*
tests`), and exits 1.
"""
import re
import subprocess
import sys
from pathlib import Path

CAPABILITY_DIR = re.compile(r"^\d{3}-[\w-]+$")
ID_HEADING = re.compile(r"^###\s+((?:AC|G)\d+)\b", re.M)
DECISION = re.compile(r"^-\s+\*\*(D\d+)\b", re.M)
AC_REF = re.compile(r"\bAC\d+\b")
JOURNEY_ACTOR = re.compile(r"^\d+\.\s+\*\*(.+?)\*\*", re.M)
TABLE_ROW = re.compile(r"^\|\s*((?:AC|G)\d+)\s*\|(.*)$", re.M)
BACKTICK = re.compile(r"`([^`]+)`")
SPEC_PATH = re.compile(r"specs/[\w./-]+\.md")
MD_LINK = re.compile(r"\]\(([^)\s]+\.md)\)")
COMPONENT_REF = re.compile(r"components/([\w.-]+)\.md")
CAPABILITY_REF = re.compile(r"(\d{3}-[\w-]+)/spec\.md")
FIRST_HEADING = re.compile(r"^#\s+(.*?)\s*$", re.M)
SUMMARY_LINE = re.compile(r"^Summary:[ \t]*(.*?)\s*$", re.M)


class Checker:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.specs = self.root / "specs"
        self.problems = []

    # -- helpers --------------------------------------------------------------
    def report(self, severity, rule, path, line, message):
        self.problems.append((severity, rule, self.rel(path), line, message))

    def rel(self, path):
        try:
            return str(Path(path).resolve().relative_to(self.root))
        except ValueError:
            return str(path)

    @staticmethod
    def strip_comments(text):
        """Remove <!-- --> comments but keep line numbers."""
        return re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)

    @staticmethod
    def line_of(text, index):
        return text.count("\n", 0, index) + 1

    @staticmethod
    def section(text, title):
        """Return (start_offset, body) of the '## title' section, or (None, '')."""
        m = re.search(rf"^##\s+{re.escape(title)}\s*$", text, re.M)
        if not m:
            return None, ""
        nxt = re.search(r"^##\s+", text[m.end():], re.M)
        end = m.end() + nxt.start() if nxt else len(text)
        return m.end(), text[m.end():end]

    @staticmethod
    def is_placeholder(s):
        return "<" in s or "NNN" in s or "YYYY" in s

    def resolve(self, ref, base_dir):
        """Resolve a path mentioned in a spec: repo-relative 'specs/...' or relative to the file."""
        if ref.startswith("specs/"):
            return (self.root / ref).resolve()
        return (base_dir / ref).resolve()

    def capability_of(self, path):
        """'001-slugs' if path is specs/001-slugs/spec.md, else None."""
        p = Path(path).resolve()
        if p.name == "spec.md" and p.parent.parent == self.specs.resolve() and CAPABILITY_DIR.match(p.parent.name):
            return p.parent.name
        return None

    # -- loading --------------------------------------------------------------
    def load(self):
        self.capabilities = {}  # name -> (path, text)
        for d in sorted(self.specs.iterdir()):
            if d.is_dir() and CAPABILITY_DIR.match(d.name) and (d / "spec.md").is_file():
                self.capabilities[d.name] = (d / "spec.md", self.strip_comments((d / "spec.md").read_text()))
        self.components = {}  # name -> (path, text)
        comp_dir = self.specs / "components"
        if comp_dir.is_dir():
            for f in sorted(comp_dir.glob("*.md")):
                if f.name.lower() != "readme.md":
                    self.components[f.stem] = (f, self.strip_comments(f.read_text()))
        self.glossary_path = self.specs / "glossary.md"
        self.glossary = []  # (line, term, type, owning)
        if self.glossary_path.is_file():
            text = self.strip_comments(self.glossary_path.read_text())
            for m in re.finditer(r"^\|(.*)\|\s*$", text, re.M):
                cells = [c.strip() for c in m.group(1).split("|")]
                if len(cells) < 2 or not cells[0] or cells[0].lower() == "term" or set(cells[0]) <= set("-: "):
                    continue
                if self.is_placeholder(cells[0]):
                    continue
                owning = cells[3] if len(cells) > 3 else ""
                self.glossary.append((self.line_of(text, m.start()), cells[0], cells[1].lower(), owning))
        self.terms = {t.lower() for _, t, _, _ in self.glossary}

    # -- checks ---------------------------------------------------------------
    def check_numbers(self):
        """Two branches that each took the next free number merge without a git conflict."""
        first = {}
        for name, (path, _) in self.capabilities.items():
            other = first.setdefault(name[:3], name)
            if other != name:
                self.report("ERROR", "ids/capability-number", path, 1,
                            f"{name} has the same number as {other}: give the one not merged yet the next free number")

    def check_ids(self, path, text):
        seen = {}
        for m in list(ID_HEADING.finditer(text)) + list(DECISION.finditer(text)):
            ident = m.group(1)
            line = self.line_of(text, m.start())
            if ident in seen:
                self.report("ERROR", "ids/duplicate", path, line, f"{ident} is defined twice (first on line {seen[ident]})")
            else:
                seen[ident] = line

    def check_reuse(self, path, current_text):
        rel = self.rel(path)
        try:
            log = subprocess.run(["git", "log", "--format=%H", "--reverse", "--", rel], cwd=self.root,
                                 capture_output=True, text=True, check=True).stdout.split()
        except (subprocess.CalledProcessError, FileNotFoundError):
            return
        revisions = []
        for commit in log:
            shown = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=self.root, capture_output=True, text=True)
            revisions.append(self.strip_comments(shown.stdout) if shown.returncode == 0 else "")
        revisions.append(current_text)
        state = {}
        reused = set()
        for rev in revisions:
            ids = {m.group(1) for m in ID_HEADING.finditer(rev)}
            for ident in ids:
                if state.get(ident) == "removed":
                    reused.add(ident)
                state[ident] = "present"
            for ident, s in state.items():
                if s == "present" and ident not in ids:
                    state[ident] = "removed"
        for ident in sorted(reused):
            if state.get(ident) == "present":
                m = re.search(rf"^###\s+{ident}\b", current_text, re.M)
                line = self.line_of(current_text, m.start()) if m else 1
                self.report("ERROR", "ids/reused", path, line,
                            f"{ident} was deleted earlier and is used again; give the criterion a new id")

    def check_heading(self, path, text, kind, number=None):
        """The first heading says what kind of spec this is: 'Capability NNN: Name' or 'Component: Name'."""
        m = FIRST_HEADING.search(text)
        heading = m.group(1) if m else ""
        line = self.line_of(text, m.start()) if m else 1
        if kind == "capability":
            hm = re.match(r"Capability (\d{3}): \S", heading)
            if not hm:
                self.report("ERROR", "heading/capability", path, line,
                            f"first heading should be '# Capability {number}: <Name>', found '# {heading}'")
            elif hm.group(1) != number:
                self.report("ERROR", "heading/capability", path, line,
                            f"heading says capability {hm.group(1)}, but the folder is {number}")
        elif not re.match(r"Component: \S", heading):
            self.report("ERROR", "heading/component", path, line,
                        f"first heading should be '# Component: <Name>', found '# {heading}'")

    def summary(self, text, kind):
        """(summary, how): how is 'line', 'section' (the older ## Summary or ## Purpose) or None."""
        head = text[:m.start()] if (m := re.search(r"^##\s", text, re.M)) else text
        line = SUMMARY_LINE.search(head)
        if line and line.group(1) and not self.is_placeholder(line.group(1)):
            return line.group(1), "line"
        _, body = self.section(text, "Summary" if kind == "capability" else "Purpose")
        body = " ".join(body.strip().split("\n\n")[0].split())  # its first paragraph
        if body and not self.is_placeholder(body):
            return body, "section"
        return "", None

    def check_summary(self, path, text, kind):
        _, how = self.summary(text, kind)
        if how == "section":
            title = "Summary" if kind == "capability" else "Purpose"
            self.report("WARN", "summary/section", path, 1,
                        f"move the ## {title} section to a 'Summary: ...' line right under the first heading")
        elif how is None:
            self.report("ERROR", "summary/missing", path, 1,
                        "no 'Summary: ...' line right under the first heading (one line: what it does and for whom)")

    def name_of(self, text):
        m = FIRST_HEADING.search(text)
        return re.sub(r"^(Capability \d{3}|Component):\s*", "", m.group(1)) if m else ""

    def index(self):
        self.load()
        caps, comps = self.capabilities, self.components
        numbers = [int(n[:3]) for n in caps]
        lines = [f"INDEX {len(caps)} capabilit{'y' if len(caps) == 1 else 'ies'}, "
                 f"{len(comps)} component{'' if len(comps) == 1 else 's'}; "
                 f"next folder number {max(numbers, default=0) + 1:03d}"]
        for name, (_, text) in caps.items():
            used = sorted(self.components_used(text)[0])
            tail = f" (components: {', '.join(used)})" if used else ""
            lines.append(f"{name}: {self.name_of(text)} — {self.summary(text, 'capability')[0] or '(no summary)'}{tail}")
        for name, (_, text) in comps.items():
            _, used_by = self.section(text, "Used by")
            caps_using = [c for c in CAPABILITY_REF.findall(used_by) if not self.is_placeholder(c)]
            tail = f" (used by: {', '.join(caps_using)})" if caps_using else ""
            lines.append(f"component {name}: {self.name_of(text)} — "
                         f"{self.summary(text, 'component')[0] or '(no summary)'}{tail}")
        # The Size: line came late in runs that routed with --index: say what comes next.
        lines.append("NEXT in /spec, once you know the capability: look for its open branch, read its spec, "
                     "then write its `Size:` line, before any other read, question or edit")
        return lines

    def check_journey(self, path, text):
        start, body = self.section(text, "User journey")
        defined = {m.group(1) for m in ID_HEADING.finditer(text) if m.group(1).startswith("AC")}
        if start is None:
            return
        referenced = set()
        for m in AC_REF.finditer(body):
            referenced.add(m.group(0))
            if m.group(0) not in defined:
                self.report("ERROR", "journey/unknown-ac", path, self.line_of(text, start + m.start()),
                            f"journey names {m.group(0)}, which is not defined")
        for ident in sorted(defined - referenced, key=lambda s: int(s[2:])):
            m = re.search(rf"^###\s+{ident}\b", text, re.M)
            self.report("ERROR", "journey/uncovered-ac", path, self.line_of(text, m.start()),
                        f"{ident} is not reached from any journey step or alternative")
        for m in JOURNEY_ACTOR.finditer(body):
            term = m.group(1).strip()
            if self.is_placeholder(term):
                continue
            if term.lower() not in self.terms and term.lower().rstrip("s") not in self.terms:
                self.report("ERROR", "glossary/unknown-term", path, self.line_of(text, start + m.start()),
                            f"journey actor '{term}' is not in specs/glossary.md")

    def check_implementation(self, path, text, prefix):
        start, body = self.section(text, "Implementation")
        defined = {m.group(1) for m in ID_HEADING.finditer(text) if m.group(1).startswith(prefix)}
        if start is None:
            if defined:
                self.report("ERROR", "impl/missing-row", path, 1, "no Implementation section to map criteria to tests and code")
            return
        rows = set()
        for m in TABLE_ROW.finditer(body):
            ident = m.group(1)
            line = self.line_of(text, start + m.start())
            if not ident.startswith(prefix):
                continue
            rows.add(ident)
            if ident not in defined and not self.is_placeholder(m.group(0)):
                self.report("ERROR", "impl/unknown-row", path, line, f"Implementation row for {ident}, which is not defined")
            for ref in BACKTICK.findall(m.group(2)):
                ref = ref.strip()
                if " " in ref or self.is_placeholder(ref) or not ("/" in ref or "." in ref):
                    continue
                target = ref.split("::")[0].split("#")[0]
                if not (self.root / target).exists():
                    self.report("WARN", "impl/missing-path", path, line,
                                f"{ident}: `{ref}` does not exist (fine if its work is not built yet)")
        for ident in sorted(defined - rows, key=lambda s: int(s.lstrip("ACG"))):
            m = re.search(rf"^###\s+{ident}\b", text, re.M)
            self.report("ERROR", "impl/missing-row", path, self.line_of(text, m.start()),
                        f"{ident} has no row in the Implementation table")

    def components_used(self, text):
        start, body = self.section(text, "Implementation")
        m = re.search(r"^\*\*Components used:\*\*(.*)$", body, re.M)
        if not m:
            return {}, 1
        line = self.line_of(text, start + m.start())
        return {name: line for name in COMPONENT_REF.findall(m.group(1)) if not self.is_placeholder(name)}, line

    def check_components(self):
        uses = {}  # capability -> set of component names
        for cap, (path, text) in self.capabilities.items():
            used, line = self.components_used(text)
            uses[cap] = set(used)
            for name in used:
                if name not in self.components:
                    self.report("ERROR", "component/missing-spec", path, line,
                                f"uses component '{name}', but specs/components/{name}.md does not exist")
                else:
                    cpath, ctext = self.components[name]
                    _, used_by = self.section(ctext, "Used by")
                    if cap not in CAPABILITY_REF.findall(used_by):
                        self.report("ERROR", "component/not-in-used-by", cpath, 1,
                                    f"{cap} uses this component but is not listed under Used by")
        for name, (cpath, ctext) in self.components.items():
            start, used_by = self.section(ctext, "Used by")
            if start is None:
                self.report("ERROR", "component/used-by-mismatch", cpath, 1, "no Used by section")
                continue
            for m in CAPABILITY_REF.finditer(used_by):
                cap = m.group(1)
                line = self.line_of(ctext, start + m.start())
                if self.is_placeholder(cap):
                    continue
                if cap not in self.capabilities:
                    self.report("ERROR", "component/used-by-mismatch", cpath, line,
                                f"Used by lists {cap}, which has no spec")
                elif name not in uses.get(cap, set()):
                    self.report("ERROR", "component/used-by-mismatch", cpath, line,
                                f"Used by lists {cap}, but its spec does not name this component under Components used")

    def check_glossary(self):
        if not self.glossary_path.is_file():
            self.report("ERROR", "glossary/missing", self.glossary_path, 1, "specs/glossary.md does not exist; run /bootstrap")
            return
        defined_components = set()
        for line, term, kind, owning in self.glossary:
            refs = SPEC_PATH.findall(owning) + MD_LINK.findall(owning)
            refs = [r for r in refs if not self.is_placeholder(r)]
            for ref in refs:
                target = self.resolve(ref, self.specs)
                if not target.is_file():
                    self.report("ERROR", "glossary/missing-spec", self.glossary_path, line,
                                f"'{term}' points to {ref}, which does not exist")
                elif target.parent == (self.specs / "components").resolve():
                    defined_components.add(target.stem)
            if kind == "component":
                if not refs:
                    self.report("ERROR", "glossary/component-without-spec", self.glossary_path, line,
                                f"component '{term}' has no spec in specs/components/")
                defined_components.add(term.lower().replace(" ", "-"))
        for name, (cpath, ctext) in self.components.items():
            title = re.search(r"^#\s+Component:\s*(.+)$", ctext, re.M)
            title_term = title.group(1).strip().lower() if title else ""
            kinds = {t.lower(): k for _, t, k, _ in self.glossary}
            if name not in defined_components and kinds.get(title_term) != "component":
                self.report("ERROR", "glossary/component-not-defined", cpath, 1,
                            "this component has no glossary entry of type component")

    def check_terms(self, path, text):
        """A glossary term written in lower case, outside code and links: the rules say to use
        each term exactly as written, so it is either the term, mis-written, or a plain word
        that reads as the term."""
        terms = [term for _, term, _, _ in self.glossary if term[:1].isupper() and not term.isupper()]
        if not terms:
            return
        blank = lambda m: " " * len(m.group(0))
        prose = re.sub(r"`[^`\n]*`|\[[^\]\n]*\]\([^)\n]*\)", blank, text)
        # A term written as it is, also inside a longer one ("Title groups" holds "groups"), is fine.
        for term in sorted((t for _, t, _, _ in self.glossary), key=len, reverse=True):
            prose = re.sub(r"(?<![\w-])" + re.escape(term) + r"(?:s|es)?(?![\w-])", blank, prose)
        reported = set()
        for term in terms:
            lower = term.lower()
            rx = re.compile(r"(?<![\w-])" + re.escape(lower) + r"(?:s|es)?(?![\w-])")
            for m in rx.finditer(prose):
                line = self.line_of(text, m.start())
                if (line, m.group(0)) not in reported:
                    reported.add((line, m.group(0)))
                    self.report("WARN", "glossary/lower-case", path, line,
                                f"'{m.group(0)}' reads as the glossary term '{term}': write it as the term, "
                                "or use a plain word that isn't one")

    def check_links(self):
        files = [p for p, _ in self.capabilities.values()] + [p for p, _ in self.components.values()]
        if self.glossary_path.is_file():
            files.append(self.glossary_path)
        mentions = {}  # capability -> set of capabilities it links to
        for path in files:
            text = self.strip_comments(path.read_text())
            refs = [(m.start(), m.group(0)) for m in SPEC_PATH.finditer(text)]
            refs += [(m.start(), m.group(1)) for m in MD_LINK.finditer(text)]
            for pos, ref in refs:
                if self.is_placeholder(ref) or ref.startswith("http"):
                    continue
                target = self.resolve(ref, path.parent)
                if not target.is_file():
                    if path != self.glossary_path:  # glossary links are reported by check_glossary
                        self.report("ERROR", "links/missing-file", path, self.line_of(text, pos),
                                    f"links to {ref}, which does not exist")
                    continue
                src, dst = self.capability_of(path), self.capability_of(target)
                if src and dst and src != dst:
                    mentions.setdefault(src, set()).add(dst)
        for src, dsts in mentions.items():
            for dst in sorted(dsts):
                if src not in mentions.get(dst, set()):
                    self.report("ERROR", "links/one-way", self.capabilities[src][0], 1,
                                f"links to {dst}, but {dst}'s spec does not link back")

    def run(self):
        self.load()
        self.check_numbers()
        for name, (path, text) in list(self.capabilities.items()):
            self.check_heading(path, text, "capability", name[:3])
            self.check_summary(path, text, "capability")
            self.check_ids(path, text)
            self.check_reuse(path, text)
            self.check_journey(path, text)
            self.check_implementation(path, text, "AC")
        for path, text in self.components.values():
            self.check_heading(path, text, "component")
            self.check_summary(path, text, "component")
            self.check_ids(path, text)
            self.check_reuse(path, text)
            self.check_implementation(path, text, "G")
        for path, text in [*self.capabilities.values(), *self.components.values()]:
            self.check_terms(path, text)
        self.check_components()
        self.check_glossary()
        self.check_links()
        return self.problems


BLOCK = re.compile(r"^###\s+((?:AC|G)\d+)\b.*?(?=^##|\Z)", re.M | re.S)
DECISION_LINE = re.compile(r"^-\s+\*\*(D\d+)\b.*$", re.M)


def _norm(text):
    return " ".join(text.split())


def _parts(text):
    """Criteria, decisions and Implementation of a spec, normalised for comparison."""
    text = Checker.strip_comments(text)
    blocks = {m.group(1): _norm(m.group(0)) for m in BLOCK.finditer(text)}
    decisions = {m.group(1): _norm(m.group(0)) for m in DECISION_LINE.finditer(text)}
    return blocks, decisions, _norm(Checker.section(text, "Implementation")[1])


def _glossary(text):
    """({term in lower case: (term, its row)}, the text outside the table's rows)."""
    text = Checker.strip_comments(text)
    rows = {}
    for m in re.finditer(r"^\|(.*)\|\s*$", text, re.M):
        cells = [c.strip() for c in m.group(1).split("|")]
        if cells[0] and cells[0].lower() != "term" and not set(cells[0]) <= set("-: "):
            rows[cells[0].lower()] = (cells[0], " | ".join(cells))
    return rows, _norm(re.sub(r"^\|.*\|\s*$", "", text, flags=re.M))


def _changed(old, new):
    return sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))


def _base(root):
    """Where the branch left the origin's default branch, or HEAD with no origin: the
    change is everything since then, an amended plan's first /spec commit included."""
    def git(*args):
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    default = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    for ref in [default] if default else ["origin/main", "origin/master"]:
        base = git("merge-base", "HEAD", ref)
        if base:
            return base
    return "HEAD"


def size(root):
    """Return (size, reasons) for the change to specs/ since the branch left the default branch."""
    root = Path(root).resolve()
    status = subprocess.run(["git", "status", "--porcelain", "-uall", "--", "specs"], cwd=root,
                            capture_output=True, text=True)
    if status.returncode != 0:
        return "full", ["not a git repository, so the change can't be measured"]
    base = _base(root)
    committed = subprocess.run(["git", "diff", "--name-only", base, "HEAD", "--", "specs"], cwd=root,
                               capture_output=True, text=True).stdout.splitlines() if base != "HEAD" else []
    paths = dict.fromkeys([line[3:].split(" -> ")[-1].strip('"') for line in status.stdout.splitlines()]
                          + committed)
    reasons, full, capabilities, components = [], False, [], []
    for path in paths:
        parts = Path(path).parts
        if "plans" in parts or "retros" in parts or path == "specs/README.md":
            continue
        if path == "specs/glossary.md":
            # An added term changes the meaning of nothing already written, so it doesn't
            # change the size; a changed or removed one may change every spec that uses it.
            shown = subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True, text=True)
            current = root / path
            if shown.returncode != 0 or not current.is_file():
                full = True
                reasons.append("the glossary is new or deleted")
                continue
            (old_rows, old_text), (new_rows, new_text) = _glossary(shown.stdout), _glossary(current.read_text())
            added = [new_rows[k][0] for k in new_rows if k not in old_rows]
            removed = [old_rows[k][0] for k in old_rows if k not in new_rows]
            changed = [new_rows[k][0] for k in new_rows if k in old_rows and new_rows[k] != old_rows[k]]
            if added:
                reasons.append("glossary term(s) added: " + ", ".join(added))
            if changed:
                full = True
                reasons.append("glossary term(s) changed: " + ", ".join(changed))
            if removed:
                full = True
                reasons.append("glossary term(s) removed: " + ", ".join(removed))
            if old_text != new_text:
                full = True
                reasons.append("the glossary's text changed")
        elif path == "specs/constitution.md":
            full = True
            reasons.append("the constitution changed")
        elif len(parts) > 2 and parts[1] == "components":
            components.append(path)
        elif len(parts) == 3 and CAPABILITY_DIR.match(parts[1]) and parts[2] == "spec.md":
            capabilities.append(path)
    for path in components:
        # A component is sized like a capability, except that a small change
        # can't touch one: any change to what it guarantees is full.
        shown = subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True, text=True)
        current = root / path
        name = Path(path).stem
        if shown.returncode != 0 or not current.is_file():
            full = True
            reasons.append(f"component {name} is new or deleted")
            continue
        old_blocks, old_decisions, old_impl = _parts(shown.stdout)
        new_blocks, new_decisions, new_impl = _parts(current.read_text())
        changed = _changed(old_blocks, new_blocks) + _changed(old_decisions, new_decisions)
        if old_impl != new_impl:
            changed.append("Implementation")
        if changed:
            full = True
            reasons.append(f"component {name} changed: " + ", ".join(changed))
    if len(capabilities) > 1:
        full = True
        reasons.append(f"{len(capabilities)} capability specs changed")
    criteria = []
    for path in capabilities:
        shown = subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True, text=True)
        current = root / path
        if shown.returncode != 0 or not current.is_file():
            full = True
            reasons.append(f"{path} is new or deleted")
            continue
        old_blocks, old_decisions, old_impl = _parts(shown.stdout)
        new_blocks, new_decisions, new_impl = _parts(current.read_text())
        criteria += _changed(old_blocks, new_blocks)
        decisions = _changed(old_decisions, new_decisions)
        if decisions:
            full = True
            reasons.append("decision(s) changed: " + ", ".join(decisions))
        if old_impl != new_impl:
            reasons.append("Implementation changed")
    if criteria:
        reasons.append("criteria added, changed or removed: " + ", ".join(criteria))
    if len(criteria) > 1:
        full = True
    if full:
        return "full", reasons
    if criteria or "Implementation changed" in reasons:
        return "small", reasons
    return "wording", reasons or ["no criterion, decision or Implementation changed"]


# The Red: lines /build writes under its plan's tasks: exact test names, then why they fail.
# The test harness's log reader uses these too, so the record and its checks count alike.
RED = re.compile(r"^[^A-Za-z\n]*(Red: .*?)\s*$", re.M)
NAME = r"(?:`[^`]+`|[^\s,`*]+)"
NAMED = re.compile(rf"Red: ({NAME}(?:, *{NAME})*) +[—–-]+ +(.+)")


def red_lines(text):
    """Each Red: line in text, in order: dicts with its line, tests (names, none when it can't be
    read), reason, once (passed at once) and broken (seen failing with the code broken)."""
    found = []
    for line in RED.findall(text):
        m = NAMED.fullmatch(line)
        names = [n.strip("`") for n in re.findall(NAME, m.group(1))] if m else []
        if any("*" in n and " " not in n for n in names):  # a pattern in backticks
            names = []
        reason = m.group(2) if names else ""
        once = reason.startswith("passed at once")
        found.append({"line": line, "tests": names, "reason": reason, "once": once,
                      "broken": once and re.search(r"\bfails? (with|when)\b", reason) is not None})
    return found


def tally(lines):
    """(tests seen failing first, tests that passed at once, those of them seen failing with the code
    broken), as lists of names. A name counts once, by its first line."""
    first, broken = {}, set()
    for line in lines:
        for name in line["tests"]:
            first.setdefault(name, line["once"])
            if line["broken"] or not line["once"]:
                broken.add(name)
    once = [n for n, o in first.items() if o]
    return [n for n, o in first.items() if not o], once, [n for n in once if n in broken]


def test_first(plan):
    """The lines --test-first prints, and whether it could read every Red: line."""
    lines = red_lines(Checker.strip_comments(Path(plan).read_text()))
    red, once, broken = tally(lines)
    out = [f"TEST-FIRST {len(red)} of {len(red) + len(once)} tests seen failing first "
           f"({len(once)} passed at once, {len(broken)} of them seen failing with the code broken)"]
    out += [f"  - Passed at once, never seen failing: {n}" for n in once if n not in broken]
    unread = [line["line"] for line in lines if not line["tests"]]
    out += [f"  - Can't read, write `Red: <test name>, <test name> — <why>`: {line}" for line in unread]
    return out, not unread


def main(argv):
    if len(argv) > 2 and argv[1] == "--test-first":
        lines, readable = test_first(argv[2])
        print("\n".join(lines))
        return 0 if readable else 1
    if len(argv) > 1 and argv[1] == "--size":
        result, reasons = size(argv[2] if len(argv) > 2 else ".")
        print(f"SIZE {result}")
        for reason in reasons:
            print(f"  - {reason}")
        return 0
    if len(argv) > 1 and argv[1] == "--index":
        root = Path(argv[2] if len(argv) > 2 else ".")
        if not (root / "specs").is_dir():
            print(f"no specs/ folder in {root.resolve()}", file=sys.stderr)
            return 2
        print("\n".join(Checker(root).index()))
        return 0
    root = Path(argv[1] if len(argv) > 1 else ".")
    if not (root / "specs").is_dir():
        print(f"no specs/ folder in {root.resolve()}", file=sys.stderr)
        return 2
    problems = Checker(root).run()
    for severity, rule, path, line, message in sorted(problems, key=lambda p: (p[2], p[3], p[1])):
        print(f"{severity} {rule} {path}:{line} {message}")
    errors = sum(1 for p in problems if p[0] == "ERROR")
    warnings = len(problems) - errors
    print(f"{errors} error(s), {warnings} warning(s)")
    # Validating also measures the change, so the two are one step in /spec.
    result, reasons = size(root)
    print(f"SIZE {result}")
    for reason in reasons:
        print(f"  - {reason}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
