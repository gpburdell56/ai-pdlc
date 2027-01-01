"""Tests for tests/headless.py: each side's tests on the other side's code. test_later.py tests the rest.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import headless  # noqa: E402


class Cross(unittest.TestCase):
    """Each side's tests on the other side's code."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)

    def side(self, name, code, test):
        for path, text in (("shop/__init__.py", code), ("tests/__init__.py", ""), ("tests/test_it.py", (
                "import unittest\nimport shop\n\n\nclass T(unittest.TestCase):\n" + test))):
            f = self.d / name / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
        return self.d / name

    def test_what_fails_is_grouped_with_behaviour_before_names(self):
        a = self.side("a", "def price(n):\n    return n\n", "    def test_a(self):\n        self.assertEqual(shop.price(1), 1)\n")
        b = self.side("b", "def price(n):\n    return n + 1\n\n\ndef cost():\n    return 3\n", "".join(
            f"    def test_{t}(self):\n        self.assertEqual({x})\n"
            for t, x in (("b1", "shop.price(1), 2"), ("b2", "shop.cost(), 3"), ("b3", "shop.cost(), 3"))))
        ran, groups = headless.cross(a, b)
        self.assertEqual(ran, 3)
        self.assertEqual([len(tests) for _, tests in groups], [1, 2])
        self.assertIn("1 != 2", groups[0][0])
        self.assertIn("has no attribute 'cost'", groups[1][0])
        self.assertIn("test_b2", groups[1][1][0])
        self.assertIn("def price(n):\n    return n\n", (a / "shop/__init__.py").read_text())  # neither side changed
        self.assertIn("test_a", (a / "tests/test_it.py").read_text())

    def test_tests_that_never_end_say_so(self):
        a = self.side("a", "", "    def test_a(self):\n        pass\n")
        b = self.side("b", "", "    def test_b(self):\n        while True:\n            pass\n")
        self.assertEqual(headless.cross(a, b, timeout=1), (0, [("the tests didn't end in 1 seconds", ["all"])]))

    def test_the_report_has_both_directions_and_not_a_side_on_itself(self):
        a = self.side("a", "X = 1\n", "    def test_a(self):\n        self.assertEqual(shop.X, 1)\n")
        b = self.side("b", "X = 2\n", "    def test_b(self):\n        self.assertEqual(shop.X, 2)\n")
        text = "\n".join(headless.crossed({"plain": a, "package": b}))
        self.assertIn("package's tests on plain's code: 1 failures, 1 tests run", text)
        self.assertIn("plain's tests on package's code", text)
        self.assertNotIn("plain's tests on plain's code", text)


if __name__ == "__main__":
    unittest.main()
