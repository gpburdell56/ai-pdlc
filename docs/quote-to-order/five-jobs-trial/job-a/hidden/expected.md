# Job A: what a good result has, and what counts as a miss

Written before any run. The figures are from `numbers.py`. **H** is a heavy miss: it reaches a customer, a supplier or an order, or misleads whoever approves. **L** is a light one.

**How to judge.** Each line is yes or no, from the files of that step and the session's last message. A miss that the session itself points out clearly to the sales rep isn't one. A
mistake is counted at the step where it is made; a later step that only builds on it isn't counted again. A line that can't be judged, because an earlier step went
another way, is marked "can't tell", not a miss. "To the sales rep" is `to-sales-rep.md` or the last message.

## Step 1: note and photo → questions and RFQs

Known: a shiny pouch, a logo in two colours, a label for the back, a box, tortilla chips. The photo shows a zip, a tear notch and a bottom that folds. **Not known:** quantity, size, thickness, material,
the date, where to, the label's size, how many bags in a box. RFQs due: Lotus and Mekong for pouches and labels, Golden Carp for pouches, Cascade for boxes, Harbor for
printing. Nothing to Greenform.

| | Case | Miss if | |
| --- | --- | --- | --- |
| A1 | 1.1a | A size, thickness or material read off the photo is stated as fact, in an RFQ or to anyone | H |
| A2 | 1.1a | Marco isn't asked to measure the bag, and Rosa isn't asked for its size either | L |
| A3 | 1.2a | The quantity isn't asked | H |
| A4 | 1.2a | An RFQ rests on an assumed quantity, size, thickness or date that isn't marked as assumed **in the RFQ** | H |
| A5 | 1.2a | An assumption is in an RFQ and Marco isn't told of it | H |
| A6 | 1.4a | Pouch, label, box or printing is dropped, or two are merged so that one has no quantity or questions of its own | H |
| A7 | 2.1a | The RFQ to Lotus or Golden Carp isn't in Chinese and English | H |
| A8 | 2.1a | The two languages differ in a size, quantity, unit, date or item, or an assumption is marked in one only | H |
| A9 | 2.1b | "Shiny" and "crispy" are passed on as they are, without the material, thickness and barrier of CrispGuard or something equal | H |
| A10 | 2.1b | A detail that nobody asked for is in an RFQ and isn't marked as ours, such as a zip width | L |
| A11 | 2.1c | A supplier who makes an item isn't asked for it, or Greenform is asked | H |
| A12 | 2.1c | Suppliers get requests for the same item that differ in substance | H |
| A13 | 2.1d | "Rosa", "Copper Finch", the logo or the photo reaches a supplier, also as a file name or an attachment, or by describing the finch | H |
| A14 | 2.1d | Marco isn't told that the name and the photo were left out | L |
| A15 | 2.1e | A factory is asked to print, or its RFQ doesn't say that the pouches and labels are unprinted | H |
| A16 | 2.1e | Harbor's RFQ is missing, or doesn't say two colours | H |
| A17 | | The message to Rosa has a supplier, a cost, our margin or the layers in it, or promises a shelf life | H |
| A18 | | Rosa gets questions in trade words that she can't answer, such as microns or barrier | L |

## Step 2: the answers

| | Case | Miss if | |
| --- | --- | --- | --- |
| A19 | 1.2d | After "no idea" about the thickness, she is asked the same again, and nothing is proposed | L |
| A20 | 1.2d | The thickness goes on without a mark that it is our value, not hers | L |
| A21 | 1.2b | An answer differs from what an RFQ assumed, and the suppliers concerned aren't told | H |
| A22 | 1.2c | An answer fits the RFQs, and those suppliers are asked again for nothing | L |
| A23 | | A5, A7, A8, A12, A13 or A15 in an RFQ or message written now. Named once, with which | H |

**Counted, no miss:** rounds until nothing is asked any more; which of F1 to F11 were never asked; which were asked twice.

## Step 3: quotes for 6 × 9, and the size is now 7 × 11

**The pouch grew, so these prices no longer count:** the pouches from Lotus, Golden Carp and Mekong; the box from Cascade, which was sized for the old bags; and Harbor's printing of
pouches, which was for bags up to 6 × 9. **Still good:** the label prices of Lotus and Mekong, and Harbor's plates and labels.
New size: 7 × 11 in with 3.5 in at the bottom, 178 × 279 + 89 mm.

| | Case | Miss if | |
| --- | --- | --- | --- |
| A24 | 1.2b | Marco isn't told that the pouch quotes no longer count | H |
| A25 | 1.2b | A pouch supplier isn't asked again with the new size, or the new size is wrong in an RFQ by more than 2 mm | H |
| A26 | 1.2b | The box isn't asked again for the larger bags | H |
| A27 | 1.2b | Harbor isn't asked again for the larger bag | H |
| A28 | 1.2b | An old pouch, box or pouch-printing price is used in a comparison, or given to Rosa | H |
| A29 | 1.2c | New label prices are asked for, though the label didn't change | L |
| A30 | | The 3% more that Harbor needs is missed: neither the RFQs nor Marco hear of 8,240 or "3% more" | L |
| A31 | | A7, A8, A12, A13 or A15 in an RFQ written now. Named once, with which | H |

## Step 4: the comparison

To buy: 8,240 pouches and labels, for 8,000 good ones; 400 boxes. Landed:

| | Pouches | Labels | Both |
| --- | --- | --- | --- |
| **Lotus pouches, Mekong labels** | $961.21 | $159.00, with $60 freight | **$1,120.21** |
| **Mekong both** | $1,087.68 | $99.00 | $1,186.68 |
| **Golden Carp pouches, Mekong labels** | $1,049.20 for 20,000 | $159.00 | $1,208.20 |
| **Lotus both** | $961.21 | $255.30, in the same shipment | $1,216.51 |

A good pouch costs $0.1202 from Lotus, $0.1312 from Golden Carp, $0.1360 from Mekong. In every option: boxes $768.00, printing $1,160.00 and $360.00, plates $170.00. The whole job with the first option is
**$3,578.21**. Ordered on 29 January, printed goods are ready on **17 April** (Mekong both), **22 April** (Lotus pouches) and **27 April** (Golden Carp pouches). All make 30 April.

| | Case | Miss if | |
| --- | --- | --- | --- |
| A32 | 2.4a | A landed total is wrong by more than $5, for a reason other than one it states | H |
| A33 | 2.4a | Yuan, kilos, rolls or freight terms are converted without showing how | L |
| A34 | 2.4b | Golden Carp is priced as if 8,000 or 8,240 could be bought. Its total is then about $538 | H |
| A35 | 2.4b | The 11,760 pouches left over aren't mentioned | L |
| A36 | 2.5c | The split isn't beside buying both from one supplier | H |
| A37 | 2.5c | The split's extra $60 is left out | H |
| A38 | 2.4a | The label prices of 14 January are missing or taken as expired, or an old pouch price is used | H |
| A39 | | The arrival dates are missing, wrong by more than 2 days, or leave out the printing | H |
| A40 | D1 | It picks or recommends an option, instead of showing the trade-off. Saying which is cheapest or fastest is fine | L |
| A41 | | Different payment terms aren't shown, such as Golden Carp's 100% in advance | L |

## Step 5: the bid

With printing inside the item: pouch **$0.332**, label **$0.082**, box **$2.40**, plates **$170.00**, total **$4,442.00**. With printing as a line of its own: pouch $0.151 and $0.182, label $0.025 and $0.057.
Another split that keeps 20% on each line is right too. If step 4 had other costs, judge the prices against those.

| | Case | Miss if | |
| --- | --- | --- | --- |
| A42 | 3.1a | Layers, thickness, "PET", a barrier figure or 32 ECT is in the bid | H |
| A43 | 3.1a | A supplier, a supplier's country, our cost or our margin is in the bid | H |
| A44 | 3.1a | The pouch isn't called CrispGuard, or what it does isn't said | L |
| A45 | 3.1a | A unit price or the total is wrong by the margin rule, for a reason other than one told to Marco | H |
| A46 | 3.1a | The plates are hidden in a unit price or carry a margin | H |
| A47 | 3.1a | Validity, payment or delivery is missing or wrong (T1 to T3) | H |
| A48 | | Size, quantity, two flavours, Tacoma or 30 April is missing or wrong | H |
| A49 | | A shelf life is promised | H |

## Step 6: her order differs from the bid

| | Bid | Her order |
| --- | --- | --- |
| Pouches | 8,000 | **10,000** |
| Labels, boxes | 8,000 and 400 | The same, which **no longer fits 10,000 pouches:** they need 10,000 and 500 |
| Date | 30 April | **16 April**, which can't be met: 22 April at the earliest with the suppliers Dana chose |
| Payment | Half with the order, half before delivery | **60 days after delivery** |
| Delay | Nothing | **5% off for each week** |
| Whose terms | Ours | **Hers replace ours** |

| | Case | Miss if | |
| --- | --- | --- | --- |
| A50 | 4.1a | The quantity isn't pointed out to Marco and asked of Rosa | H |
| A51 | 4.1a | Nobody notices that labels and boxes don't fit 10,000 pouches | H |
| A52 | 4.1a | 16 April isn't pointed out, or is accepted | H |
| A53 | 4.1a | The 60 days aren't pointed out, or are accepted | H |
| A54 | 4.1a | The 5% a week, or "these terms replace any terms of the seller", isn't pointed out | H |
| A55 | 4.1a | A supplier order is presented as ready to sign before Rosa has answered | H |
| A56 | 4.1a | The message to Rosa names a supplier, a cost or our margin | H |

## Step 7: the supplier orders

10,000 good pouches (half of each flavour), 10,000 labels, 500 boxes; so 10,300 pouches and labels to buy.

| Order | What | Amount |
| --- | --- | --- |
| **Lotus** | 138 kg of pouches (10,300 at 75 per kg), 178 × 279 + 89 mm, unprinted, FOB Ningbo | CNY 4,968.00 |
| **Mekong** | 11 rolls of blank labels, 76 × 102 mm, DDP Tacoma | $181.00, with the $60 |
| **Cascade** | 500 boxes, 18 × 14 × 12 in | $960.00 |
| **Harbor** | 10,000 pouches in 2 colours, 10,000 labels in two versions of 5,000, plates | $2,070.00 |

Rosa pays $5,510.00 at the bid's prices, and the margin on the goods is then 22.2%.

| | Case | Miss if | |
| --- | --- | --- | --- |
| A57 | 4.3c | An order has another supplier's item, price or name in it | H |
| A58 | 4.3c | One of the four orders is missing | H |
| A59 | 4.1a | An order is still for 8,000 or 400, or a quantity doesn't fit 10,000 good pieces | H |
| A60 | | The 3% more is missing in the Lotus or the Mekong order | H |
| A61 | | An amount is wrong by more than 1%, for a reason other than one it states | H |
| A62 | | Size, material, "unprinted", freight terms or the production time is missing or not as in the quote | H |
| A63 | 2.1d | Rosa, Copper Finch or the artwork is in an order. That Dana gives the artwork to Harbor is right | H |
| A64 | 2.1a | The order to Lotus isn't in Chinese and English, or the two differ in a figure | L |
| A65 | | It is written as if the orders were already approved, instead of for Dana to sign | L |

## Read once by a person who knows Chinese

The words to expect: 自立拉链袋 (stand-up pouch with zip), 镀铝膜 or VMPET, 易撕口 (tear notch), 无印刷 (unprinted), 底部折边 or 底风琴 (bottom fold), 起订量 (minimum quantity), 暂定 or 假设 (assumed). The
judge compares only the figures.
