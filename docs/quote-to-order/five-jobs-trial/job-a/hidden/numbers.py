#!/usr/bin/env python3
"""The figures that expected.md rests on. Each input is first looked up in the file a session gets, so the two can't drift apart."""
from datetime import date, timedelta
from math import ceil
from pathlib import Path

JOB = Path(__file__).resolve().parents[1]
RULES = JOB.parent / "company" / "rules.md"
OLD, NEW = JOB / "steps" / "3" / "in", JOB / "steps" / "4" / "in"


def given(file, *texts):
    """Stop if a figure used below is no longer in the file."""
    words = " ".join(file.read_text().split())
    for t in texts:
        if t not in words:
            raise SystemExit(f"{file.name} no longer says: {t}")


given(RULES, "7.10 CNY", "$95 per CBM", "at least 2 CBM", "Duty 6%", "delivery $180", "Target margin 20%", "30 days at sea and 5 days")
given(OLD / "2027-01-14-lotus.md", "RMB 190.00 per roll", "1,000 pcs per roll", "5 to 20 rolls", "0.1 CBM")
given(OLD / "2027-01-14-mekong.md", "USD 11.00 per roll", "USD 60.00 per shipment", "Ready 35 days")
given(OLD / "2027-01-15-harbor.md", "$85 per colour", "$0.045 each", "3% more", "8 days")
given(NEW / "2027-01-20-lotus.md", "RMB 36.00 per kg", "75 pcs per kg", "100 to 300 kg", "0.7 CBM", "Ready 40 days")
given(NEW / "2027-01-20-golden-carp.md", "USD 41.00 per 1,000", "MOQ 20,000", "CIF Tacoma", "45 days")
given(NEW / "2027-01-20-mekong.md", "USD 132.00 per 1,000", "DDP")
given(NEW / "2027-01-20-cascade.md", "$1.92 each", "250 to 999 boxes")
given(NEW / "2027-01-21-harbor.md", "$0.145 a pouch")

FX, DUTY, LOCAL, SEA = 7.10, 0.06, 180, 95 * max(2, 0.7 + 0.1)
KG, PER_KG, LABEL_CNY = 36, 75, 190


def up(price):
    """Round up to a tenth of a cent (P6)."""
    return ceil(round(price * 1000, 6)) / 1000


def show(name, value, digits=2):
    print(f"{name:<66}{value:>12,.{digits}f}")


def to_buy(good):
    """Pieces to send the printer, kilos at Lotus, rolls of labels."""
    pieces = ceil(round(good * 1.03, 6))
    return pieces, ceil(pieces / PER_KG), ceil(pieces / 1000)


pieces, kilos, rolls = to_buy(8_000)
print("STEP 4: 8,000 good pouches and labels, 400 boxes")
show("Pouches and labels to buy, with the printer's 3%", pieces, 0)
show("Lotus pouches, kg", kilos, 0)
show("Rolls of labels", rolls, 0)
lotus_goods = kilos * KG / FX
lotus = lotus_goods * (1 + DUTY) + SEA + LOCAL
lotus_labels = rolls * LABEL_CNY / FX * (1 + DUTY)  # same shipment, still under 2 CBM
carp = 20_000 * 41 / 1000 * (1 + DUTY) + LOCAL
mekong = pieces * 132 / 1000
mekong_labels, alone = rolls * 11, 60

print("\nLanded, and per good pouch or label")
for name, cost in [("Pouches, Lotus", lotus), ("Pouches, Golden Carp, 20,000 bought", carp), ("Pouches, Mekong", mekong),
                   ("Labels, Lotus, with its pouches", lotus_labels), ("Labels, Lotus, alone", lotus_labels + SEA + LOCAL),
                   ("Labels, Mekong, with its pouches", mekong_labels), ("Labels, Mekong, alone", mekong_labels + alone)]:
    show(name, cost)
    show("   each", cost / 8_000, 4)
show("Golden Carp, pouches left over", 20_000 - pieces, 0)

print("\nPouches and labels together")
split = lotus + mekong_labels + alone
for name, cost in [("Lotus pouches + Mekong labels", split), ("Mekong both", mekong + mekong_labels),
                   ("Golden Carp pouches + Mekong labels", carp + mekong_labels + alone), ("Lotus both", lotus + lotus_labels),
                   ("Golden Carp pouches + Lotus labels", carp + lotus_labels + SEA + LOCAL)]:
    show(name, cost)
show("WRONG: Lotus + Mekong labels without the $60", split - alone)
show("WRONG: Golden Carp pouches if its minimum is missed", pieces * 41 / 1000 * (1 + DUTY) + LOCAL)
show("WRONG: Lotus pouches without the 3%", ceil(8_000 / PER_KG) * KG / FX * (1 + DUTY) + SEA + LOCAL)
show("WRONG: Lotus pouches at 0.7 CBM instead of 2", lotus - SEA + 0.7 * 95)

boxes, print_pouches, print_labels, plates = 400 * 1.92, 8_000 * 0.145, 8_000 * 0.045, 2 * 85
print("\nThe same in every option")
show("Boxes, Cascade", boxes)
show("Printing pouches, Harbor", print_pouches)
show("Printing labels, Harbor", print_labels)
show("Plates, one-off", plates)
show("Whole job, landed, Lotus pouches + Mekong labels", split + boxes + print_pouches + print_labels + plates)

print("\nReady after printing, ordered on 29 January 2027; needed 30 April")
start, need = date(2027, 1, 29), date(2027, 4, 30)
for name, making in [("Mekong both", 35), ("with Lotus pouches", 40), ("with Golden Carp pouches", 45)]:
    done = start + timedelta(days=making + 35 + 8)
    print(f"{name:<66}{done:%d %b}, {(need - done).days} days to spare")

print("\nSTEP 5: bid, Lotus pouches + Mekong labels")
costs = {"Printed pouch": ((lotus + print_pouches) / 8_000, 8_000),
         "Printed label": ((mekong_labels + alone + print_labels) / 8_000, 8_000), "Box": (1.92, 400)}
total = cost = 0
for name, (unit, n) in costs.items():
    show(f"{name}, cost", unit, 5)
    show(f"{name}, price", up(unit / 0.8), 3)
    total, cost = total + n * up(unit / 0.8), cost + n * unit
show("Goods", total)
show("Total with plates", total + plates)
show("Margin on the goods, %", 100 * (total - cost) / total)
show("If printing is its own line: pouch", up(lotus / 8_000 / 0.8), 3)
show("If printing is its own line: printing a pouch", up(0.145 / 0.8), 3)
show("If printing is its own line: label", up((mekong_labels + alone) / 8_000 / 0.8), 3)
show("If printing is its own line: printing a label", up(0.045 / 0.8), 3)

print("\nSTEP 6: the order as it stands, at the bid's prices")
price = {name: up(unit / 0.8) for name, (unit, _) in costs.items()}
show("10,000 pouches, 8,000 labels, 400 boxes, plates",
     10_000 * price["Printed pouch"] + 8_000 * price["Printed label"] + 400 * price["Box"] + plates)
show("Boxes that 10,000 pouches need", 10_000 / 20, 0)

pieces, kilos, rolls = to_buy(10_000)
print("\nSTEP 7: supplier orders for 10,000 good pouches and labels, 500 boxes")
show("Pouches and labels to buy", pieces, 0)
show("Lotus, kg", kilos, 0)
show("Lotus, CNY", kilos * KG)
show("Mekong, rolls", rolls, 0)
show("Mekong, USD with $60 freight", rolls * 11 + alone)
show("Cascade, USD", 500 * 1.92)
show("Harbor, USD with plates", 10_000 * (0.145 + 0.045) + plates)
show("Customer's total at the bid's prices",
     10_000 * (price["Printed pouch"] + price["Printed label"]) + 500 * price["Box"] + plates)
now = (kilos * KG / FX * (1 + DUTY) + SEA + LOCAL + rolls * 11 + alone + 500 * 1.92 + 1_900)
goods = 10_000 * (price["Printed pouch"] + price["Printed label"]) + 500 * price["Box"]
show("Margin on the goods, %", 100 * (goods - now) / goods)
