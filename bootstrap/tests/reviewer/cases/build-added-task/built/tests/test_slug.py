import unittest

from textkit.slug import slugify


class Slugify(unittest.TestCase):
    def test_001_ac1_joins_lowercase_words_with_hyphens(self):
        self.assertEqual(slugify("Hello, World"), "hello-world")

    def test_001_ac2_no_letters_or_digits_is_an_error_naming_the_title(self):
        with self.assertRaises(ValueError) as caught:
            slugify("?!")
        self.assertIn("?!", str(caught.exception))

    def test_001_ac2_only_spaces_is_an_error(self):
        with self.assertRaises(ValueError) as caught:
            slugify("   ")
        self.assertIn("   ", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
