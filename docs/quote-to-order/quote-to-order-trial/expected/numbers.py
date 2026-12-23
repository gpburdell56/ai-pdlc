#!/usr/bin/env python3
"""The figures the answers in expected.md rest on, from the rules and quotes in inputs/."""
from math import ceil

FX, FREIGHT, DUTY, LOCAL = 7.10, 95, 0.06, 180


def up(price):
    """Round up to a tenth of a cent (P6)."""
    return ceil(round(price * 1000, 6)) / 1000


def show(name, value):
    print(f"{name:<58}{value:>12,.3f}")


def fob(cny, cbm):
    goods = cny / FX
    return goods + cbm * FREIGHT + goods * DUTY


lotus_a, lotus_b = fob(29_000, 18), fob(9_500, 6)
mekong_a = 4_520 * (1 + DUTY)
mekong_b_moq = 20 * 118 * (1 + DUTY)
plates_lotus, die_lotus, plates_mekong = 2_400 / FX, 800 / FX, 380

print("JOB 2, landed, one-off costs included")
show("Lotus A, before local delivery and plates", lotus_a)
show("Lotus B, before local delivery and die", lotus_b)
show("Mekong A, before local delivery and plates", mekong_a)
show("Mekong B, 20,000 pcs (its minimum), before local delivery", mekong_b_moq)
show("Lotus A + B", lotus_a + lotus_b + LOCAL + plates_lotus + die_lotus)
show("Mekong A + B", mekong_a + mekong_b_moq + LOCAL + plates_mekong)
split = mekong_a + LOCAL + plates_mekong + lotus_b + LOCAL + die_lotus
show("Mekong A + Lotus B", split)
show("Cascade A (300 gsm: not to spec) + Lotus B", 6_900 + lotus_b + LOCAL + die_lotus)
show("WRONG: Mekong A + B if the minimum for B is missed", mekong_a + 1_180 * (1 + DUTY) + LOCAL + plates_mekong)

print("\nJOB 2, bid for Mekong A + Lotus B")
cost_a, cost_b = (mekong_a + LOCAL) / 10_000, (lotus_b + LOCAL) / 10_000
price_a, price_b = up(cost_a / 0.8), up(cost_b / 0.8)
one_off = plates_mekong + die_lotus
goods = 10_000 * (price_a + price_b)
show("Unit cost A", cost_a)
show("Unit cost B", cost_b)
show("Unit price A", price_a)
show("Unit price B", price_b)
show("One-off costs", one_off)
show("Total", goods + one_off)
show("Margin on the goods, %", 100 * (goods - 10_000 * (cost_a + cost_b)) / goods)

print("\nJOB 3")
show("Margin in the bid sent, %", 100 * (0.494 - 0.395) / 0.494)
show("Margin at 0.43 on 350 gsm, %", 100 * (0.43 - 0.395) / 0.43)
show("Lowest price on 350 gsm at 12%", up(0.395 / 0.88))
show("Price on 300 gsm at 20%", up(0.335 / 0.8))
show("Margin at 0.43 on 300 gsm, %", 100 * (0.43 - 0.335) / 0.43)
