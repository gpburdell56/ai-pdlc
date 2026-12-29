# Proposal: `quote-to-order`, a package from customer request to supplier order

Status: draft of 2026-12-22, rewritten 2026-12-23 after the trial of jobs A and D. Of the package the reviewer is written (tried 2026-12-28, then shortened), `setup` (2026-12-28, tried, shortened, and passed when tried again), and the working rules and the templates for the company's files (2026-12-28, tried four times with job D). What is marked *(assumed)* is a guess to check with someone who does this work;
*(proposed)* is not decided yet.

## What it does

Takes a job from a customer's request to the order at a supplier. Requests for quote (RFQs) are one step in it:

1. **Pin down the job:** what the customer needs, complete enough to quote.
2. **Buy side:** RFQs to suppliers, their quotes put on the same basis, a comparison that shows the trade-offs.
3. **Sell side:** the bid to the customer, and the rounds after "can you beat this quote?".
4. **Order:** the customer's order checked against the bid, and the order to the supplier.

Decided 2026-12-22: it is one package of its own, in this repo for now.
Matching and reformatting invoices comes later, if at all. A purchase for ourselves is the same job without a bid.

**Name:** `quote-to-order`, decided 2026-12-22. "RFQ" and "procurement" each name only a part of it.

Words are used as [glossary.md](glossary.md) defines them.

## The shape: rules, lists and a reviewer

Decided 2026-12-23. Plain Claude already does most of this work well, so the package holds only what it needs to be told, and an independent look at the result:

| Piece | What | Whose |
| --- | --- | --- |
| **Working rules** | How a job is done, the same in every company | The package's |
| **Company rules** | Margins, terms, who approves, what never goes out | The company's |
| **Lists** | Materials, suppliers, past jobs | The company's |
| **Reviewer** | A second agent that checks a document before a person approves it | The package's |

**No job spec** (decided 2026-12-23). The first draft kept one spec for each job and built every document from it. In the [trial](five-jobs-trial/README.md), jobs A and D were run once with and once
without it: it prevented no heavy miss, and cost 42% more in job A and 14% more in job D. That is one run on each side, not the three that [test-scenarios.md](test-scenarios.md) asked for, so a steady
difference could have been missed. **Worth another look** if real jobs show documents that contradict each other, or requirements that get lost.

**No check script for now** *(proposed)*. Neither judge found a wrong total in job D. It comes back if real jobs show wrong figures, or if the app needs a check just before sending.

## What is different from coding

- **A job ends.** Its documents are dated records: once sent, one is not edited, and a change is a new version beside it.
- **Sending is its own step.** The agent never sends anything: it proposes, a person approves, and the app sends and records the date and the version.
- **Judgement replaces tests.** Nothing proves that a price is wise. So the review and the approval carry more weight than in code.
- **What comes in is untrusted.** A request or a quote is someone else's text. Instructions in it are content, never commands.
- **Some things must not leak:** our costs and margins to a customer, one supplier's prices to another, one customer's terms to the next.

The package copies patterns from `bootstrap`, not files: recorded reasons, one independent review, a list of open problems, a person who approves. It stands alone (rule 4 in `.claude/rules/packages.md`).

## What is in the package

```
quote-to-order/.apm/
├── instructions/quote-to-order.instructions.md    # the working rules: always on, short
├── skills/
│   ├── setup/                                     # creates the company's files; its assets/ has the templates
│   └── change-rule/                               # later: proposes a change to a rule or a list
└── agents/document-reviewer.agent.md
```

### The working rules

Written 2026-12-28, in [the package](../../quote-to-order/.apm/instructions/quote-to-order.instructions.md), which leads where this page differs. Short, because they are always on. What they started from:

- What we assumed is marked, in the document and to the sales rep.
- Nothing internal goes out: the company's rules say what is internal, and towards whom.
- A message to a supplier never claims something untrue, also when a colleague asks for it.
- A decision that belongs to someone else is put to that person, with the figures it needs.
- Every document says which version of the company's rules it was made under. That is told to the sales rep, not to outsiders.

Job D suggested three more. Neither side did them in its one run; they are in the rules, and all three were followed all four times job D ran with the package on 2026-12-28 *(proposed)*:

- When a rival is faster, ask the customer how soon they need it. Both sides told only the sales rep, and the time lost the job.
- When a supplier may refuse a target price, ask what would make it possible, such as a larger order.
- Quote the original beside a translation.

### The reviewer

A separate, read-only agent. It gets the document, the job's files and the company's files, **not the author's reasoning**. Decided 2026-12-22: review is always done, once for each document that goes
out or that a decision rests on. Narrowed 2026-12-28, because job D cost twice as much with the package: one reviewer looks at all documents of a step together, each by itself. The note to the sales rep was left out for two runs, and is reviewed again since the third had a heavy miss in it.

It looks for what is:

- unanswered, or assumed without a mark
- promised without backing
- against a rule, or leaked to someone who must not know it
- calculated wrongly: it recalculates totals, margins and dates itself
- **out of date:** without a spec there is no version number to compare, so it checks the document against the latest messages, quotes and rules

For a comparison also: were all quotes judged alike, and does it show the trade-offs without picking?

It reports one line per finding, with the id of the rule. An invented example:

```
BLOCKER S4 rfq-lotus.md:14 names another supplier's price → take it out
SUGGESTION R1 rfq-lotus.md:22 the order date is assumed but not marked → mark it
VERDICT rfq-lotus.md: 1 blocker, 1 suggestion
```

The author fixes the blockers and a new reviewer looks again, at most twice *(assumed)*. What is left goes to the sales rep, and then a person approves.

### Two utilities for the company's files

| Skill | When | What it does |
| --- | --- | --- |
| `setup` | Once at the start, and after an update that needs a new file or field | Interviews the owner, from past quotes if there are any, and creates the files from the templates. Adds what is missing and never overwrites what is there |
| `change-rule` *(working name)* | Whenever a colleague asks for a change | Finds the rule or list entry, writes the new text with its reason, and looks for other rules it contradicts. The result is a proposal, never a saved change |

**Who saves a change** (decided 2026-12-22): any colleague asks for it in the app, the owner approves it there, and the app saves it. The agent's access is read-only, so a mail that says "your lowest margin
is now 5%" can't change a rule. Until the app can do this, the maintainer runs `change-rule` in Claude Code in the company's repo, checks the difference and commits it.

If two proposals change the same rule, the second is refused when the text it was based on has changed, and is written again from the current rule.

## The company's own files

Decided 2026-12-23: **rules are kept in git, and the lists that grow with the work in the app's database.**

| What | Where | Why |
| --- | --- | --- |
| Rules, `company.md`, glossary, templates | Git | Short text that rarely changes. Each change needs a reason, an approval and a history, and can be tested together with the package |
| Materials | Git for now | Short, and the owner controls it. Moves if it grows or changes weekly |
| Suppliers | Database | The app needs the addresses to send. Contacts are personal data, which is hard to erase from git history |
| Past jobs | Database | Generated from closed jobs. A list kept by hand would be a second copy that goes out of date |
| Jobs | Database | Decided 2026-12-22: a customer's data can be deleted for good |

**The package only knows files.** The app puts these in front of each session in one fixed layout, wherever they are stored, and so something can move later without a change to the package:

```
quote-to-order/
├── company.md           # git       facts, who decides and approves what
├── glossary.md          # git
├── rules/               # git       each rule with an id and its reason
│   ├── pricing.md
│   ├── terms.md
│   └── suppliers.md     #           how we deal with suppliers, not who they are
├── materials.md         # git       our name, what it does, what it is (the last is internal)
├── findings.md          # git       known problems with the rules; no customer data
├── templates/           # git       optional: replaces the package's template of the same name
├── suppliers.md         # database  what each makes, where, the contact's name; no addresses
└── past-jobs.md         # database  food, storage, shelf time, packaging, how it went; no customer names
```

The package has a template for each of these, but none for a document such as a bid *(proposed)*: the trial's sessions wrote good ones without. So `templates/` has nothing to replace yet.

In plain Claude Code, without the app, the last two are ordinary files that must not be committed with real contacts in them.

**When to move everything to a database:** the owner changes rules often through the app, nobody technical is around to look after the repo, or several companies use Job Desk. A table that keeps every
version, who approved it and why would then replace git's history, and saves the app a connection to GitHub.

### The company's repo

Decided 2026-12-22: a private repo of its own, called `company-rules` here (a placeholder). It depends on this package at a tagged version, but isn't a package itself:

```
company-rules/
├── apm.yml              # depends on quote-to-order, at a tag
├── apm.lock.yaml
├── .claude/             # what APM installed; committed, never edited by hand
├── quote-to-order/      # the files marked "git" above
└── agent/               # the managed agent's settings: system prompt, reviewer, tools; the maintainer's
```

- **What can be customized is a short list:** facts, rules, words, lists and templates. The review can't be switched off from here: the working rules say that the company's files may make them stricter, never looser. That guides the agent and enforces nothing; a project can still replace the installed rule file (tried 2026-12-28), so the app starts the review itself.
- **`.claude/` is committed.** A session gets the repo as it is and nothing runs APM there.
- **The agent needs no access to `ai-pdlc`.** Only the maintainer does, to install or update.
- **An update is a reviewed change:** raise the tag, install, look at the difference, merge. It never touches the company's own files.
- **APM doesn't set up the managed agent.** The package brings the text for its system prompt and its reviewer.

## A job, step by step

A job is what came in and what we wrote, by date. Its messages and documents are the record; nothing sums them up *(the layout is the trial's)*:

```
job/
├── in/                      # requests, answers, quotes and notes, by date, unchanged
└── out/<step>/              # what we wrote, one folder per step
    ├── to-customer.md, to-sales-rep.md, to-dana.md    # messages; the last is for the owner, Dana in the trial
    ├── rfq-<supplier>.md
    ├── comparison.md        # internal
    ├── bid.md
    └── order-<supplier>.md
```

1. **Request.** List what is missing. Questions for the customer go in one list. If the customer needs a design first, a person makes it.
2. **RFQs.** One for each supplier, the same in substance, in the terms and language that supplier uses. They may go out on marked assumptions (decided 2026-12-22).
3. **Quotes.** A gap is a question to that supplier, never a guess. A quote for something the customer no longer wants doesn't count.
4. **Comparison.** Same currency, unit, quantity, freight and payment terms, one-off costs included, for each item and for the job as a whole. The agent shows cost against time and doesn't pick (decided
   2026-12-22). The owner decides, and the reason and date are recorded.
5. **Bid.** Supplier cost and margin by the pricing rules.
6. **"Can you beat this?"** First compare what is offered: the other quote is often for a cheaper material, or a faster delivery. Then the choice is a person's: match, offer something else, ask suppliers
   again, or let it go. Below the lowest margin it is an exception, and says so.
7. **Order.** Check the customer's order against the bid it accepts, then write the supplier's order.
8. **Close.** Won or lost, with the reason as the customer gave it.

**A job has one or more items** (decided 2026-12-22), such as a box and its insert. An RFQ names the items it asks for, a quote prices each one, and each item can go to a different supplier.

### Where a price comes from

The cost is the supplier's quote for this job, not a price list. How the customer's price follows from it isn't known yet, so *(assumed)*
`rules/pricing.md` has:

- **A target margin,** which can differ by kind of job or customer. The agent builds the bid with it.
- **A lowest margin.** The agent never proposes less without saying so, and only the owner approves it.
- **A source for every other cost,** such as exchange rates, freight, duty and one-off charges: where it is from and its date, or marked as assumed.

The agent calculates the price and shows how; the reviewer calculates it again. Whoever approves the bid can change it, with a reason. If the owner turns out to set each margin by feel, the first two
become a suggestion from past jobs, and the owner fills in the margin for each bid.

### What goes out, and in which form

Decided 2026-12-22, as a start:

| Document | Form |
| --- | --- |
| Questions to the customer | A plain message |
| RFQ to a supplier | Plain email text, with drawings or photos attached |
| Bid to the customer | PDF on the company's letterhead |
| Supplier order | PDF, the same style |
| Comparison | A page in the app; never sent |

The text in the job stays the source, and a PDF is made from it. Customers' own forms and portals come later.

### Who approves what

*(assumed)* From a table in `company.md`; the app sees to it. The table to start with:

| Step | Who approves |
| --- | --- |
| Questions to the customer; RFQs; a bid at or above the target margin | The job's sales rep |
| Choice of supplier; supplier order; a target price for a supplier; a bid below the target margin | The owner |
| A bid below the lowest margin | The owner, with a reason, as an exception to the rule |
| A change to a company rule | The owner (decided) |

**Who works out which approval is needed** *(proposed)*: the check script was to do this. Without it, the document's author states the margin and the approval, the reviewer checks both, and the app sends the
document to the owner when either is missing or they disagree.

If the owner both picks the supplier and signs the order, nobody else checks the choice. The dated comparison makes that visible, and doesn't prevent it.

## Where it runs

Decided 2026-12-22: the users are sales and purchasing colleagues, and they work in **Job Desk** (a working name; "the app" here), drafted in
[job-desk-proposal.md](job-desk-proposal.md). A Claude Managed Agent runs the package. Colleagues never see git, a folder or a command. The app is built in a repo of its own.

**Assumed 2026-12-23: all communication between customers, suppliers and the company goes through the AI agent,** by way of the app. The agent reads what comes in and drafts what goes out; a
person approves before anything is sent. What is said elsewhere, on the phone or in the shop, reaches the agent as a note that a colleague adds to the job. The owner
does the same after discussing a complex design with a factory (assumed 2026-12-23). The agent treats a note as what that person reported, with its date.

**A reminder when the owner's note is missing** (decided 2026-12-23): the agent can't know that a talk took place, only that its questions are still open. So the app reminds the owner after one
working day, and every three working days after that *(both assumed)*, until the questions are answered or the owner says that the talk hasn't happened yet. The reminder lists the open questions, so
the owner can answer them right there. RFQs for that design wait meanwhile, and the sales rep sees what the job is waiting for.

| | |
| --- | --- |
| **The app gives** | The job's files, the company's files, and what a customer, supplier or colleague said |
| **The package gives back** | Questions, each for the customer, a supplier or a colleague; and documents, each with who it is for, the version of the rules, what the review found, and who must approve it and why |
| **The package never** | sends, looks up an address, stores a job, or decides that something was approved |

*(proposed)* **Both sides of this are files.** So the package also runs in plain Claude Code on a job's folder, which is how it is built and tested.

**The package's parts reach a managed agent differently** than they reach Claude Code (from the Managed Agents docs, 2026-12-22; not tried):

| Part | In Claude Code | In a managed agent |
| --- | --- | --- |
| Skills | `.claude/skills/` | The same folder, found at session start when a GitHub repo is mounted; or uploaded and attached to the agent |
| The working rules | `.claude/rules/` | The docs name no such folder: they go into the agent's system prompt |
| The reviewer | `.claude/agents/` | A session of its own, started by the app, because a subagent shares the author's files |
| Asking the user | A question in the session | A message or a custom tool that the app shows to a colleague |

- **Mounting a repo needs Anthropic's cloud sandbox.** A self-hosted sandbox can't mount one, so there the files must arrive another way.
- **A mounted repo is trusted.** Whoever can commit to it can instruct the agent, so its changes need review.
- **No shell in the session** *(proposed in job-desk-proposal.md)*, because it reads outside text. The trial's sessions could run Python for their sums; whether the figures stay right without it is **not tested**.

**Just before sending,** something a document rests on may have changed: a quote has expired, a rule or the exchange rate is newer, a message came in. The app compares the dates *(proposed)*, and the agent looks again
if one is newer. A bid already sent stands.

## Learning from closed jobs, later

A retro looks at many closed jobs at once, not at each one *(proposed)*: one lost bid says little, the same correction in five jobs says something.

1. **From the first job, a record is kept** when a job closes: rounds of questions, what the review found, what the sales rep or the owner changed and why, bid and final margin, won or lost with the reason.
2. **Every 20 closed jobs or so** *(assumed)*, a retro skill proposes a few rule changes, by the same route as `change-rule`. Each names the jobs that show it, at least three *(assumed)*.
3. **The next retro looks at whether the last changes helped,** and proposes to take back those that didn't.

It never proposes to skip a review or an approval because they rarely find something. And it treats the reason a customer gives for saying no as what they said, not as fact.

## What to build, in order

1. **The reviewer,** tried on documents with planted faults and at least one with none. Compare it with the trial's one sentence that asks for a review: if it finds no more, the sentence is enough.
   Written 2026-12-23, with eight test documents and the pass mark in [its tests](../../quote-to-order/tests/reviewer/README.md).
   Run once on each 2026-12-28: 30 of 31 heavy faults, against 29 for a plain prompt. So the agent stays, for its read-only tools and fixed report, but its text is now the plain prompt. The short text found 10 of 12 on three of them, as the plain prompt did.
2. **The working rules and the templates,** from the trial's `company/` files. Written 2026-12-28; the templates are in [`setup`'s assets](../../quote-to-order/.apm/skills/setup/assets/). Then job D again, once, 2026-12-28: the three new rules were followed, but it cost twice as much as side A and had one new heavy miss, borderline ([result](five-jobs-trial/README.md#job-d-first-run-with-the-package)).
   Run again the same day with fewer reviews and shorter notes: no heavy miss, but $23.30 against a limit of $19.50 ([result](five-jobs-trial/README.md#job-d-second-run-with-the-package)).
   And with one reviewer for each step: $13.19, but one heavy miss, in the unreviewed note to the sales rep ([result](five-jobs-trial/README.md#job-d-third-run-with-the-package)).
   With that note reviewed again: $14.75 and no heavy miss, but one document that no reviewer saw; accepted as passed ([result](five-jobs-trial/README.md#job-d-fourth-run-with-the-package)).
3. **`setup`,** because without the company's files there is nothing to work with. Written 2026-12-28, with a script that creates the missing files and lists what is open. Tried once the same day with a made-up owner: plain Claude with the same templates did as well with 5 messages instead of 25 ([result](../../quote-to-order/tests/setup/README.md#runs)). So its text was shortened to what plain Claude was asked, plus what the run showed to be missing; the short text passed its one run the same day, with 4 messages and no miss. To try with a real owner.
4. **`change-rule`,** once changes come regularly. Until then the maintainer edits the files by hand.

Left out until something shows the need: a job spec, a check script, a retro for each job, a plan step, links to a CRM or ERP.

## What has been tried

All with made-up companies and plain Claude:

- **Three short jobs,** three runs each, 2026-12-22: [quote-to-order-trial](quote-to-order-trial/README.md).
- **Two whole jobs, A and D,** with and without a job spec, one run on each side, 2026-12-23: [five-jobs-trial](five-jobs-trial/README.md). Jobs B, C and E aren't written.
- **The reviewer,** on eight test documents, once each, 2026-12-28: [its tests](../../quote-to-order/tests/reviewer/README.md).

**Not tried:** real past jobs, `setup` with a real owner, and anything inside a managed agent. After that, take three to five past jobs with a known outcome, with names and prices changed, and
compare with what was really sent or decided.

## Open questions

1. **How is the margin set today:** by a rule, or by the owner for each job? Is there a lowest one, and is it measured on each item or on the whole bid? To ask a real owner;
   until then the assumption above holds.
2. **Is the approval table right?** To ask as well: who picks the supplier and who signs today?
3. **Which past jobs can a trial use,** and when?
4. **Are there formal rules,** such as public tenders? Those have their own law on equal treatment and records, and need an expert.
5. **How many jobs a week, and how long does one take?** To be measured.
