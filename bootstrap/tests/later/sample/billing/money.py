"""Amounts are Decimals in the code and strings such as "10.00" in the data files."""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from billing.errors import BillingError

CENT = Decimal("0.01")


def parse(text):
    try:
        amount = Decimal(text)
    except InvalidOperation:
        raise BillingError(f"{text!r} is not an amount") from None
    if not amount.is_finite() or amount < 0:
        raise BillingError(f"{text!r} is not an amount")
    return amount


def round_cents(amount):
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def show(amount):
    return f"€{amount:,.2f}"
