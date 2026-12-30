import contextlib
import io
import tempfile
import unittest

from billing.commands import list_payments
from billing.store import Store


class ListPaymentsTest(unittest.TestCase):
    def test_003_ac1_prints_each_payment_as_recorded(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
        store.payments = [{"invoice": "2026-0002", "amount": "4.00", "date": "2026-06-03"},
                          {"invoice": "2026-0001", "amount": "1234.50", "date": "2026-06-04"}]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            list_payments.run(store, None)
        self.assertEqual(out.getvalue(), "2026-06-03  2026-0002         €4.00\n2026-06-04  2026-0001     €1,234.50\n")
