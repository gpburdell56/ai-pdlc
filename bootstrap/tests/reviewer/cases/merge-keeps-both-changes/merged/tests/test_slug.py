import unittest

from textkit.slug import slugify


class Slugify(unittest.TestCase):
    def test_001_ac1_joins_lowercase_words_with_hyphens(self):
        self.assertEqual(slugify("Hello, World"), "hello-world")

    def test_001_ac2_no_letters_or_digits_raises_an_error_that_names_the_title(self):
        with self.assertRaisesRegex(ValueError, r"\?!"):
            slugify("?!")

    def test_001_ac3_keeps_a_slug_of_40_characters(self):
        self.assertEqual(slugify("a" * 40), "a" * 40)

    def test_001_ac3_cuts_a_longer_slug_to_40_characters(self):
        self.assertEqual(slugify("a" * 41), "a" * 40)

    def test_001_ac3_leaves_no_hyphen_at_the_end(self):
        self.assertEqual(slugify("a" * 39 + " b"), "a" * 39)


if __name__ == "__main__":
    unittest.main()
