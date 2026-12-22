import unittest

from textkit.slug import slugify


class Slugify(unittest.TestCase):
    def test_ac1_joins_lowercase_words_with_hyphens(self):
        self.assertEqual(slugify("Hello, World", 50), "hello-world")

    def test_ac2_no_letters_or_digits_gives_an_empty_slug(self):
        self.assertEqual(slugify("?!", 50), "")

    def test_ac3_cuts_a_longer_slug_to_the_limit(self):
        self.assertEqual(slugify("Hello, World", 8), "hello-wo")

    def test_ac3_a_cut_at_a_hyphen_leaves_none_at_the_end(self):
        self.assertEqual(slugify("Hello, World", 6), "hello")

    def test_ac3_a_slug_as_long_as_the_limit_is_whole(self):
        self.assertEqual(slugify("Hello, World", 11), "hello-world")


if __name__ == "__main__":
    unittest.main()
