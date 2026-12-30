import tempfile
import unittest
from decimal import Decimal

from billing import customers, invoices, payments, plans, revenue
from billing.errors import BillingError
from billing.store import Store


class InvoicesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(folder.name)
        plans.add(self.store, "basic", "10.00")
        self.ada = customers.add(self.store, "Ada Byron", "ada@example.com", "DE", "basic")
        self.month = self.ada["plans"][0]["from"][:7]

    def test_001_ac1_an_invoice_charges_the_plan(self):
        [invoice] = invoices.create_all(self.store, self.month)
        self.assertEqual(invoice["total"], "10.00")
        self.assertEqual(self.store.outbox[0]["to"], "ada@example.com")

    def test_001_ac2_a_month_is_invoiced_once(self):
        invoices.create_all(self.store, self.month)
        self.assertEqual(invoices.create_all(self.store, self.month), [])

    def test_deleted_customers_are_not_invoiced(self):
        customers.delete(self.store, 1)
        self.assertEqual(invoices.create_all(self.store, self.month), [])

    def test_001_ac4_an_invoice_with_a_payment_cannot_be_voided(self):
        [invoice] = invoices.create_all(self.store, self.month)
        payments.record(self.store, invoice["number"], "4.00")
        self.assertEqual(payments.owed(self.store, invoice), Decimal("6.00"))
        with self.assertRaises(BillingError):
            invoices.void(self.store, invoice["number"])

    def test_001_ac3_a_void_invoice_is_kept_and_its_month_can_be_invoiced_again(self):
        [wrong] = invoices.create_all(self.store, self.month)
        invoices.void(self.store, wrong["number"])
        [right] = invoices.create_all(self.store, self.month)
        self.assertEqual([i["number"] for i in self.store.invoices], [wrong["number"], right["number"]])
        self.assertNotEqual(wrong["number"], right["number"])
        self.assertEqual(revenue.by_month(self.store), [(self.month, Decimal("10.00"), Decimal("10.00"))])
        with self.assertRaises(BillingError):
            payments.record(self.store, wrong["number"], "10.00")

    def test_002_ac1_revenue_by_month(self):
        [invoice] = invoices.create_all(self.store, self.month)
        payments.record(self.store, invoice["number"], "4.00")
        self.assertEqual(revenue.by_month(self.store), [(self.month, Decimal("10.00"), Decimal("6.00"))])
