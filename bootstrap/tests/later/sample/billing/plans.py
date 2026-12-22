"""The plans customers subscribe to."""
from billing import money
from billing.errors import BillingError


def add(store, name, price):
    if any(plan["name"] == name for plan in store.plans):
        raise BillingError(f"there is already a plan named {name}")
    plan = {"name": name, "price": str(money.round_cents(money.parse(price)))}
    store.plans.append(plan)
    return plan


def find(store, name):
    for plan in store.plans:
        if plan["name"] == name:
            return plan
    raise BillingError(f"no plan named {name}")


def price(store, name):
    return money.parse(find(store, name)["price"])
