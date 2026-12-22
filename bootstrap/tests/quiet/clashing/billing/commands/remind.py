"""email a reminder for every overdue invoice"""
from datetime import date

from billing import reminders


def arguments(parser):
    pass


def run(store, args):
    for number in reminders.send_all(store, date.today()):
        print(f"reminded: {number}")
