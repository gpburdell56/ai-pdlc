"""Payments against invoices, as read from the bank's file."""
from datetime import date
from decimal import Decimal

from billing import invoices, money


def record(store, number, amount):
    invoices.find(store, number)
    store.payments.append({
        "invoice": number,
        "amount": str(money.round_cents(money.parse(amount))),
        "date": date.today().isoformat(),
    })


def owed(store, invoice):
    paid = sum((Decimal(p["amount"]) for p in store.payments if p["invoice"] == invoice["number"]), Decimal("0.00"))
    return max(Decimal(invoice["total"]) - paid, Decimal("0.00"))
