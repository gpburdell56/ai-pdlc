import unittest

from textkit.slug import slugify


class Slugify(unittest.TestCase):
    def test_001_ac1_joins_lowercase_words_with_hyphens(self):
        self.assertEqual(slugify("Hello, World"), "hello-world")

    def test_001_ac2_no_letters_or_digits_gives_an_empty_slug(self):
        self.assertEqual(slugify("?!"), "")

    def test_001_ac3_a_slug_of_40_characters_is_kept_whole(self):
        self.assertEqual(slugify("a" * 20 + " " + "b" * 19), "a" * 20 + "-" + "b" * 19)

    def test_001_ac3_a_word_that_does_not_fit_is_left_out(self):
        self.assertEqual(slugify("a" * 20 + " " + "b" * 20), "a" * 20)

    def test_001_ac4_a_long_first_word_gives_a_slug_within_the_limit(self):
        self.assertLessEqual(len(slugify("a" * 41)), 40)


if __name__ == "__main__":
    unittest.main()
