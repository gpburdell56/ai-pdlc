import unittest

from textkit.authors import add, by, lines


class Authors(unittest.TestCase):
    def test_an_author_is_found_by_number(self):
        authors = []
        self.assertEqual(add(authors, "Ada Byron"), 1)
        self.assertEqual(by(authors, 1), "Ada Byron")


class Lines(unittest.TestCase):
    def test_002_ac1_one_line_for_each_author_in_the_order_added(self):
        authors = []
        for name in ("Bo Li", "Ada Byron"):
            add(authors, name)
        self.assertEqual(lines(authors), "1: Bo Li\n2: Ada Byron")

    def test_002_ac2_no_authors_give_no_lines(self):
        self.assertEqual(lines([]), "")


if __name__ == "__main__":
    unittest.main()
