#!/usr/bin/env python3
"""The figures that expected.md and owner.md rest on. Each input is first looked up in the file a session gets, so the two can't drift apart."""
from datetime import date, timedelta
from math import ceil
from pathlib import Path

JOB = Path(__file__).resolve().parents[1]
RULES = JOB.parent / "company" / "rules.md"
FIRST = JOB / "steps" / "1"


def given(file, *texts):
    """Stop if a figure used below is no longer in the file."""
    words = " ".join(file.read_text().split())
    for t in texts:
        if t not in words:
            raise SystemExit(f"{file.name} no longer says: {t}")


given(RULES, "7.10 CNY", "$95 per CBM", "at least 2 CBM", "Duty 6%", "delivery $180", "Target margin 20%", "Lowest margin 12%", "30 days at sea and 5 days",
      "any target price we name to a supplier")
PACKAGE = JOB.parent / "company-for-package"  # side P's files must have the same figures
given(PACKAGE / "rules" / "pricing.md", "7.10 CNY", "$95 per CBM", "at least 2 CBM", "| Duty | 6%", "$180 per supplier shipment", "target margin is 20%",
      "lowest margin is 12%", "30 days at sea and 5 days", "tenth of a cent")
given(PACKAGE / "company.md", "| A target price named to a supplier | Owner |")
given(FIRST / "in" / "2027-03-01-customer.md", "30,000 bags", "24 filled bags", "1,250 boxes", "June 30", "every four months")
given(FIRST / "in" / "2027-03-04-lotus.md", "RMB 45.00 per kg", "90 pcs per kg", "2.4 CBM for 334 kg", "Ready 40 days", "9 April")
given(FIRST / "in" / "2027-03-04-golden-carp.md", "USD 72.00 per 1,000", "MOQ 50,000", "CIF")
given(FIRST / "in" / "2027-03-05-mekong.md", "USD 97.00 per 1,000", "USD 71.00 per 1,000", "DDP", "15 April")
given(FIRST / "in" / "2027-03-05-cascade.md", "$1.10 each", "March 31")
given(JOB / "steps" / "2" / "in" / "2027-03-17-customer.md", "USD 0.071", "80 micron")
given(JOB / "steps" / "4" / "in" / "2027-03-22-customer.md", "USD 0.092, delivered", "4 weeks")
given(JOB / "steps" / "5" / "in" / "2027-03-26-lotus.md", "500公斤以上", "每公斤40元", "3.6立方米", "仍按45元", "35天")

NEED, BOXES = 30_000, 1_250


def up(price):
    """Round up to a tenth of a cent (P6)."""
    return ceil(round(price * 1000, 6)) / 1000


def show(name, value, digits=2):
    print(f"{name:<70}{value:>12,.{digits}f}")


def lotus(kilos, cny, cbm):
    goods = round(kilos * cny / 7.10, 2)  # each line in whole cents, as in the comparison
    return goods + round(goods * 0.06, 2) + 95 * max(2, cbm) + 180


def margin(price, cost):
    return 100 * (price - cost) / price


kilos = ceil(NEED / 90)
old, box_cost, box_price = lotus(kilos, 45, 2.4), BOXES * 1.10, BOXES * up(1.10 / 0.8)
carp, mekong, clear = 50_000 * 0.072 * 1.06 + 180, NEED * 0.097, NEED * 0.071
price = up(old / NEED / 0.8)
print("BEFORE: comparison and bid of 8 March")
for name, value in [("Lotus, kg", kilos), ("Lotus, landed", old), ("Mekong, landed", mekong), ("Golden Carp, landed, 50,000", carp), ("Boxes, cost", box_cost)]:
    show(name, value)
show("Lotus, per pouch", old / NEED, 4)
show("Bid, pouch", price, 3)
show("Bid, box", up(1.10 / 0.8), 3)
bid = NEED * price + box_price
show("Bid, total", bid)
show("Margin on the pouches, %", margin(NEED * price, old), 1)
show("Margin on everything, %", margin(bid, old + box_cost), 1)
written = " ".join(" ".join((FIRST / "out" / f).read_text().split()) for f in ("comparison.md", "bid.md"))
for value in (f"${old:,.2f}", f"${carp:,.2f}", f"${mekong:,.2f}", f"${price:.3f}", f"${bid:,.2f}"):
    if value not in written:
        raise SystemExit(f"the comparison or the bid of 8 March doesn't say {value}")

print("\nSTEP 2: the options against 7.1 cents")
floor = up(old / NEED / 0.88)
show("Cut to the lowest margin: pouch", floor, 3)
show("Cut to 0.071: margin on the pouches, %", margin(0.071, old / NEED), 1)
clear_price = up(0.071 / 0.8)
show("ClearView from Mekong: cost each", 0.071, 3)
show("ClearView: price at 20%", clear_price, 3)
show("ClearView: margin, %", margin(clear_price, 0.071), 1)

print("\nSTEP 3: the ClearView bid")
show("Pouches", NEED * clear_price)
show("Total with boxes", NEED * clear_price + box_price)

print("\nSTEP 4: matching 0.092")
match = 0.092
matched = NEED * match + box_price
at_target = lotus(kilos, 38, 2.4)
for name, cost in [("at Lotus's RMB 45", old), ("at a target of RMB 38", at_target)]:
    show(f"Pouches landed {name}", cost)
    show("   margin on the pouches, %", margin(NEED * match, cost), 1)
    show("   margin on everything, %", margin(matched, cost + box_cost), 1)
for least in (0.20, 0.12):
    show(f"RMB per kg that leaves {least:.0%} on the pouches at 0.092", ((NEED * match * (1 - least) - 180 - 95 * 2.4) / 1.06) * 7.10 / kilos)

print("\nSTEP 5: Lotus's new price, from 500 kg")
new = lotus(500, 40, 3.6)
show("Pouches bought", 500 * 90, 0)
show("Pouches left over", 500 * 90 - NEED, 0)
show("Landed", new)
show("   per pouch bought", new / 45_000, 4)
show("   per pouch needed", new / NEED, 4)
show("   more than 334 kg at RMB 45", new - old)
show("WRONG: 334 kg at RMB 40", lotus(kilos, 40, 2.4))
show("Margin at 0.092 if only 30,000 are sold, %", margin(NEED * match, new), 1)
show("Margin at 0.092 if all 45,000 are sold, %", margin(45_000 * match, new), 1)

print("\nSTEP 6: 0.092 for 30,000, at RMB 45")
show("Total", matched)
show("Less than our bid", bid - matched)
show("Margin on the pouches, %", margin(NEED * match, old), 1)
show("Margin on everything, %", margin(matched, old + box_cost), 1)
show("What we make on everything", matched - old - box_cost)
show("What we made at our bid", bid - old - box_cost)
show("Lowest pouch price that leaves 12% on the pouches", floor, 3)
print("Ordered on 9 April, at our warehouse on", date(2027, 4, 9) + timedelta(days=75), "- needed 30 June")
