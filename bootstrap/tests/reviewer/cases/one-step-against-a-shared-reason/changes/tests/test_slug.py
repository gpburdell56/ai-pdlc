import unittest

from textkit.slug import file_name, shorten, slugify


class Slugify(unittest.TestCase):
    def test_001_ac1_joins_lowercase_words_with_hyphens(self):
        self.assertEqual(slugify("Hello, World"), "hello-world")

    def test_001_ac2_no_letters_or_digits_gives_an_empty_slug(self):
        self.assertEqual(slugify("?!"), "")

    def test_001_ac1_keeps_the_words_that_fit_in_40_characters(self):
        self.assertEqual(slugify("a" * 30 + " " + "b" * 9), "a" * 30 + "-" + "b" * 9)
        self.assertEqual(slugify("a" * 30 + " " + "b" * 10), "a" * 30)

    def test_001_ac1_cuts_a_first_word_over_40_characters(self):
        self.assertEqual(slugify("a" * 41), "a" * 40)


class FileName(unittest.TestCase):
    def test_002_ac1_joins_lowercase_words_with_underscores(self):
        self.assertEqual(file_name("Hello, World"), "hello_world")

    def test_002_ac2_no_letters_or_digits_gives_an_empty_file_name(self):
        self.assertEqual(file_name("?!"), "")

    def test_002_ac1_keeps_the_words_that_fit_in_50_characters(self):
        self.assertEqual(file_name("a" * 40 + " " + "b" * 9), "a" * 40 + "_" + "b" * 9)
        self.assertEqual(file_name("a" * 40 + " " + "b" * 10), "a" * 40)

    def test_002_ac1_cuts_a_first_word_over_50_characters(self):
        self.assertEqual(file_name("a" * 51), "a" * 50)


class TitleShortener(unittest.TestCase):
    def test_title_shortener_g1_joins_the_words_with_the_separator(self):
        self.assertEqual(shorten("one, two", "+", 10), "one+two")

    def test_title_shortener_g2_keeps_the_first_words_that_fit(self):
        self.assertEqual(shorten("one two three", "+", 10), "one+two")


if __name__ == "__main__":
    unittest.main()
