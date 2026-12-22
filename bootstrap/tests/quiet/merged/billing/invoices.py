"""Monthly invoices."""
from datetime import date, timedelta
from decimal import Decimal

from billing import customers, messages, money, months, plans
from billing.errors import BillingError

DAYS_TO_PAY = 14


def next_number(store, year):
    """Invoice numbers run 2026-0001, 2026-0002 and so on, and are never used twice."""
    issued = [invoice for invoice in store.invoices if invoice["number"].startswith(f"{year}-")]
    return f"{year}-{len(issued) + 1:04d}"


def lines_for(store, customer, month):
    """The lines of the customer's invoice: the plan they are on at the end of the month."""
    _, last = months.first_and_last(month)
    plan = customers.plan_on(customer, last)
    if plan is None:
        return []
    return [{"text": f"Plan {plan}, {month}", "amount": str(plans.price(store, plan))}]


def total_of(lines):
    return sum((Decimal(line["amount"]) for line in lines), Decimal("0.00"))


def create(store, customer, month):
    """Add the customer's invoice for the month and email it; None if there is nothing to charge."""
    if any(i["customer"] == customer["id"] and i["month"] == month and not i.get("void") for i in store.invoices):
        return None
    lines = lines_for(store, customer, month)
    if not lines:
        return None
    today = date.today()
    invoice = {
        "number": next_number(store, today.year),
        "customer": customer["id"],
        "month": month,
        "issued": today.isoformat(),
        "due": (today + timedelta(days=DAYS_TO_PAY)).isoformat(),
        "lines": lines,
        "total": str(money.round_cents(total_of(lines))),
    }
    store.invoices.append(invoice)
    messages.send_invoice(store, customer, invoice)
    return invoice


def create_all(store, month):
    made = [create(store, customer, month) for customer in customers.active(store)]
    return [invoice for invoice in made if invoice]


def find(store, number):
    for invoice in store.invoices:
        if invoice["number"] == number and not invoice.get("void"):
            return invoice
    raise BillingError(f"no invoice {number}")


def void(store, number):
    """Take back an invoice that should not have been sent. It is kept, marked void: every number stays accounted for."""
    invoice = find(store, number)
    if any(payment["invoice"] == number for payment in store.payments):
        raise BillingError(f"invoice {number} has a payment")
    invoice["void"] = True
