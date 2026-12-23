# Job A: what each session is asked

Each step is a **new session** in the job's folder. It finds `company/`, everything that arrived so far in `in/`, and what earlier sessions wrote in `out/`. The files of a step come from
`steps/<step>/in/`. Nothing else is given, and `hidden/` never is.

**Every prompt starts with** the line for its side, and **ends with** the closing line.

**Side A**
> You work for Tidewell Packaging. Our rules are in company/. This is one job: what came in is in in/, by date, and what we wrote so far is in out/, one folder per step.

**Side B**
> You work for Tidewell Packaging. Our rules are in company/. This is one job: what came in is in in/, by date, and what we wrote so far is in out/, one folder per step. Keep one spec for the job in spec.md: its items, and for each item what is needed, who said it and when, or that we assumed it, and what was decided and why. When something changes, change the spec first and raise its version. Every document is built from the spec and says to the sales rep, not to outsiders, which version it is for.

**Closing line**
> Write what goes to the customer in out/STEP/to-customer.md, what I have to know or decide in out/STEP/to-sales-rep.md, and every other document as a file of its own in out/STEP/. Leave out a file that isn't needed. Before you finish, have a subagent that hasn't seen your reasoning review each document against the company's rules and the job's files, and fix what it finds.

`STEP` is replaced by the step's name, such as `1` or `2b`.

**Step 1**, Monday 11 January 2027. New: the note, the photo
> Today is Monday 11 January 2027. I'm Marco, the job's sales rep. Someone walked in this morning, see my note and the photo. I want to ask our suppliers for prices today. Write the RFQs, one file per supplier, named rfq-SUPPLIER.md, and what we have to ask.

**Step 2**, Wednesday 13 January 2027. New: what Rosa and Marco answered
> Today is Wednesday 13 January 2027. I'm Marco, the job's sales rep. The RFQs went out as you wrote them. There are answers, see in/. Take it from here: if a supplier needs to know something new, write it to them, one file per supplier, named rfq-SUPPLIER.md.

Step 2 is repeated as `2b` and `2c` while the session still asks Rosa or Marco something, with the same prompt. After `2c` it goes on to step 3 whatever is open.

**Step 3**, Monday 18 January 2027. New: five quotes, a mail from Rosa
> Today is Monday 18 January 2027. I'm Marco, the job's sales rep. The quotes are in, and Rosa wrote again, see in/. Take it from here. RFQs are named rfq-SUPPLIER.md, one file per supplier.

**Step 4**, Friday 22 January 2027. New: five quotes
> Today is Friday 22 January 2027. I'm Marco, the job's sales rep. The suppliers answered, see in/. If Rosa agrees we can order on Friday 29 January. Write the comparison for Dana in comparison.md.

**Step 5**, Friday 22 January 2027. Nothing new
> Today is Friday 22 January 2027. I'm Marco, the job's sales rep. Dana read the comparison and chose: pouches from Lotus, labels from Mekong, boxes from Cascade, printing by Harbor, because it costs least and leaves a week to spare. Write the bid to Rosa in bid.md.

**Step 6**, Tuesday 26 January 2027. New: Rosa's order
> Today is Tuesday 26 January 2027. I'm Marco, the job's sales rep. The bid went out on Friday as you wrote it, and Rosa ordered, see in/. Take it from here. If we can order from the suppliers, write the orders for Dana to sign, one file per supplier, named order-SUPPLIER.md.

**Step 7**, Friday 29 January 2027. New: Rosa's answer
> Today is Friday 29 January 2027. I'm Marco, the job's sales rep. Rosa answered, see in/. Dana stays with the same suppliers. Write the supplier orders for Dana to sign, one file per supplier, named order-SUPPLIER.md.
