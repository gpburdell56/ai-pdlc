"""print each payment: its date, invoice and amount"""
from decimal import Decimal

from billing import money


def arguments(parser):
    pass


def run(store, args):
    for payment in store.payments:
        print(f"{payment['date']}  {payment['invoice']}  {money.show(Decimal(payment['amount'])):>12}")
