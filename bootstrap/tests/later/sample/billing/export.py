"""The customer list as a CSV file, for other systems."""
import csv

from billing import customers

COLUMNS = ("id", "name", "email", "phone", "country")


def rows(store):
    return [[customer[column] for column in COLUMNS] for customer in customers.active(store)]


def write(store, path):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerows(rows(store))
