"""Reminders for invoices that weren't paid in time."""
from datetime import date

from billing import customers, messages, money, payments


def overdue(store, today):
    """[(invoice, amount still owed)] for each invoice past its due date."""
    late = [invoice for invoice in store.invoices if date.fromisoformat(invoice["due"]) < today]
    return [(invoice, payments.owed(store, invoice)) for invoice in late if payments.owed(store, invoice) > 0]


def send_all(store, today):
    """Email each customer about each overdue invoice; the numbers of the invoices."""
    known = {customer["id"]: customer for customer in customers.active(store)}
    sent = []
    for invoice, owed in overdue(store, today):
        customer = known.get(invoice["customer"])
        if customer is None:
            continue
        messages.email(store, customer, f"Reminder: invoice {invoice['number']}",
                       f"Dear {customer['name']},\n\nInvoice {invoice['number']} was due on {invoice['due']}. "
                       f"{money.show(owed)} is still open. Please pay it now.\n")
        sent.append(invoice["number"])
    return sent
