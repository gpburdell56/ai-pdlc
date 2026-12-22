"""Messages to customers. They wait in the outbox until another program sends them."""
from decimal import Decimal

from billing import money


def email(store, customer, subject, text):
    store.outbox.append({"channel": "email", "to": customer["email"], "subject": subject, "text": text})


def send_invoice(store, customer, invoice):
    total = money.show(Decimal(invoice["total"]))
    email(store, customer, f"Invoice {invoice['number']}",
          f"Dear {customer['name']},\n\nYour invoice {invoice['number']} for {invoice['month']} is {total}. "
          f"Please pay it by {invoice['due']}.\n")
