"""Months written as YYYY-MM."""
import calendar
from datetime import date

from billing.errors import BillingError


def first_and_last(month):
    try:
        year, number = (int(part) for part in month.split("-"))
        return date(year, number, 1), date(year, number, calendar.monthrange(year, number)[1])
    except (ValueError, calendar.IllegalMonthError):
        raise BillingError(f"{month!r} is not a month such as 2026-06") from None
