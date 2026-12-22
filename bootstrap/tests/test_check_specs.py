"""Tests for .apm/skills/spec/scripts/check_specs.py.

Each test builds a small, valid specs/ tree in a temporary git repo, breaks
exactly one cross-spec link, and checks that the script reports that rule.
Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/spec/scripts/check_specs.py"

GLOSSARY = """\
# Glossary

| Term | Type | Definition | Owning spec |
| --- | --- | --- | --- |
| <!-- Example: Account holder --> | <!-- actor --> | <!-- example --> | <!-- specs/001-x/spec.md --> |
| Editor | actor | A person who writes posts. | |
| Slug | domain term | The URL-safe form of a title. | `specs/001-slugs/spec.md` |
| Title normaliser | component | Turns a title into plain ASCII words. | `specs/components/title-normaliser.md` |
"""

SPEC_001 = """\
# Capability 001: Slugs

Summary: An Editor turns a title into a Slug for the post's URL.

> Related: `specs/002-filenames/spec.md`

## User journey
<!-- 1. **Placeholder** ignored inside comments → AC99 -->
1. **Editor** types a title and gets a **Slug** → AC1

**Alternatives and failures**
- The title has no usable characters → AC2

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a title
- **When** it is slugified
- **Then** the result is lowercase words joined by hyphens

### AC2 — nothing usable
- **Given** a title of punctuation only
- **When** it is slugified
- **Then** the result is empty

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.

## Implementation

**Components used:** [Title normaliser](../components/title-normaliser.md)

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
"""

SPEC_002 = """\
# Capability 002: File names

Summary: An Editor saves a document and gets a unique file name.

> Related: `specs/001-slugs/spec.md`

## User journey
1. **Editor** saves a document and gets a unique file name → AC1

## Requirements & acceptance criteria

### AC1 — unique name
- **Given** a folder with `post.md`
- **When** a document titled "Post" is saved
- **Then** it is named `post-2.md`

## Implementation

**Components used:** `specs/components/title-normaliser.md`

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_names.py` | `textkit/names.py` |
"""

COMPONENT = """\
# Component: Title normaliser

Summary: Turns any title into plain ASCII words, for every capability that names things.

## Guarantees

### G1 — ASCII words
- **Given** any title
- **When** it is normalised
- **Then** the result has only ASCII letters, digits and spaces

## Implementation

| G | Test location | Code |
| --- | --- | --- |
| G1 | `tests/test_norm.py` | `textkit/norm.py` |

## Used by
- `specs/001-slugs/spec.md`
- [002 — File names](../002-filenames/spec.md)
"""

FILES = {
    "specs/glossary.md": GLOSSARY,
    "specs/001-slugs/spec.md": SPEC_001,
    "specs/002-filenames/spec.md": SPEC_002,
    "specs/components/title-normaliser.md": COMPONENT,
    "tests/test_slug.py": "",
    "tests/test_names.py": "",
    "tests/test_norm.py": "",
    "textkit/slug.py": "",
    "textkit/names.py": "",
    "textkit/norm.py": "",
}


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})


class SpecTree(unittest.TestCase):
    """A valid specs/ tree, committed, in a temporary git repo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for path, text in FILES.items():
            self.write(path, text)
        git(self.root, "init", "-q")
        self.commit("valid tree")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text))

    def edit(self, path, old, new):
        p = self.root / path
        text = p.read_text()
        self.assertEqual(text.count(old), 1, f"fixture edit must be unique: {old!r}")
        p.write_text(text.replace(old, new))

    def commit(self, message):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)


class CheckSpecsTest(SpecTree):
    def run_check(self):
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), str(self.root)],
                                capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def assertReports(self, rule, severity="ERROR", code=1):
        rc, out = self.run_check()
        self.assertIn(f"{severity} {rule} ", out)
        self.assertEqual(rc, code, out)
        return out

    # -- the valid tree -------------------------------------------------------
    def test_valid_tree_is_clean(self):
        rc, out = self.run_check()
        self.assertEqual(rc, 0, out)
        self.assertNotIn("ERROR", out)
        self.assertNotIn("WARN", out)

    def test_a_check_also_measures_the_change(self):
        # Validate and measure are one step: the check ends with the --size block.
        self.edit("specs/001-slugs/spec.md", "types a title and gets", "enters a title and receives")
        rc, out = self.run_check()
        self.assertEqual(rc, 0, out)
        self.assertIn("0 error(s), 0 warning(s)\nSIZE wording\n", out)

    def test_a_check_with_errors_still_measures_the_change(self):
        self.edit("specs/001-slugs/spec.md", "### AC1 — basic title", "### AC9 — basic title")
        rc, out = self.run_check()
        self.assertEqual(rc, 1, out)
        self.assertIn("\nSIZE ", out)

    def test_missing_specs_folder_is_a_usage_error(self):
        rc, out = subprocess.run([sys.executable, "-I", str(SCRIPT), str(self.root / "nowhere")],
                                 capture_output=True, text=True).returncode, ""
        self.assertEqual(rc, 2)

    # -- glossary terms as written --------------------------------------------
    # e2e runs: the spec-reviewer's round 1 raised `glossary` for "words" where the glossary has Word.
    def test_a_term_in_lower_case_is_a_warning(self):
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** the slug is empty")
        out = self.assertReports("glossary/lower-case", severity="WARN", code=0)
        self.assertIn("'slug'", out)
        self.assertIn("'Slug'", out)

    def test_a_plural_and_a_term_of_several_words_in_lower_case_are_warnings(self):
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty",
                  "- **Then** no slugs are made, and the title normaliser is not called")
        out = self.assertReports("glossary/lower-case", severity="WARN", code=0)
        self.assertIn("'slugs'", out)
        self.assertIn("'title normaliser'", out)

    def test_a_term_inside_a_longer_term_written_as_is_is_not_a_warning(self):
        # e2e run 2d7df2a: "Title groups" (a component) holds "groups" (the term Group).
        self.edit("specs/glossary.md", "| Editor | actor | A person who writes posts. | |",
                  "| Editor | actor | A person who writes posts. | |\n| Normaliser | domain term | x. | |")
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty",
                  "- **Then** the Title normaliser gives nothing")
        rc, out = self.run_check()
        self.assertNotIn("glossary/lower-case", out)

    def test_a_term_in_code_or_a_link_is_not_a_warning(self):
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty",
                  "- **Then** `slug` is empty, as [the slug rules](../components/title-normaliser.md) say")
        rc, out = self.run_check()
        self.assertNotIn("glossary/lower-case", out)

    # -- the Summary line -----------------------------------------------------
    # /spec routes new work by each spec's Summary line, read with --index, not the whole spec.
    def test_capability_without_a_summary_line(self):
        self.edit("specs/002-filenames/spec.md", "Summary: An Editor saves a document and gets a unique file name.\n\n", "")
        out = self.assertReports("summary/missing")
        self.assertIn("specs/002-filenames/spec.md:", out)

    def test_component_without_a_summary_line(self):
        self.edit("specs/components/title-normaliser.md",
                  "Summary: Turns any title into plain ASCII words, for every capability that names things.\n\n", "")
        self.assertReports("summary/missing")

    def test_an_empty_summary_line_is_missing(self):
        self.edit("specs/002-filenames/spec.md", "Summary: An Editor saves a document and gets a unique file name.",
                  "Summary:")
        self.assertReports("summary/missing")

    def test_a_summary_section_is_a_warning_to_move_it(self):
        # Specs written from the template before the Summary line have a ## Summary section.
        self.edit("specs/002-filenames/spec.md", "Summary: An Editor saves a document and gets a unique file name.\n\n",
                  "## Summary\nAn Editor saves a document and gets a unique file name.\n\n")
        self.assertReports("summary/section", severity="WARN", code=0)

    def test_a_purpose_section_is_a_warning_to_move_it(self):
        self.edit("specs/components/title-normaliser.md",
                  "Summary: Turns any title into plain ASCII words, for every capability that names things.\n\n",
                  "## Purpose\nTurns any title into plain ASCII words.\n\n")
        self.assertReports("summary/section", severity="WARN", code=0)

    # -- ids ------------------------------------------------------------------
    def test_duplicate_criterion_id(self):
        self.edit("specs/001-slugs/spec.md", "### AC2 — nothing usable", "### AC1 — nothing usable")
        self.assertReports("ids/duplicate")

    def test_reused_criterion_id(self):
        self.edit("specs/002-filenames/spec.md", "## Implementation",
                  "### AC2 — old rule\n- **Given** x\n\n## Implementation")
        self.commit("add AC2")
        self.edit("specs/002-filenames/spec.md", "### AC2 — old rule\n- **Given** x\n\n", "")
        self.commit("remove AC2")
        self.edit("specs/002-filenames/spec.md", "## Implementation",
                  "### AC2 — different rule\n- **Given** y\n\n## Implementation")
        self.edit("specs/002-filenames/spec.md", "→ AC1", "→ AC1, AC2")
        self.edit("specs/002-filenames/spec.md", "| AC1 | `tests/test_names.py` | `textkit/names.py` |",
                  "| AC1 | `tests/test_names.py` | `textkit/names.py` |\n| AC2 | `tests/test_names.py` | `textkit/names.py` |")
        self.assertReports("ids/reused")

    # -- journey --------------------------------------------------------------
    def test_journey_names_unknown_criterion(self):
        self.edit("specs/001-slugs/spec.md", "→ AC2", "→ AC2, AC9")
        self.assertReports("journey/unknown-ac")

    def test_criterion_not_reached_from_journey(self):
        self.edit("specs/001-slugs/spec.md", "- The title has no usable characters → AC2\n", "")
        self.assertReports("journey/uncovered-ac")

    def test_journey_actor_not_in_glossary(self):
        self.edit("specs/002-filenames/spec.md", "1. **Editor** saves", "1. **Publisher** saves")
        self.assertReports("glossary/unknown-term")

    # -- implementation table -------------------------------------------------
    def test_criterion_without_implementation_row(self):
        self.edit("specs/001-slugs/spec.md", "| AC2 | `tests/test_slug.py` | `textkit/slug.py` |\n", "")
        self.assertReports("impl/missing-row")

    def test_implementation_row_for_unknown_criterion(self):
        self.edit("specs/001-slugs/spec.md", "| AC2 | `tests/test_slug.py` | `textkit/slug.py` |",
                  "| AC2 | `tests/test_slug.py` | `textkit/slug.py` |\n| AC7 | `tests/test_slug.py` | `textkit/slug.py` |")
        self.assertReports("impl/unknown-row")

    def test_guarantee_without_implementation_row(self):
        self.edit("specs/components/title-normaliser.md", "| G1 | `tests/test_norm.py` | `textkit/norm.py` |\n", "")
        self.assertReports("impl/missing-row")

    def test_missing_code_path_is_only_a_warning(self):
        self.edit("specs/002-filenames/spec.md", "`textkit/names.py`", "`textkit/not_built_yet.py`")
        self.assertReports("impl/missing-path", severity="WARN", code=0)

    # -- components -----------------------------------------------------------
    def test_capability_uses_missing_component(self):
        self.edit("specs/002-filenames/spec.md", "`specs/components/title-normaliser.md`",
                  "`specs/components/title-normaliser.md`, `specs/components/collision-checker.md`")
        self.assertReports("component/missing-spec")

    def test_component_used_by_lacks_a_capability_that_uses_it(self):
        self.edit("specs/components/title-normaliser.md", "- [002 — File names](../002-filenames/spec.md)\n", "")
        self.assertReports("component/not-in-used-by")

    def test_component_used_by_lists_a_capability_that_does_not_use_it(self):
        self.edit("specs/001-slugs/spec.md", "**Components used:** [Title normaliser](../components/title-normaliser.md)",
                  "**Components used:** none")
        self.assertReports("component/used-by-mismatch")

    # -- glossary -------------------------------------------------------------
    def test_glossary_owning_spec_missing(self):
        self.edit("specs/glossary.md", "`specs/001-slugs/spec.md`", "`specs/003-gone/spec.md`")
        self.assertReports("glossary/missing-spec")

    def test_glossary_component_entry_without_spec(self):
        self.edit("specs/glossary.md", "| Title normaliser | component | Turns a title into plain ASCII words. |",
                  "| Title normaliser | component | Turns a title into plain ASCII words. |\n"
                  "| Collision checker | component | Finds a free file name. | |")
        self.assertReports("glossary/component-without-spec")

    def test_component_spec_without_glossary_entry(self):
        self.edit("specs/glossary.md",
                  "| Title normaliser | component | Turns a title into plain ASCII words. | `specs/components/title-normaliser.md` |\n", "")
        self.assertReports("glossary/component-not-defined")

    # -- headings say what kind of spec a file is ------------------------------
    def test_capability_heading_without_kind(self):
        self.edit("specs/001-slugs/spec.md", "# Capability 001: Slugs", "# 001 — Slugs")
        self.assertReports("heading/capability")

    def test_capability_heading_number_differs_from_folder(self):
        self.edit("specs/002-filenames/spec.md", "# Capability 002: File names", "# Capability 003: File names")
        self.assertReports("heading/capability")

    def test_component_heading_without_kind(self):
        self.edit("specs/components/title-normaliser.md", "# Component: Title normaliser", "# Title normaliser")
        self.assertReports("heading/component")

    # -- links between specs --------------------------------------------------
    def test_link_to_missing_spec_file(self):
        self.edit("specs/002-filenames/spec.md", "> Related: `specs/001-slugs/spec.md`",
                  "> Related: `specs/001-slugs/spec.md`, `specs/009-nothing/spec.md`")
        self.assertReports("links/missing-file")

    def test_one_way_link_between_capabilities(self):
        self.edit("specs/002-filenames/spec.md", "> Related: `specs/001-slugs/spec.md`\n", "")
        self.assertReports("links/one-way")

    def test_shipped_templates_do_not_crash_the_checker(self):
        assets = SCRIPT.parent.parent / "assets"
        self.write("specs/003-template/spec.md", (assets / "spec-template.md").read_text())
        rc, out = self.run_check()
        self.assertNotIn("Traceback", out)


NEXT_LINE = ("NEXT once you know the capability: look for its open branch, read its spec, "
             "then write the size line, before any other read, question or edit")


class IndexTest(SpecTree):
    """--index prints one line per capability and component: what /spec routes new work by."""

    def run_index(self):
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), "--index", str(self.root)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()

    def test_one_line_per_capability_and_component(self):
        self.assertEqual(self.run_index(), [
            "INDEX 2 capabilities, 1 component; next folder number 003",
            "001-slugs: Slugs — An Editor turns a title into a Slug for the post's URL. (components: title-normaliser)",
            "002-filenames: File names — An Editor saves a document and gets a unique file name. "
            "(components: title-normaliser)",
            "component title-normaliser: Title normaliser — Turns any title into plain ASCII words, "
            "for every capability that names things. (used by: 001-slugs, 002-filenames)",
            NEXT_LINE,
        ])

    def test_ends_with_the_steps_before_the_size_line(self):
        # The size line came late in runs that routed with --index; its output says what comes next.
        lines = self.run_index()
        self.assertEqual(lines[-1], NEXT_LINE)
        self.assertLess(lines[-1].index("branch"), lines[-1].index("spec"))
        self.assertLess(lines[-1].index("spec"), lines[-1].index("size line"))

    def test_a_summary_section_is_read_too(self):
        self.edit("specs/002-filenames/spec.md", "Summary: An Editor saves a document and gets a unique file name.\n\n",
                  "## Summary\nAn Editor saves a document\nand gets a unique file name.\n\n")
        self.assertIn("002-filenames: File names — An Editor saves a document and gets a unique file name. "
                      "(components: title-normaliser)", self.run_index())

    def test_no_summary_and_no_components(self):
        self.write("specs/003-tags/spec.md", "# Capability 003: Tags\n\n## Implementation\n")
        lines = self.run_index()
        self.assertEqual(lines[0], "INDEX 3 capabilities, 1 component; next folder number 004")
        self.assertIn("003-tags: Tags — (no summary)", lines)

    def test_an_empty_tree(self):
        for f in ("specs/001-slugs/spec.md", "specs/002-filenames/spec.md", "specs/components/title-normaliser.md"):
            (self.root / f).unlink()
        self.assertEqual(self.run_index(), ["INDEX 0 capabilities, 0 components; next folder number 001", NEXT_LINE])


class SizeTest(SpecTree):
    """--size compares specs/ with where the branch left the default branch and names the size of the change."""

    def run_size(self):
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), "--size", str(self.root)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def assertSize(self, size):
        out = self.run_size()
        self.assertEqual(out.splitlines()[0], f"SIZE {size}", out)
        return out

    def test_no_change_is_wording(self):
        self.assertSize("wording")

    def on_a_branch_from_origin(self, default="main"):
        """The tree pushed to an origin's default branch, and a spec/ branch from it."""
        origin = self.root / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        (self.root / ".git" / "info" / "exclude").write_text("origin.git/\n")
        git(self.root, "remote", "add", "origin", str(origin))
        git(self.root, "push", "-q", "origin", f"HEAD:{default}")
        git(self.root, "fetch", "-q", "origin")
        git(self.root, "remote", "set-head", "origin", default)
        git(self.root, "checkout", "-qb", "spec/001-change")

    def test_an_amended_plan_is_measured_from_where_the_branch_left_the_default_branch(self):
        # Cold read 2026-12-21: amending measured only the amendment, against the
        # first /spec commit on the branch, so a change that had grown to full read small.
        self.on_a_branch_from_origin()
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        self.commit("Spec 001: AC2 raises")
        self.edit("specs/001-slugs/spec.md", "lowercase words joined by hyphens", "lowercase words joined by underscores")
        out = self.assertSize("full")
        self.assertIn("AC1, AC2", out)

    def test_a_branch_whose_change_is_committed_is_still_measured(self):
        self.on_a_branch_from_origin(default="trunk")
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        self.commit("Spec 001: AC2 raises")
        self.assertIn("AC2", self.assertSize("small"))

    def test_journey_text_only_is_wording(self):
        self.edit("specs/001-slugs/spec.md", "types a title and gets", "enters a title and receives")
        self.assertSize("wording")

    def test_plans_and_retro_files_are_ignored(self):
        self.write("specs/plans/001-cap-length.md", "# Plan\n\n## Tasks\n- [ ] (AC3) x\n")
        self.write("specs/001-slugs/retros/2026-01-01.md", "# Retro\n")
        self.assertSize("wording")

    def test_one_changed_criterion_is_small(self):
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        out = self.assertSize("small")
        self.assertIn("AC2", out)

    def test_one_added_criterion_is_small(self):
        self.edit("specs/001-slugs/spec.md", "## Decisions",
                  "### AC3 — long titles\n- **Given** a long title\n- **When** it is slugified\n"
                  "- **Then** the result is at most 50 characters\n\n## Decisions")
        self.assertSize("small")

    def test_implementation_only_is_small(self):
        self.edit("specs/001-slugs/spec.md", "| AC1 | `tests/test_slug.py` | `textkit/slug.py` |",
                  "| AC1 | `tests/test_slug.py` | `textkit/slugs.py` |")
        self.assertSize("small")

    def test_two_changed_criteria_is_full(self):
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        self.edit("specs/001-slugs/spec.md", "lowercase words joined by hyphens", "lowercase words joined by underscores")
        self.assertSize("full")

    def test_changed_decision_is_full(self):
        self.edit("specs/001-slugs/spec.md", "Chosen over underscores", "Chosen over dots")
        out = self.assertSize("full")
        self.assertIn("D1", out)

    def test_glossary_change_is_full(self):
        self.edit("specs/glossary.md", "A person who writes posts.", "A person who writes and edits posts.")
        out = self.assertSize("full")
        self.assertIn("glossary term(s) changed: Editor", out)

    def test_removed_glossary_term_is_full(self):
        self.edit("specs/glossary.md", "| Editor | actor | A person who writes posts. | |\n", "")
        out = self.assertSize("full")
        self.assertIn("glossary term(s) removed: Editor", out)

    def test_added_glossary_term_alone_is_wording(self):
        # 2026-12-21: adding a term changes the meaning of nothing already written; changing or removing one can.
        # With nothing else, there is nothing to plan or build.
        self.edit("specs/glossary.md", "| Slug |", "| Reader | actor | A person who reads posts. | |\n| Slug |")
        out = self.assertSize("wording")
        self.assertIn("glossary term(s) added: Reader", out)

    def test_added_glossary_term_with_one_changed_criterion_is_small(self):
        self.edit("specs/glossary.md", "| Slug |", "| Reader | actor | A person who reads posts. | |\n| Slug |")
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        self.assertSize("small")

    def test_glossary_text_outside_the_table_is_full(self):
        self.edit("specs/glossary.md", "# Glossary\n", "# Glossary\n\nTerms are in British English.\n")
        out = self.assertSize("full")
        self.assertIn("the glossary's text changed", out)

    def test_component_guarantee_change_is_full(self):
        self.edit("specs/components/title-normaliser.md", "ASCII letters, digits and spaces", "ASCII letters and digits")
        out = self.assertSize("full")
        self.assertIn("G1", out)

    def test_component_implementation_change_is_full(self):
        self.edit("specs/components/title-normaliser.md", "| G1 | `tests/test_norm.py` | `textkit/norm.py` |",
                  "| G1 | `tests/test_norm.py` | `textkit/normalise.py` |")
        self.assertSize("full")

    def test_component_wording_is_wording(self):
        self.edit("specs/components/title-normaliser.md", "# Component: Title normaliser\n",
                  "# Component: Title normaliser\n\nTurns any title into plain ASCII words.\n")
        self.assertSize("wording")

    def test_component_wording_with_a_small_capability_change_is_small(self):
        self.edit("specs/components/title-normaliser.md", "# Component: Title normaliser\n",
                  "# Component: Title normaliser\n\nTurns any title into plain ASCII words.\n")
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        self.assertSize("small")

    def test_new_component_is_full(self):
        self.write("specs/components/collision-checker.md", "# Component: Collision checker\n")
        self.assertSize("full")

    def test_two_capabilities_changed_is_full(self):
        self.edit("specs/001-slugs/spec.md", "- **Then** the result is empty", "- **Then** a ValueError is raised")
        self.edit("specs/002-filenames/spec.md", "it is named `post-2.md`", "it is named `post_2.md`")
        self.assertSize("full")

    def test_new_capability_is_full(self):
        self.write("specs/003-new/spec.md", "# Capability 003: New\n")
        self.assertSize("full")


if __name__ == "__main__":
    unittest.main()


class TestFirstTest(unittest.TestCase):
    """--test-first counts a plan's Red and Green lines for the record's Process line."""

    def run_plan(self, tasks):
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "001-x.md"
            plan.write_text("# 001-x: a change\n\n## Tasks\n<!-- - Red: (AC9) test_ac9_x fails: example -->\n"
                            + textwrap.dedent(tasks) + "\n## Definition of done\n- [ ] done\n")
            result = subprocess.run([sys.executable, "-I", str(SCRIPT), "--test-first", str(plan)],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_red_then_green(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a slug
              - Red: (AC1) test_ac1_slug fails: no slugify
              - Green: (AC1) test_ac1_slug
            """)
        self.assertEqual(out, "TEST-FIRST 1 of 1 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_green_without_red_is_listed_and_counted(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a slug
              - Red: (AC1) test_ac1_slug fails: no slugify
              - Green: (AC1) test_ac1_slug
            - [x] (AC2) an empty title is refused
              - Green: (AC2) test_ac2_empty
            """)
        self.assertIn("TEST-FIRST 1 of 2 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n", out)
        self.assertIn("  - Green with no Red before it: (AC2) test_ac2_empty\n", out)

    def test_red_after_green_does_not_count(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a slug
              - Green: (AC1) test_ac1_slug
              - Red: (AC1) test_ac1_slug fails: no slugify
            """)
        self.assertIn("Green with no Red before it: (AC1) test_ac1_slug", out)

    def test_several_tests_on_one_line(self):
        out = self.run_plan("""\
            - [x] (AC3) bad titles are refused
              - Red: (AC3) 3 test_ac3_* tests fail: no ValueError raised
              - Green: (AC3) 3 test_ac3_* tests
            - [x] (AC4) digits stay
              - Red: (AC4) test_ac4_digits fails: digits dropped
              - Green: (AC4) test_ac4_digits, test_ac4_only_digits
            """)
        self.assertIn("TEST-FIRST 4 of 5 tests seen failing first", out)
        self.assertIn("Green with no Red before it: (AC4) test_ac4_only_digits", out)
        self.assertNotIn("(AC3)", out)

    def test_a_count_of_several_patterns_and_a_red_again(self):
        # From the plan of e2e run 2d7df2a's 001-length-cap (issue #88 in the test repo).
        out = self.run_plan("""\
            - [x] (AC3) long titles are cut
              - Red: (AC3) test_ac3_drops_last and test_ac3_keeps_leading fail: no limit
              - Green: (AC3) test_ac3_drops_last, test_ac3_keeps_leading
              - Red: (AC3) 4 test_ac3_over_long_* and test_ac3_cut_* tests fail: comes back whole
              - Green: (AC3) test_ac3_over_long_is_cut, test_ac3_cut_keeps_marks
              - Red: (AC3) test_ac3_cut_one_mark and test_ac3_cut_several_marks still fail with a plain cut: marks lost
              - Green: (AC3) test_ac3_cut_one_mark, test_ac3_cut_several_marks
            """)
        self.assertEqual(out, "TEST-FIRST 6 of 6 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_bare_count_with_the_names_after_it(self):
        # e2e run fa0a900's 001-slugs: counted as 1 test, so the record said 12 of 14.
        out = self.run_plan("""\
            - [x] (AC2) accents stay
              - Red: (AC2) 3 tests fail: test_ac2_a, test_ac2_b, test_ac2_c — marks split groups
              - Green: (AC2) test_ac2_a, test_ac2_b, test_ac2_c
            """)
        self.assertEqual(out, "TEST-FIRST 3 of 3 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_bare_count_with_the_names_in_brackets_after_it(self):
        # e2e run 9140738's stopped-plan: two names kept a bracket, so 15 for 13.
        out = self.run_plan("""\
            - [x] (AC6) a task
              - Red: (AC6) 3 tests fail (test_ac6_a, test_ac6_b, test_ac6_c): no ValueError raised, or the wrong one
              - Green: (AC6) test_ac6_a, test_ac6_b, test_ac6_c
            """)
        self.assertEqual(out, "TEST-FIRST 3 of 3 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_count_with_a_note_after_it(self):
        # Test repo issue #105, sent by Retro 001 in e2e run fa0a900: it read "2 of 5".
        out = self.run_plan("""\
            - [x] (AC1) a task
              - Red: (AC1) 3 test_ac1_* tests (a, b) fail: x
              - Green: (AC1) 3 test_ac1_* tests
            """)
        self.assertEqual(out, "TEST-FIRST 3 of 3 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_later_red_a_pattern_matches_is_a_new_test(self):
        # e2e run c41637c's 002-file-names: read as "failing again", so 28 of 29.
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a name
              - Red: (AC1) 2 test_ac1_* tests fail: stub returns ""
              - Green: (AC1) 2 test_ac1_* tests
            - [x] (AC1) it is exported
              - Red: (AC1) test_ac1_exported fails: no such name
              - Green: (AC1) test_ac1_exported
            """)
        self.assertEqual(out, "TEST-FIRST 3 of 3 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_two_reds_with_the_same_pattern_are_different_tests(self):
        # e2e run ebb92b7's 001-length-cap, read by the fix for c41637c: 4 of 8.
        out = self.run_plan("""\
            - [x] (AC3) cut
              - Red: (AC3) 3 test_ac3_* tests (a, b, c) fail: not shortened
              - Green: (AC3) 3 test_ac3_* tests
              - Red: (AC3) 4 test_ac3_* tests (d, e, f, g) fail: not cut
              - Green: (AC3) 4 test_ac3_* tests
            """)
        self.assertEqual(out, "TEST-FIRST 7 of 7 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_test_changed_and_passed_at_once_again_is_counted_once(self):
        # e2e run 2530e2f's 001-length-cap: 8 for 7 tests.
        out = self.run_plan("""\
            - [x] (AC4) accents
              - Red: (AC4) test_ac4_accents passed at once — the loop covers it; fails with the check removed
              - Green: (AC4) test_ac4_accents
              - Red: (AC4) test_ac4_accents changed to 11 runs: passed at once — covered; fails with the check removed
              - Green: (AC4) test_ac4_accents
            """)
        self.assertEqual(out, "TEST-FIRST 0 of 1 tests seen failing first (1 passed at once, 1 of them seen failing with the code broken)\n")

    def test_a_count_and_a_name_on_one_green_line(self):
        # e2e run 2530e2f's 001-slugs: /build split the line to get the count right.
        out = self.run_plan("""\
            - [x] (AC2) fold
              - Red: (AC2) 2 test_ac2_* tests fail: not folded
              - Red: (AC2) test_ac2_sharp_s_splits fails: ß kept
              - Green: (AC2) 2 test_ac2_* tests, test_ac2_sharp_s_splits
            """)
        self.assertEqual(out, "TEST-FIRST 3 of 3 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_count_with_its_file(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a file name
              - Red: (AC1) 6 test_ac1_* tests in tests/test_file_name.py fail: stub returns ""
              - Green: (AC1) 6 test_ac1_* tests
            """)
        self.assertEqual(out, "TEST-FIRST 6 of 6 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_a_green_matched_by_a_red_pattern(self):
        out = self.run_plan("""\
            - [x] (AC3) bad titles are refused
              - Red: (AC3) 2 test_ac3_* tests fail: no ValueError raised
              - Green: (AC3) test_ac3_empty, test_ac3_blank
            """)
        self.assertEqual(out, "TEST-FIRST 2 of 2 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")

    def test_passed_at_once(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a slug
              - Red: (AC1) test_ac1_slug fails: no slugify
              - Green: (AC1) test_ac1_slug
              - Red: (AC1) test_ac1_unicode passed at once — the slugify above covers it
            """)
        self.assertEqual(out, "TEST-FIRST 1 of 2 tests seen failing first (1 passed at once, 0 of them seen failing with the code broken)\n"
                              "  - Passed at once, never seen failing: (AC1) test_ac1_unicode\n")

    def test_passed_at_once_then_seen_failing_with_the_code_broken(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a slug
              - Red: (AC1) test_ac1_slug fails: no slugify
              - Green: (AC1) test_ac1_slug
              - Red: (AC1) test_ac1_unicode passed at once — the slugify above covers it; fails with its lower() call removed
            """)
        self.assertEqual(out, "TEST-FIRST 1 of 2 tests seen failing first (1 passed at once, 1 of them seen failing with the code broken)\n")

    def test_the_forms_build_writes(self):
        out = self.run_plan("""\
            - [x] (AC4) long titles
              - Red: (AC4) 2 test_ac4_* tests fail: no cut
              - Green: (AC4) 2 test_ac4_* tests. Next, the break for the two that passed at once
              - Red: (AC4) test_ac4_c and test_ac4_d passed at once — G3 cuts at 50; both fail with the limit raised to 60
              - Green: (AC4) test_ac4_c and test_ac4_d
              - Red: (AC4) test_ac4_e passed at once — G3 cuts at 50; fails when the cut keeps the hyphen
            """)
        self.assertEqual(out, "TEST-FIRST 2 of 5 tests seen failing first (3 passed at once, 3 of them seen failing with the code broken)\n")

    def test_the_criterion_must_match(self):
        out = self.run_plan("""\
            - [x] (AC1) a title becomes a slug
              - Red: (AC1) test_slug fails: no slugify
              - Green: (AC2) test_slug
            """)
        self.assertIn("Green with no Red before it: (AC2) test_slug", out)

    def test_no_test_lines(self):
        out = self.run_plan("- [x] (AC1) docs only\n")
        self.assertEqual(out, "TEST-FIRST 0 of 0 tests seen failing first (0 passed at once, 0 of them seen failing with the code broken)\n")
