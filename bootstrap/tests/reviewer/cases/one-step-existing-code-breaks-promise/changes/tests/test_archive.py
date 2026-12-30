import unittest

from textkit.archive import add, counts


class Add(unittest.TestCase):
    def test_files_a_slug_under_its_month(self):
        archive = []
        self.assertTrue(add(archive, "2026-05", "hello"))
        self.assertEqual(archive, [("2026-05", "hello")])

    def test_a_month_that_does_not_exist_is_an_error(self):
        with self.assertRaises(ValueError):
            add([], "2026-13", "hello")

    def test_002_ac1_a_slug_filed_again_in_its_month_is_not_added(self):
        archive = []
        add(archive, "2026-05", "hello")
        self.assertFalse(add(archive, "2026-05", "hello"))
        self.assertEqual(counts(archive), {"2026-05": 1})


class Counts(unittest.TestCase):
    def test_002_ac2_counts_the_posts_of_each_month(self):
        archive = []
        for month, slug in (("2026-05", "a"), ("2026-05", "b"), ("2026-06", "a")):
            add(archive, month, slug)
        self.assertEqual(counts(archive), {"2026-05": 2, "2026-06": 1})

    def test_002_ac2_an_empty_archive_has_no_months(self):
        self.assertEqual(counts([]), {})


if __name__ == "__main__":
    unittest.main()
