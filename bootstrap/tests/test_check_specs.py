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

**Components used:** [Title normaliser](../components/title-normaliser.md)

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
"""

SPEC_002 = """\
# Capability 002: File names

Summary: An Editor saves a document and gets a unique file name.

**Components used:** `specs/components/title-normaliser.md`

> Related: `specs/001-slugs/spec.md`

## User journey
1. **Editor** saves a document and gets a unique file name → AC1

## Requirements & acceptance criteria

### AC1 — unique name
- **Given** a folder with `post.md`
- **When** a document titled "Post" is saved
- **Then** it is named `post-2.md`
"""

COMPONENT = """\
# Component: Title normaliser

Summary: Turns any title into plain ASCII words, for every capability that names things.

## Guarantees

### G1 — ASCII words
- **Given** any title
- **When** it is normalised
- **Then** the result has only ASCII letters, digits and spaces

## Used by
- `specs/001-slugs/spec.md`
- [002 — File names](../002-filenames/spec.md)
"""

FILES = {
    "specs/glossary.md": GLOSSARY,
    "specs/001-slugs/spec.md": SPEC_001,
    "specs/002-filenames/spec.md": SPEC_002,
    "specs/components/title-normaliser.md": COMPONENT,
    "tests/test_slug.py": "def test_001_ac1_joins_words(): ...\ndef test_001_ac2_nothing_usable(): ...\n",
    "tests/test_names.py": "def test_002_ac1_unique_name(): ...\n",
    "tests/test_norm.py": "def test_title_normaliser_g1_ascii_words(): ...\n",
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

    def test_a_check_ends_with_its_counts(self):
        # Changes have no size: the check measures nothing, on the diff or otherwise.
        self.edit("specs/001-slugs/spec.md", "types a title and gets", "enters a title and receives")
        rc, out = self.run_check()
        self.assertEqual((rc, out), (0, "0 error(s), 0 warning(s)\n"))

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

    def test_another_file_in_specs_needs_a_summary_line(self):
        self.write("specs/design.md", "# Design\n\n## Colours\n")
        self.assertIn("specs/design.md:", self.assertReports("summary/missing"))
        self.write("specs/design.md", "# Design\n\nSummary: How every screen looks and reads.\n\n## Colours\n")
        self.assertEqual(self.run_check()[0], 0)

    def test_the_files_every_change_reads_and_plans_need_no_summary_line(self):
        for name in ("constitution.md", "findings.md", "README.md", "plans/001-x.md", "components/README.md"):
            self.write(f"specs/{name}", "# X\n")
        self.assertEqual(self.run_check(), (0, "0 error(s), 0 warning(s)\n"))

    # -- ids ------------------------------------------------------------------
    def test_duplicate_criterion_id(self):
        self.edit("specs/001-slugs/spec.md", "### AC2 — nothing usable", "### AC1 — nothing usable")
        self.assertReports("ids/duplicate")

    def test_two_capabilities_with_one_number(self):
        # Two branches that each took 002 merge without a git conflict (e2e 719af47).
        text = (self.root / "specs/002-filenames/spec.md").read_text()
        self.write("specs/002-hashtags/spec.md", text)
        out = self.assertReports("ids/capability-number")
        self.assertIn("002-filenames", out)
        self.assertIn("002-hashtags", out)

    def test_reused_criterion_id(self):
        self.edit("specs/002-filenames/spec.md", "### AC1 — unique name",
                  "### AC2 — old rule\n- **Given** x\n\n### AC1 — unique name")
        self.commit("add AC2")
        self.edit("specs/002-filenames/spec.md", "### AC2 — old rule\n- **Given** x\n\n", "")
        self.commit("remove AC2")
        self.edit("specs/002-filenames/spec.md", "### AC1 — unique name",
                  "### AC2 — different rule\n- **Given** y\n\n### AC1 — unique name")
        self.edit("specs/002-filenames/spec.md", "→ AC1", "→ AC1, AC2")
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

    # -- tests named by id ----------------------------------------------------
    # Specs hold no table of tests and code: a test's name says which criterion it proves.
    def test_a_criterion_no_test_names_is_a_warning(self):
        self.edit("tests/test_slug.py", "def test_001_ac2_nothing_usable(): ...\n", "")
        out = self.assertReports("tests/missing", severity="WARN", code=0)
        self.assertIn("001 AC2", out)
        self.assertEqual(out.count("tests/missing"), 1)

    def test_a_guarantee_no_test_names_is_a_warning(self):
        self.write("tests/test_norm.py", "def test_ascii_words(): ...\n")
        self.assertIn("title-normaliser G1", self.assertReports("tests/missing", severity="WARN", code=0))

    def test_an_id_without_the_capability_number_does_not_count(self):
        # Every capability has an AC1, so `test_ac1` alone says nothing.
        self.write("tests/test_names.py", "def test_ac1_unique_name(): ...\n")
        self.assertIn("002 AC1", self.assertReports("tests/missing", severity="WARN", code=0))

    def test_ids_in_other_test_styles_count(self):
        self.write("tests/test_slug.py", "")
        self.write("web/slug.test.ts", "it('001-AC1: joins words', f)\nit('gives nothing (001 AC2)', f)\n")
        self.assertEqual(self.run_check(), (0, "0 error(s), 0 warning(s)\n"))

    def test_one_test_can_name_two_criteria(self):
        self.write("tests/test_slug.py", "def test_001_ac1_ac2_together(): ...\n")
        self.assertEqual(self.run_check(), (0, "0 error(s), 0 warning(s)\n"))

    def test_ac1_is_not_ac10_and_a_longer_number_is_not_the_capability(self):
        self.write("tests/test_names.py", "def test_002_ac10_x(): ...\nx = '1002_ac1'\n")
        out = self.assertReports("tests/missing", severity="WARN", code=0)
        self.assertIn("002 AC1", out)

    def test_an_id_in_a_document_or_a_spec_is_not_a_test(self):
        self.write("tests/test_names.py", "")
        self.write("README.md", "002-AC1 is about names.\n")
        self.write("specs/plans/002-names.md", "- [ ] (002 AC1) x\n")
        self.assertReports("tests/missing", severity="WARN", code=0)

    def test_a_test_not_committed_yet_counts(self):
        self.edit("tests/test_slug.py", "def test_001_ac2_nothing_usable(): ...\n", "")
        self.write("tests/test_new.py", "def test_001_ac2_nothing_usable(): ...\n")
        self.assertEqual(self.run_check(), (0, "0 error(s), 0 warning(s)\n"))

    def test_a_test_that_names_a_criterion_the_spec_does_not_have_is_a_warning(self):
        self.write("tests/test_old.py", "\ndef test_001_ac7_removed_rule(): ...\ndef test_title_normaliser_g4_x(): ...\n")
        out = self.assertReports("tests/unknown-id", severity="WARN", code=0)
        self.assertIn("tests/test_old.py:2 ", out)
        self.assertIn("tests/test_old.py:3 ", out)

    def test_without_git_the_tests_are_not_looked_for(self):
        self.write("tests/test_slug.py", "")
        (self.root / ".git").rename(self.root / "not-git")
        self.assertNotIn("tests/missing", self.run_check()[1])

    # -- specs written before the Implementation section went ------------------
    def test_an_implementation_section_is_a_warning_and_its_components_still_count(self):
        self.edit("specs/001-slugs/spec.md", "**Components used:** [Title normaliser](../components/title-normaliser.md)\n\n", "")
        path = self.root / "specs/001-slugs/spec.md"
        path.write_text(path.read_text() + "\n## Implementation\n\n**Components used:** [Title normaliser]"
                        "(../components/title-normaliser.md)\n\n| AC | Test location | Code |\n| --- | --- | --- |\n"
                        "| AC1 | `tests/gone.py` | `x.py` |\n")
        out = self.assertReports("impl/section", severity="WARN", code=0)
        self.assertIn("0 error(s), 1 warning(s)", out)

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
        ])

    def test_a_summary_section_is_read_too(self):
        self.edit("specs/002-filenames/spec.md", "Summary: An Editor saves a document and gets a unique file name.\n\n",
                  "## Summary\nAn Editor saves a document\nand gets a unique file name.\n\n")
        self.assertIn("002-filenames: File names — An Editor saves a document and gets a unique file name. "
                      "(components: title-normaliser)", self.run_index())

    def test_no_summary_and_no_components(self):
        self.write("specs/003-tags/spec.md", "# Capability 003: Tags\n")
        lines = self.run_index()
        self.assertEqual(lines[0], "INDEX 3 capabilities, 1 component; next folder number 004")
        self.assertIn("003-tags: Tags — (no summary)", lines)

    def test_other_files_are_listed_last(self):
        self.write("specs/design.md", "# Design\n\nSummary: How every screen looks and reads.\n")
        self.write("specs/001-slugs/examples.md", "# Slug examples\n")
        lines = self.run_index()
        self.assertEqual(lines[0], "INDEX 2 capabilities, 1 component; next folder number 003")
        self.assertEqual(lines[-2:], ["file specs/001-slugs/examples.md: Slug examples — (no summary)",
                                      "file specs/design.md: Design — How every screen looks and reads."])

    def test_an_empty_tree(self):
        for f in ("specs/001-slugs/spec.md", "specs/002-filenames/spec.md", "specs/components/title-normaliser.md"):
            (self.root / f).unlink()
        self.assertEqual(self.run_index(), ["INDEX 0 capabilities, 0 components; next folder number 001"])

    def test_a_number_taken_on_an_unmerged_branch_is_skipped(self):
        git(self.root, "checkout", "-qb", "work")
        self.write("specs/003-tags/spec.md", "# Capability 003: Tags\n")
        self.commit("tags")
        git(self.root, "update-ref", "refs/remotes/origin/change/tags", "HEAD")
        git(self.root, "checkout", "-q", "-")
        self.assertEqual(self.run_index()[0], "INDEX 2 capabilities, 1 component; next folder number 004")

    def test_a_number_taken_on_a_local_unmerged_branch_is_skipped(self):
        git(self.root, "checkout", "-qb", "spec/003-tags")
        self.write("specs/003-tags/spec.md", "# Capability 003: Tags\n")
        self.commit("tags")
        git(self.root, "checkout", "-q", "-")
        self.assertEqual(self.run_index()[0], "INDEX 2 capabilities, 1 component; next folder number 004")


if __name__ == "__main__":
    unittest.main()
