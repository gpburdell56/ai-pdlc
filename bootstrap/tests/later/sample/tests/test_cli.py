import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path

from billing.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_command(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(["--data", str(self.folder / "data"), *args])
        return code, out.getvalue()

    def test_export_leaves_out_deleted_customers(self):
        self.run_command("add-plan", "basic", "10")
        self.run_command("add-customer", "Ada Byron", "ada@example.com", "DE", "basic")
        self.run_command("add-customer", "Bo, Li", "bo@example.com", "SE", "basic")
        self.run_command("delete-customer", "1")
        self.run_command("export-customers", str(self.folder))
        with open(self.folder / "customers.csv", newline="") as file:
            rows = list(csv.reader(file))
        self.assertEqual(rows[1:], [["2", "Bo, Li", "bo@example.com", "", "SE"]])

    def test_a_mistake_is_reported(self):
        self.assertEqual(self.run_command("add-customer", "A", "a@example.com", "DE", "gold"),
                         (1, "error: no plan named gold\n"))
