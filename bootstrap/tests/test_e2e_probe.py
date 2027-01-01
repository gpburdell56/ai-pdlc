"""Tests for tests/e2e_probe.py: does the finished code do what the scenarios' requests ask?

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e2e_probe  # noqa: E402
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

SLUG_60 = GOOD.replace("50", "60").replace("51", "61")
MERGED = SLUG_60.replace('"_".join(_words(title))', '"_".join(_words(title))[:80]')


def probe(source, names):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "textkit").mkdir()
        (Path(d) / "textkit" / "__init__.py").write_text(source)
        r = subprocess.run([sys.executable, "-B", str(HERE / "e2e_probe.py"), names], cwd=d,
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stderr)
        return json.loads(r.stdout)


def missed(found):
    return [p[1] for p in found if not p[2]]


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
        self.assertIn("slug", found[0][3])


class ParallelProbe(unittest.TestCase):
    NAMES = "new-capability,shared-component,parallel-component"

    def test_both_limits_hold(self):
        self.assertEqual(missed(probe(MERGED, self.NAMES)), [])

    def test_one_sides_limit_lost_in_the_merge(self):
        self.assertEqual(missed(probe(MERGED.replace("[:80]", "[:50]"), self.NAMES)),
                         ["a file name of exactly 80 stays whole"])
        self.assertEqual(missed(probe(MERGED.replace("60", "50").replace("61", "51"), self.NAMES)),
                         ["a slug of exactly 60 stays whole"])


class Lineage(unittest.TestCase):
    def test_it_leaves_out_what_a_fork_did_not_build_on(self):
        self.assertEqual(e2e_probe.lineage("shared-component", scenarios.load()),
                         ["new-capability", "full-change", "shared-component"])

    def test_it_leaves_out_a_request_a_later_one_replaced(self):
        self.assertEqual(e2e_probe.lineage("parallel-component", scenarios.load()),
                         ["new-capability", "shared-component", "parallel-component"])


if __name__ == "__main__":
    unittest.main()
