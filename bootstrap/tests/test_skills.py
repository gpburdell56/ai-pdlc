"""Unit tests for what every skill's text must hold to."""
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / ".apm" / "skills"


class RequestTest(unittest.TestCase):
    def test_the_request_is_put_in_once(self):
        """Claude Code replaces every $ARGUMENTS, also one that only means "the request"."""
        for skill in sorted(SKILLS.glob("*/SKILL.md")):
            text = skill.read_text(encoding="utf-8")
            with self.subTest(skill=skill.parent.name):
                self.assertEqual(text.count("$ARGUMENTS"), text.count("<request>\n$ARGUMENTS\n</request>"))
                self.assertLessEqual(text.count("$ARGUMENTS"), 1)


if __name__ == "__main__":
    unittest.main()
