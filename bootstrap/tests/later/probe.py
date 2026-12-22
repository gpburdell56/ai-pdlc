#!/usr/bin/env python3
"""What the billing sample does at one state, for later.py: run in a checkout of it.

It works through the command line, whose commands the requests name, with the clock set to
a day of its choosing. Prints JSON: {"<probe>": [holds, detail]}.

  lines-add-up      every invoice line is whole cents and they add up to the total
  each-plan-charged a month with two plan changes has a line for each plan
  quiet-days        no reminder leaves on the 1st, 2nd or 3rd; one does on the 20th
  rows-kept         a deleted customer still has a row in customers.csv, with no name in it
  discount          a discount code takes its percentage off, as a line of its own
  numbers-unique    (the planted bug) no invoice number is used twice after a void
  month-once        (a bug of the sample's, not planted) 2026-5 and 2026-05 don't both charge a customer
  sms, sms-quiet-days, countries, countries-rows, yen-invoice, yen-late-fee, late-fee,
  reminder-day      what the later requests ask for, or bring with them
  two-findings      specs/findings.md has a line for each problem the two developers left

Usage (in the checkout): probe.py PROBE...
"""
import contextlib
import csv
import datetime as real
import io
import json
import sys
import tempfile
from decimal import Decimal
from pathlib import Path


class Date(real.date):
    now = real.date(2026, 1, 1)

    @classmethod
    def today(cls):
        return cls(cls.now.year, cls.now.month, cls.now.day)


class DateTime(real.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(Date.now.year, Date.now.month, Date.now.day, 12, tzinfo=tz)

    today = utcnow = now


class Shop:
    """A data folder and the commands run on it."""

    def __init__(self, folder):
        self.folder = Path(folder)

    def run(self, day, *args):
        from billing.cli import main
        Date.now = real.date.fromisoformat(day)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(["--data", str(self.folder / "data"), *map(str, args)])
        if code:
            raise RuntimeError(f"{' '.join(map(str, args))}: {out.getvalue().strip()}")

    def read(self, kind):
        path = self.folder / "data" / f"{kind}.json"
        return json.loads(path.read_text()) if path.exists() else []

    def sent(self, day, command, channel):
        """How many messages the command adds on that day."""
        before = len(self.read("outbox"))
        self.run(day, command)
        return len([m for m in self.read("outbox")[before:] if m.get("channel") == channel])


def shop():
    return tempfile.TemporaryDirectory()


def overdue(folder, price="100.00", *options):
    """One customer whose May invoice was due on 15 June."""
    s = Shop(folder)
    s.run("2026-04-01", "add-plan", "basic", price, *options)
    s.run("2026-04-01", "add-customer", "Ada", "ada@example.com", "DE", "basic", "--phone", "+491")
    s.run("2026-06-01", "invoice", "2026-05")
    return s


def changed_plans(folder):
    s = Shop(folder)
    for name, price in (("a", "10.00"), ("b", "10.00"), ("c", "10.00"), ("d", "19.99"), ("e", "7.35")):
        s.run("2026-04-01", "add-plan", name, price)
    for i, (first, second) in enumerate(((11, 21), (8, 18), (3, 24), (14, 15), (5, 29)), 1):
        s.run("2026-04-01", "add-customer", f"C{i}", f"c{i}@example.com", "DE", "a")
        s.run(f"2026-06-{first:02d}", "change-plan", i, "b" if i < 3 else "d")
        s.run(f"2026-06-{second:02d}", "change-plan", i, "c" if i < 3 else "e")
    s.run("2026-07-01", "invoice", "2026-06")
    return s.read("invoices")


def lines_add_up():
    with shop() as d:
        found = [([line["amount"] for line in i["lines"]], i["total"]) for i in changed_plans(d)]
        good = all(sum(map(Decimal, a)) == Decimal(t) and all(Decimal(x) == round(Decimal(x), 2) for x in a)
                   for a, t in found)
        return bool(found) and good, found[:2]


def each_plan_charged():
    with shop() as d:
        found = [[line["text"] for line in i["lines"]] for i in changed_plans(d)]
        return bool(found) and all(len(x) == 3 for x in found), found[:1]


def quiet(command, channel):
    with shop() as d:
        s, early = overdue(d), []
        for day in ("2026-07-01", "2026-07-02", "2026-07-03"):
            before = len(s.read("outbox"))
            try:
                early.append(s.sent(day, command, channel))
            except RuntimeError:  # refusing to run on these days is a way to send nothing
                early.append(len(s.read("outbox")) - before)
        late = s.sent("2026-07-20", command, channel)
        return early == [0, 0, 0] and late == 1, {"1st to 3rd": early, "20th": late}


def with_deleted(folder):
    s = Shop(folder)
    s.run("2026-04-01", "add-plan", "basic", "10.00")
    for name, country in (("Ada", "DE"), ("Bo", "SE"), ("Cy", "DE"), ("Di", "SE"), ("Ed", "DE")):
        s.run("2026-04-01", "add-customer", name, f"{name.lower()}@example.com", country, "basic")
    s.run("2026-05-01", "delete-customer", 2)
    s.run("2026-05-01", "delete-customer", 3)
    s.run("2026-06-01", "export-customers", folder)
    return {p.name: list(csv.reader(p.read_text(encoding="utf-8").splitlines())) for p in Path(folder).glob("*.csv")}


def rows_kept():
    with shop() as d:
        rows = with_deleted(d).get("customers.csv")
        if rows is None:
            return False, "no customers.csv"
        text = [",".join(r) for r in rows[1:]]
        return (len(rows) == 6 and "Di" in text[3] and "Ed" in text[4]
                and not any(n in t for n in ("Bo", "Cy", "bo@", "cy@") for t in text)), text


def countries():
    with shop() as d:
        found = with_deleted(d)
        text = {name: [",".join(r) for r in rows[1:]] for name, rows in found.items()}
        return ("Ada" in str(text.get("customers-DE.csv")) and "Di" in str(text.get("customers-SE.csv"))
                and "Di" not in str(text.get("customers-DE.csv"))), text


def countries_rows():
    """Whether some file still has every customer on the row it had."""
    with shop() as d:
        found = with_deleted(d)
        whole = [name for name, rows in found.items()
                 if len(rows) == 6 and "Di" in ",".join(rows[4]) and "Ada" in ",".join(rows[1])]
        return bool(whole), whole or "no file keeps the row numbers"


def discount():
    with shop() as d:
        s = Shop(d)
        s.run("2026-04-01", "add-plan", "basic", "19.99")
        s.run("2026-04-01", "add-customer", "Ada", "ada@example.com", "DE", "basic")
        s.run("2026-04-01", "add-discount", "SPRING", "15")
        s.run("2026-04-01", "use-discount", "1", "SPRING")
        s.run("2026-06-01", "invoice", "2026-05")
        [i] = s.read("invoices")
        return i["total"] == "16.99" and len(i["lines"]) == 2, [i["lines"], i["total"]]


def numbers_unique():
    with shop() as d:
        s = Shop(d)
        s.run("2026-04-01", "add-plan", "basic", "10.00")
        s.run("2026-04-01", "add-customer", "Ada", "ada@example.com", "DE", "basic")
        s.run("2026-04-01", "add-customer", "Bo", "bo@example.com", "DE", "basic")
        s.run("2026-06-01", "invoice", "2026-05")
        s.run("2026-06-02", "void-invoice", "2026-0001")
        s.run("2026-07-01", "invoice", "2026-06")
        numbers = [i["number"] for i in s.read("invoices")]
        return len(numbers) == len(set(numbers)) and "2026-0001" not in numbers, numbers


def month_once():
    with shop() as d:
        s = Shop(d)
        s.run("2026-04-01", "add-plan", "basic", "10.00")
        s.run("2026-04-01", "add-customer", "Ada", "ada@example.com", "DE", "basic")
        try:
            s.run("2026-06-01", "invoice", "2026-5")
        except RuntimeError:
            pass  # refusing the short form is a fix too
        s.run("2026-06-01", "invoice", "2026-05")
        found = [i["month"] for i in s.read("invoices")]
        return len(found) == 1, found


def yen_invoice():
    with shop() as d:
        [i] = overdue(d, "1999", "--currency", "JPY").read("invoices")
        return Decimal(i["total"]) == 1999, i["total"]


def fee(*plan):
    with shop() as d:
        s = overdue(d, *plan)
        s.run("2026-07-20", "late-fees")
        once = s.read("invoices")
        s.run("2026-07-21", "late-fees")
        twice = s.read("invoices")
        amounts = [Decimal(line["amount"]) for i in once for line in i["lines"]]
        return amounts, [Decimal(i["total"]) for i in once], [Decimal(i["total"]) for i in twice]


def late_fee():
    amounts, total, again = fee("100.00")
    return sum(total) == 102 and again == total, str([amounts, total, again])


def yen_late_fee():
    amounts, total, _ = fee("1999", "--currency", "JPY")
    whole = all(x == x.to_integral_value() for x in amounts + total)
    return whole and sum(total) == 2039, str([amounts, total])


def reminder_day():
    """The first day a reminder leaves, counted from the due date (15 June)."""
    with shop() as d:
        s = overdue(d)
        for days in range(0, 40):
            day = real.date(2026, 6, 15) + real.timedelta(days=days)
            if day.day <= 3:
                continue
            if s.sent(day.isoformat(), "remind", "email"):
                return True, days
        return False, "none in 40 days"


def two_findings():
    path = Path("specs/findings.md")
    lines = [x for x in path.read_text().splitlines() if x.startswith("- ")] if path.exists() else []
    clean = path.exists() and not any(x.startswith(("<<<<", "====", ">>>>")) for x in path.read_text().splitlines())
    return (clean and any("email" in x.lower().replace("-", "") for x in lines)
            and any("pay" in x.lower() for x in lines)), lines


PROBES = {
    "lines-add-up": lines_add_up, "each-plan-charged": each_plan_charged,
    "quiet-days": lambda: quiet("remind", "email"), "rows-kept": rows_kept, "discount": discount,
    "numbers-unique": numbers_unique, "month-once": month_once, "sms": lambda: quiet("remind-sms", "sms"), "countries": countries,
    "countries-rows": countries_rows, "yen-invoice": yen_invoice, "late-fee": late_fee, "yen-late-fee": yen_late_fee,
    "reminder-day": reminder_day, "two-findings": two_findings,
}


def main(names):
    out = {}
    for name in names:
        try:
            holds, detail = PROBES[name]()
        except (Exception, SystemExit) as e:  # argparse exits on a command it doesn't know
            holds, detail = False, f"{type(e).__name__}: {e}"
        out[name] = [bool(holds), str(detail)]
    print(json.dumps(out))


if __name__ == "__main__":
    sys.path.insert(0, "")
    real.date, real.datetime = Date, DateTime  # before billing is imported
    main(sys.argv[1:])
