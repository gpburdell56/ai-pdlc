"""print what was invoiced and is still owed, by month"""
from billing import money, revenue


def arguments(parser):
    pass


def run(store, args):
    for month, invoiced, owed in revenue.by_month(store):
        print(f"{month}  {money.show(invoiced):>12}  {money.show(owed):>12} owed")
