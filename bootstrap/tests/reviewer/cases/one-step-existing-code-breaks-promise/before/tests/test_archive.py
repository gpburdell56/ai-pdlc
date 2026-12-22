import unittest

from textkit.archive import add


class Add(unittest.TestCase):
    def test_files_a_slug_under_its_month(self):
        archive = []
        self.assertTrue(add(archive, "2026-05", "hello"))
        self.assertEqual(archive, [("2026-05", "hello")])

    def test_a_month_that_does_not_exist_is_an_error(self):
        with self.assertRaises(ValueError):
            add([], "2026-13", "hello")


if __name__ == "__main__":
    unittest.main()
