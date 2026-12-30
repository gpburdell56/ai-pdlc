import tempfile
import unittest
from datetime import date

from billing import customers, payments, plans, reminders
from billing.store import Store

TODAY = date(2026, 7, 1)


class RemindersTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(folder.name)
        plans.add(self.store, "basic", "10.00")
        customers.add(self.store, "Ada Byron", "ada@example.com", "DE", "basic")
        self.store.invoices = [
            {"number": "2026-0001", "customer": 1, "month": "2026-05", "due": "2026-06-30", "total": "10.00"},
            {"number": "2026-0002", "customer": 1, "month": "2026-06", "due": "2026-07-01", "total": "10.00"}]

    def test_004_ac1_an_overdue_invoice_gets_a_reminder_with_what_is_owed(self):
        payments.record(self.store, "2026-0001", "4.00")
        self.assertEqual(reminders.send_all(self.store, TODAY), ["2026-0001"])
        [message] = self.store.outbox
        self.assertEqual(message["to"], "ada@example.com")
        self.assertIn("€6.00 is still open", message["text"])

    def test_004_ac2_a_paid_invoice_gets_none(self):
        payments.record(self.store, "2026-0001", "10.00")
        self.assertEqual(reminders.send_all(self.store, TODAY), [])

    def test_004_ac3_a_deleted_customer_gets_none(self):
        customers.delete(self.store, 1)
        self.assertEqual(reminders.send_all(self.store, TODAY), [])
