"""Customers and the plan each one is on.

A customer's "plans" lists every plan they have had, oldest first, each with the day it
started. Deleting a customer only marks them, so that old invoices still have a name.
"""
from datetime import date

from billing import plans
from billing.errors import BillingError


def add(store, name, email, country, plan, phone=""):
    plans.find(store, plan)
    customer = {
        "id": len(store.customers) + 1,
        "name": name,
        "email": email,
        "phone": phone,
        "country": country,
        "plans": [{"plan": plan, "from": date.today().isoformat()}],
        "deleted": False,
    }
    store.customers.append(customer)
    return customer


def find(store, customer_id):
    for customer in store.customers:
        if customer["id"] == customer_id and not customer["deleted"]:
            return customer
    raise BillingError(f"no customer {customer_id}")


def change_plan(store, customer_id, plan):
    plans.find(store, plan)
    customer = find(store, customer_id)
    today = date.today().isoformat()
    if customer["plans"][-1]["from"] == today:
        customer["plans"].pop()
    customer["plans"].append({"plan": plan, "from": today})


def delete(store, customer_id):
    find(store, customer_id)["deleted"] = True


def active(store):
    return [customer for customer in store.customers if not customer["deleted"]]


def plan_on(customer, day):
    """The name of the plan the customer was on that day, or None before their first."""
    current = None
    for entry in customer["plans"]:
        if date.fromisoformat(entry["from"]) <= day:
            current = entry["plan"]
    return current
