import unittest

from textkit.authors import add, by


class Authors(unittest.TestCase):
    def test_an_author_is_found_by_number(self):
        authors = []
        self.assertEqual(add(authors, "Ada Byron"), 1)
        self.assertEqual(by(authors, 1), "Ada Byron")


if __name__ == "__main__":
    unittest.main()
