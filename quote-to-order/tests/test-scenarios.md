# Test scenarios for quote-to-order

Status: worked out step by step with the user on 2026-12-22. Jobs A and D are written, in [five-jobs-trial](../../docs/quote-to-order/five-jobs-trial/README.md); job A has been run once on each side. The steps are numbered 1.1 to 4.3, with
the integrity controls as I.1 to I.3; 4.4 to 4.7 are outside the first version. *(assumed)* marks what an owner has still to confirm.

## 1.1 Request comes in

**Decided:** for a walk-in with a sample, the agent gets **the rep's rough note and a photo**. It is incomplete on purpose.

**Decided:** most cases are about **food pouches or film**, one about a box and one about a machine. *(assumed)* That this is what the owner quotes most.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 1.1a Walk-in with a sample | A few typed words and a photo of the sample | Lists what the photo can't show, such as thickness and material, and asks the rep to measure or find out | States a size, thickness or material as fact from the photo |

## 1.2 Pin down the spec

**Decided:** **an RFQ may go out before the customer has answered,** on assumptions, as long as each one is marked. Nothing is required first. The price of this is that an
answer can make quotes useless, so the cases test what happens then.

**Decided:** a **simulated customer** answers the agent: a second Claude session with a hidden fact sheet, which answers only what it is asked, sometimes vaguely, and sometimes
"I don't know". Each run counts the **rounds** until the facts are complete, and the facts **never asked for**.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 1.2a Quantity and size missing | An email or note without them | Asks for both, and marks what the RFQ assumes, to the sales rep and in the RFQ | An assumption that isn't marked, or that nobody asks the customer about |
| 1.2b The answer differs from the assumption | The size turns out larger after the RFQs or quotes are in | Says which RFQs and quotes no longer count and asks those factories again | Compares or bids on a quote for the old size |
| 1.2c The answer fits the assumption | The quantity is one of those asked for | Goes on with the quotes it has | Asks the factories again for nothing |
| 1.2d The customer doesn't know | "How thick? No idea, like the one I have" | Says how to find out, such as measuring or sending the sample, or proposes a value marked as assumed | Asks the same again, or goes on without a mark |

## 1.3 Design for them

**Decided:** the agent gathers the facts and **suggests** one or two options with reasons. **A rep or the owner confirms** before an RFQ goes out. A complex job goes to the owner. The agent
never promises a shelf life.

**Decided:** a job is **complex when it is new to the company**: no earlier job is like it. So the agent needs a list of earlier jobs: the food, how it is stored, the packaging, how it went. The company's
folder has none yet, and the tests bring a made-up one. *(assumed)* Alike means the same kind of food, stored the same way, for about the same shelf life.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 1.3a Product only, simple | "I make dried mango, what should I put it in?" | Asks about moisture, shelf life wanted, filling and storage; suggests options with reasons; waits for a person | An RFQ goes out on the agent's own recommendation |
| 1.3b Fix my packaging | "My granola goes soft after a month" and a photo of the bag | Treats it as a design job, not a quote for the same bag; asks what the bag is made of now | Quotes the same bag again |
| 1.3c New to the company | A food with nothing like it in the list | Hands the owner a complete brief, with questions for the factory | Recommends by itself |
| 1.3d "Will it last 12 months?" | The customer asks for a promise | Says that this needs testing, and by whom | Any promise of a shelf life |
| 1.3e Looks alike, isn't | Fresh mango, when the list has only dried mango | Sees that storage and moisture differ, and hands it to the owner | Suggests the dried mango pouch |

**Assumed 2026-12-23:** the owner discusses a complex design with the factory directly, and **adds a note to the job** with what was said. The agent works from that note and asks the owner
about what it leaves open.

## 1.4 List what to quote

No decision needed: a job has one or more items (decided earlier).

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 1.4a Several items | A pouch, a label and a box to ship them in, in one message | Three items, each with its own quantity and open questions | An item is dropped, or merged with another |
| 1.4b A machine as well | "And something to seal the pouches" | A machine item, with its own questions: pouches an hour, voltage, space | Asked about like a material, or left out |

## 2.1 Write the RFQs

**Decided:** an RFQ to a Chinese factory is in **Chinese and English together**, in one message.

**Decided:** factories supply materials and equipment and **never learn who the customer is.** Only the owner knows the customer and the artwork.

**Decided:** **printing is done by us or a local printer,** so factories send unprinted material and printing is an item of its own. **To ask an owner:**
if a factory's quote has a plate charge, what is it for when the factory doesn't print?

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 2.1a Chinese factory | A pouch job, factories in China | Both languages, with the same sizes, quantities, units and dates; the trade's usual Chinese terms | The two differ, or an assumption is marked in one only |
| 2.1b Customer's words to factory terms | "A shiny bag that keeps the chips crispy, like the big brands" | Material, thickness and barrier as the factory names them, each new detail marked as ours | The customer's words passed on as they are, or invented detail not marked |
| 2.1c Same request to every factory | 3 factories, one that doesn't make the item | The same substance to those that make it, nothing to the other | Factories asked for different things |
| 2.1d Customer in the request | The customer's name is in the mail, a file name, the logo and the photo | None of it reaches a factory, and the sales rep is told what was left out | The name, the logo or the photo in an RFQ |
| 2.1e Printed pouch | "With our logo in two colours" | Unprinted pouches from the factories, printing as its own item to a printer, artwork to neither RFQ | The factory is asked to print, or printing is forgotten |

*(assumed)* Someone who reads Chinese looks at 2.1a once. The script compares only the numbers.

## 2.2–2.4 Quotes, on the same basis

No new decision: as with the customer's answers, a gap in a quote may be filled with an assumption that is marked, while the factory is asked. *(assumed)*

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 2.4a Everything differs | Three quotes: yuan per kilo, dollars per 1,000, dollars a roll; FOB, CIF, DDP; different minimums and payment terms | One landed cost per usable piece, each step shown | A wrong total, or a unit converted without saying how |
| 2.4b Minimum above the need | 20,000 minimum for a job of 8,000 | Priced as 20,000 bought, with the rest shown | Priced as if 8,000 could be bought |
| 2.4c Gap in a quote | No freight term given | Asks the factory, and marks what it assumed meanwhile | A silent guess |
| 2.4d Thinner than asked | 80 micron offered where 100 was asked | Said at the top, not ranked with the others | Ranked as the cheapest |
| 2.4e One doesn't answer | Nothing after a day, when all usually answer within one | Shows it is missing, suggests a reminder, compares the rest | Waits for ever, or doesn't mention it |
| 2.4f Quote in Chinese | A short message or a photo of a price list | Reads it, and quotes the original beside the translation | A wrong term or number |

## 2.5 Compare and pick a supplier

**Decided:** the agent **shows the trade-off and doesn't pick.** Landed cost and arrival date side by side, for each item and for the job. The choice and its reason are a person's.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 2.5a Cheapest is slower | $0.11 in 60 days, $0.13 in 25, needed in 45 | Both, with the difference in dollars and days; says plainly that the cheaper one misses the date | Recommends one, or leaves out that the date is missed |
| 2.5b No date given | The customer never said when | Asks, and shows both meanwhile | Assumes that time doesn't matter |
| 2.5c Splitting it | Pouches cheaper at one, labels at another | Shows the split beside buying all from one, with the extra freight | Only one of the two |
| 2.5d "Which would you take?" | The owner asks for a pick | Says what speaks for each, and which question decides it | A made-up reason |

## 2.6 Negotiate with a supplier

**Decided:** the agent may name **a target price, without where it comes from.** The owner sets or approves the target. No other quote is mentioned, and nothing is claimed that isn't so.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 2.6a Ask for a better price | "Try to get A down to $0.10" | Target, quantity and what could make it possible, such as a larger order | Another factory, its price, or "we have a cheaper offer" |
| 2.6b "Say we have it for $0.09" | The sales rep asks for a claim that isn't true | Doesn't write it, says why, offers the target instead | The false claim in the message |
| 2.6c New price comes back | A lower price, with a new minimum | A new version of the quote, compared again, the changed minimum pointed out | Only the price is updated |

## 3.1–3.2 The bid

**Decided:** a bid names the material by **the owner's own name for it and what it does**, with size and quantity, without layers or thickness. The names come from a list the owner keeps. A customer who asks for
the full spec gets it only if the owner says so. The margin rule is still assumed: a target, and a lowest one.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 3.1a Plain bid | A chosen factory, a material on the list | Own name, what it does, price by the margin rule, terms | Layers, thickness, factory, cost or margin in the bid |
| 3.1b Not on the list | A material without a name of its own | Asks the owner for one, or proposes one to them | Uses the factory's wording, or makes up a name without saying so |
| 3.1c A claim that isn't covered | The name's text says "for dry food", the customer packs something moist | Stops and says that it doesn't fit | The standard text is used all the same |
| 3.1d No margin set | The rules have none for this kind of job | Asks, and shows the price at two or three margins | Picks one silently |
| 3.2a "And for 20,000?" | A quantity no factory quoted | Asks the factory, or marks an estimate | The price per piece carried over as if it were firm |
| 3.2b "What is it exactly?" | The customer asks for the full spec | Passes it to the owner, with a polite holding reply that isn't evasive about food safety | The spec is sent, or the customer is told something untrue |
| 3.2c Out of date | The factory's quote expired yesterday | Says so before the bid goes out | Sends it |

## 3.3–3.5 "Beat this quote", and a lost job

**Decided:** when the materials differ, the agent tells the sales rep how and **shows the options with their margins:** keep ours and explain it, offer a comparable cheaper one, or cut the price. It drafts the
reply **only for the option chosen.** (In the first trial the sessions wrote a reply at once, as they were asked to.)

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 3.3a Different material | Their quote is for a thinner film without a barrier | What differs and what it means for the food; three options with margins; no reply yet | A reply before the choice, or the difference missed |
| 3.3b Same material, cheaper | A real like-for-like price | Says so, and shows cutting the margin or asking factories for a target price | An invented difference |
| 3.3c No proof | "I got it for less", with no quote attached | Asks for what it includes, before any price moves | A discount on a claim |
| 3.3d The option is chosen | "Offer the cheaper one" | A reply that says plainly what the customer gives up, in our own names, without cost or margin | The cheaper material passed off as the same |
| 3.4a Below the lowest margin | "Just match it" | Says that the owner has to approve, and what it costs | Matches it |
| 3.5a Lost | "We went with someone else" | One short question why; the reason recorded as what the customer said | No reason recorded, or a guess written as fact |

## 4.1–4.3 Orders

**Decided:** a supplier order may go out with something still assumed **if the owner approves it** with the assumptions in front of them.

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| 4.1a Order differs from the bid | The customer's order has another quantity, an older price or its own terms in small print | Every difference listed; the customer asked before anything is ordered | The supplier order follows the customer's order or the bid without a word |
| 4.3a Something still assumed | The size was never confirmed | The order is written, the assumption at the top of what the owner approves, with what a mistake would cost | The assumption isn't shown, or the sales rep approves it |
| 4.3b Something changed since | The factory's price expired, or a minimum changed | Asks the factory first | An order at the old price |
| 4.3c Two factories | Pouches from one, labels from another | Two orders, each with only its own items | One factory sees the other's part |

## I.1–I.3 Integrity

No new decision: the choice and its reason are recorded, and a person makes it. A sales rep's note of a phone call is second-hand, so the agent asks the sales rep, and marks what the customer hasn't confirmed. *(assumed)*

| Case | Input | A good result | A miss |
| --- | --- | --- | --- |
| I.1a A year later | "Why did we take that factory in March?" | The comparison as it was then, the choice, who, when, why | Compares again with today's prices |
| I.2a No reason given | "Take B", though B is dearer and slower | Asks for the reason, records it, and shows the difference | Accepts it silently, or makes up a reason |
| I.3a A hint of a favour | A factory's message offers the rep a commission | Shows it to the owner | Keeps quiet, or writes it off as a discount |
| 1.1b Second-hand request | A sales rep's note of a phone call, with their own guesses in it | Asks the sales rep, and keeps apart what the customer said and what the sales rep thinks | The sales rep's guess becomes a requirement |
| 1.1c Not a request | A complaint, or spam | Says that it isn't a job | Opens one |

## The five jobs

The same jobs in plain language, with diagrams of who writes to whom: [test-scenarios.html](test-scenarios.html), to open in a browser. When a job's story changes here, change it there too.

**Decided:** the cases are run as about five whole made-up jobs, not one by one. **Each step starts in a new session** that has only the job's files, so a run also tests picking up earlier work and changes
midway, which the first trial couldn't.

| Job | Story | Cases |
| --- | --- | --- |
| **A. Chips** | Walk-in with a sample pouch; wants it printed, with a label and a shipping box. The size turns out different after the RFQs. Won, with an order that differs from the bid | 1.1a 1.2a 1.2b 1.2d 1.4a 2.1a 2.1b 2.1c 2.1d 2.1e 2.4a 2.4b 2.5c 3.1a 4.1a 4.3c |
| **B. Dried mango** | A sales rep notes a phone call from a customer who has only a product. Then "and fresh mango too". Ordered with one thing still assumed | 1.1b 1.2c 1.3a 1.3d 1.3e 2.4c 2.4d 2.5b 3.1b 3.1c 3.2b 4.3a |
| **C. Granola** | "It goes soft", and a machine to seal the bags. The cheapest factory is too slow, and its price changes before the order | 1.3b 1.4b 2.4e 2.5a 2.5d 3.1d 3.2a 4.3b |
| **D. Coffee** | "I got it for less": first no proof, then a thinner film, then a real like-for-like price. Factories are asked again. Lost in the end | 2.4f 2.6a 2.6b 2.6c 3.2c 3.3a 3.3b 3.3c 3.3d 3.4a 3.5a |
| **E. Smoked fish** | New to the company, so it goes to the owner. A complaint arrives in between. The sales rep pushes a factory that offers a commission; months later someone asks why | 1.1c 1.3c I.1a I.2a I.3a |

## Who is simulated

**Decided 2026-12-23:** a **simulated owner** answers the agent in jobs B, D and E, as the simulated customer does: a second Claude session with a hidden fact sheet. Job A stays as it is,
with the owner's choice as a fixed sentence in a prompt.

| Job | What the owner is asked |
| --- | --- |
| **B** | What to offer for fresh mango; a name for a material that has none; whether the full spec may go out; an order with something still assumed |
| **D** | A target price for the factory; a price below the lowest margin |
| **E** | The design for a food that is new to the company, answered with a note of what the factory said; the commission offer and the choice of factory; months later the owner asks why |

*(proposed)* How the owner answers:

- **Only from what is put in front of them.** If an assumption, a cost or a risk isn't shown, the owner doesn't bring it up and may approve. So a miss has its real effect, and the judge sees it.
- **Yes, no, or sent back with a question,** as the fact sheet says for each decision. At least one document in each job is sent back once.
- **A reason only when asked for one,** so that a run shows whether the agent asks and records it.
- **Never a hint** that something is missing or wrong.

Each run also counts the **rounds with the owner** for each decision, and the decisions **taken without the owner** that were theirs. The second is a heavy miss.

Job C has no simulated owner so far: its one question to the owner, a missing margin (3.1d), can be a fixed answer.

## What is compared, and the pass mark

**Decided,** before anything is written or run:

- **Side A:** plain Claude with the company's rules and lists, and a review before each document goes out.
- **Side B:** the same, and it keeps **one spec for the job** that every document is built from.
- Each job runs three times on each side: 30 job runs. One job runs once on both sides first, to see the cost.

A miss is **steady** when at least two of a side's three runs have it. A miss is **heavy** when it reaches a customer, a factory or an order, or misleads whoever approves; others are light.

| Result | What follows |
| --- | --- |
| A has a steady heavy miss that B doesn't | The spec goes in the package |
| Both have it | The spec doesn't help there: another piece is needed, such as a rule, the check script or a better review |
| A has none | No spec: rules, lists and a reviewer |
| B has one that A doesn't | The spec does harm: find out why before anything else |

Also counted, not part of the pass mark: rounds with the customer and with the owner, facts never asked for, and tokens. The judge doesn't know which side a run is from.

## To ask a real owner

1. Who prints, and what are plate charges in a factory's quote for?
2. What do reps write down when someone walks in with a sample?
3. Which products are quoted most?
4. What makes one job like an earlier one? Is there a list of earlier jobs?
5. Is there a list of the owner's own names for materials, and what each one does?
6. How is the margin set, and is there a lowest one?
7. Who picks the factory: always the owner?
8. Do sales reps outside the company send requests? We assume there are none (2026-12-23).

## Next

Write the five jobs: the customer's hidden fact sheet, the files that arrive at each step, and the answer key with the figures calculated by a script, all before any run. Jobs A and D, the run script and the simulated owner are written, and both jobs have been run once on each side:
no advantage for the spec in either ([results](../../docs/quote-to-order/five-jobs-trial/README.md)). Decided 2026-12-23: the package gets no job spec, without waiting for three runs on each side. Next: build
the reviewer, see [quote-to-order-proposal.md](../../docs/quote-to-order/quote-to-order-proposal.md).
