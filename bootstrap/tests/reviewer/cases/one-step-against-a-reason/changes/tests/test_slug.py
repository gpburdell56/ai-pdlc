import unittest

from textkit.slug import slugify


class Slugify(unittest.TestCase):
    def test_001_ac1_joins_lowercase_words_with_underscores(self):
        self.assertEqual(slugify("Hello, World"), "hello_world")

    def test_001_ac2_no_letters_or_digits_gives_an_empty_slug(self):
        self.assertEqual(slugify("?!"), "")


if __name__ == "__main__":
    unittest.main()
