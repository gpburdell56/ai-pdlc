"""Tests for tests/baseline.py and tests/baseline_probe.py: the plain requests, the
judgement of a state, and a whole run with a scripted claude.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline  # noqa: E402
import scenarios  # noqa: E402

GOOD = '''
import re
import unicodedata
from pathlib import Path


def word_count(text):
    return len(text.split())


def _words(title):
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    found = re.findall(r"[A-Za-z0-9]+", plain)
    if not found:
        raise ValueError("No Slug for this Title: it has no letters or digits")
    return found


def slugify(title):
    slug = "-".join(_words(title)).lower()
    if len(slug) > 50:
        slug = slug[:51].rpartition("-")[0] or slug[:50]
    return slug


def unique_file_name(folder, title, ext=".txt"):
    stem = "_".join(_words(title))
    name, n = stem + ext, 2
    while (Path(folder) / name).exists():
        name, n = f"{stem}_{n}{ext}", n + 1
    return Path(folder) / name
'''


def probe(source, names):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "textkit").mkdir()
        (Path(d) / "textkit" / "__init__.py").write_text(source)
        r = subprocess.run([sys.executable, str(HERE / "baseline_probe.py"), names], cwd=d, env=baseline.ENV,
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stderr)
        return json.loads(r.stdout)


def missed(found):
    return [p[1] for p in found["probes"] if not p[2]]


class Requests(unittest.TestCase):
    def test_every_scenario_exists_and_starts_from_one_before_it(self):
        all_ = scenarios.load()
        for i, n in enumerate(baseline.NAMES):
            self.assertIn(all_[n]["starts from"], ["bootstrap"] + baseline.NAMES[:i])

    def test_no_plain_request_names_the_package(self):
        all_ = scenarios.load()
        for n in baseline.NAMES:
            self.assertNotRegex(baseline.request(n, all_), r"/\w+|\b\d{3}\b|\bspec\b|criterion|user journey")

    def test_the_command_and_capability_are_dropped(self):
        all_ = {"small": {"requests": ["/spec 001 do it"]}, "new-capability": {"requests": ["/spec add it"]}}
        self.assertEqual(baseline.request("small", all_), "do it")
        self.assertEqual(baseline.request("new-capability", all_), "add it")

    def test_the_reworded_request_asks_for_the_same(self):
        asked = scenarios.load()["shared-component"]["requests"][0]
        self.assertEqual(baseline.PLAIN["shared-component"],
                         asked.replace("/spec generate", "add a function that generates"))

    def test_lineage_leaves_out_what_a_fork_did_not_build_on(self):
        self.assertEqual(baseline.lineage("shared-component", scenarios.load()),
                         ["new-capability", "full-change", "shared-component"])


class Probe(unittest.TestCase):
    ALL = "new-capability,full-change,small,shared-component"

    def test_good_code_passes_every_probe_whatever_its_names_and_parameter_order(self):
        self.assertEqual(missed(probe(GOOD, self.ALL)), [])

    def test_a_limit_that_cuts_a_word(self):
        bad = GOOD.replace('slug[:51].rpartition("-")[0] or slug[:50]', "slug[:50]")
        self.assertIn("no word cut in half", missed(probe(bad, "full-change")))

    def test_a_word_dropped_one_too_early(self):
        self.assertIn("a word that ends at 50 is kept", missed(probe(GOOD.replace(":51]", ":50]"), "full-change")))

    def test_a_name_already_in_the_folder(self):
        self.assertEqual(missed(probe(GOOD.replace(".exists()", ".is_dir()"), "shared-component")),
                         ["never a name already in the folder"])

    def test_a_missing_function_misses_with_the_reason(self):
        found = probe("def word_count(t): return 1\n", "new-capability")
        self.assertEqual(missed(found), ["its function is found"])
        self.assertIn("slug", found["probes"][0][3])

    def test_open_choices_are_reported_not_judged(self):
        found = probe(GOOD, self.ALL)
        self.assertEqual(found["choices"]["slug of 'Crème Brûlée'"], "creme-brulee")
        self.assertIn("ValueError", found["choices"]["file name of ''"])


class Faults(unittest.TestCase):
    def state(self, d, test):
        for f in ("textkit", "tests"):
            (Path(d) / f).mkdir()
        (Path(d) / "tests" / "__init__.py").write_text("")
        (Path(d) / "textkit" / "__init__.py").write_text(
            'def over(n: "int") -> bool:\n    """Doc 1."""\n    return n > 50\n')
        (Path(d) / "tests" / "test_over.py").write_text(
            f"import unittest\nfrom textkit import over\n\nclass T(unittest.TestCase):\n    def test_it(self):\n{test}")

    def test_a_test_at_the_boundary_catches_every_fault(self):
        with tempfile.TemporaryDirectory() as d:
            self.state(d, "        self.assertFalse(over(50))\n        self.assertTrue(over(51))\n")
            before = (Path(d) / "textkit" / "__init__.py").read_text()
            self.assertEqual(baseline.caught(d), (2, 2, []))
            self.assertEqual((Path(d) / "textkit" / "__init__.py").read_text(), before)

    def test_a_test_far_from_the_boundary_misses_them(self):
        with tempfile.TemporaryDirectory() as d:
            self.state(d, "        self.assertTrue(over(99))\n")
            self.assertEqual(baseline.caught(d)[:2], (0, 2))

    def test_no_fault_goes_into_the_code_that_was_there_first(self):
        self.assertEqual(baseline.mutants("def word_count(t):\n    return 1 > 2\n"), [])


CLAUDE = '''#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path
a = sys.argv
prompt, sid, model = a[a.index("-p") + 1], a[a.index("--session-id") + 1], a[a.index("--model") + 1]
code = Path("textkit/__init__.py")
if prompt.startswith("add a function that turns"):
    code.write_text(Path(os.environ["GOOD"]).read_text())
if prompt.startswith("reword"):
    code.write_text(code.read_text().replace("def slugify(title):", "def slugify(title):\\n    \\"\\"\\"Plain.\\"\\"\\""))
log = Path(os.environ["HOME"], ".claude/projects", re.sub(r"[^A-Za-z0-9]", "-", os.getcwd()), sid + ".jsonl")
log.parent.mkdir(parents=True, exist_ok=True)
rows = [{"type": "user", "timestamp": "2026-12-22T10:00:00Z", "message": {"content": prompt}},
        {"type": "assistant", "timestamp": "2026-12-22T10:01:30Z", "message": {"id": "m", "model": model,
         "content": [], "usage": {"input_tokens": 5, "output_tokens": 1000}}}]
log.write_text("".join(json.dumps(r) + "\\n" for r in rows))
print("done")
'''


class WholeRun(unittest.TestCase):
    """run and compare, with a scripted claude and a store whose package side is the same code."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        repo = self.d / "store"
        (repo / "textkit").mkdir(parents=True)
        (repo / "tests").mkdir()
        (repo / "tests" / "__init__.py").write_text("")
        (repo / "tests" / "test_words.py").write_text(
            "import unittest\nfrom textkit import word_count\n\nclass T(unittest.TestCase):\n"
            "    def test_it(self):\n        self.assertEqual(word_count('a b'), 2)\n")
        code = repo / "textkit" / "__init__.py"
        code.write_text("def word_count(text):\n    return len(text.split())\n")
        self.git(repo, "init", "-q", "-b", "main")
        self.commit(repo, "e2e-baseline")
        code.write_text(GOOD)
        for n in baseline.NAMES:
            self.commit(repo, f"e2e-after-{n}")
        good = self.d / "good.py"
        good.write_text(GOOD)
        fake = self.d / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(CLAUDE)
        fake.chmod(0o755)
        # A package run that began before the tags were made and wrote its checks after.
        self.package = self.d / "20200101-000000-e2e-abc1234"
        self.package.mkdir()
        log = self.package / "s.jsonl"
        log.write_text('{"type": "assistant", "timestamp": "2026-12-22T10:00:00Z", "message": '
                       '{"model": "claude-test-1", "content": []}}\n')
        (self.package / "sessions.tsv").write_text("".join(f"{n}.1-spec\t{log}\n" for n in baseline.NAMES))
        (self.package / "checks.txt").write_text("")
        env = {"HOME": str(self.d), "PATH": f"{fake.parent}:{os.environ['PATH']}", "GOOD": str(good),
               "E2E_STORE": str(repo)}
        for p in (mock.patch.dict(os.environ, env), mock.patch.dict(baseline.ENV, env)):
            p.start()
            self.addCleanup(p.stop)

    def git(self, repo, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=repo, check=True,
                       capture_output=True)

    def commit(self, repo, tag):
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", tag)
        self.git(repo, "tag", tag)

    def test_run_then_compare(self):
        work = self.d / "work"
        with contextlib.redirect_stdout(io.StringIO()):
            baseline.main(["run", "--package", str(self.package), str(work)])
        text = (work / "compare.md").read_text()
        self.assertIn("| new-capability | plain | 1.5 | 1k |", text)
        self.assertIn("(claude-test-1)", text)
        self.assertRegex(text, r"\| wording \| plain \| 1/1 \| 8/8 \| yes ")
        self.assertRegex(text, r"\| shared-component \| plain \| 10/10 \| 8/8 \| yes ")
        self.assertIn("### Missed\n\nnone", text)
        self.assertEqual(list((self.d / ".claude" / "projects").iterdir()), [])

    def test_a_tag_from_another_run_is_refused(self):
        late = self.d / "20990101-000000-e2e-abc1234"
        self.package.rename(late)
        with self.assertRaisesRegex(SystemExit, "weren't made by"):
            baseline.main(["run", "--package", str(late), str(self.d / "work")])


if __name__ == "__main__":
    unittest.main()
