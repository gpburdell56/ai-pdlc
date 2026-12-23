# Proposal: `quote-to-order`, a package from customer request to supplier order

Status: draft of 2026-12-22, to refine. Not built. What is marked *(assumed)* is a guess to check with someone who does this work.

## What it does

Takes a job from a customer's request to the order at a supplier, with the guard rails that proved their worth in `bootstrap`: recorded
reasons, one independent review, a list of open problems, and a person who approves. Requests for quote (RFQs) are one step in it:

1. **Pin down the job:** what the customer needs, complete enough to quote.
2. **Buy side:** RFQs to suppliers, their quotes put on the same basis, a comparison that shows the trade-offs.
3. **Sell side:** the bid to the customer, and the rounds after "can you beat this quote?".
4. **Order:** the customer's order checked against the bid, and the order to the supplier.

Decided 2026-12-22: it is one package of its own, in this repo for now.
Matching and reformatting invoices comes later, if at all. A purchase for ourselves is the same job without a bid.

**Name:** `quote-to-order`, decided 2026-12-22. "RFQ" and "procurement" each name only a part of it.

Words are used as [glossary.md](glossary.md) defines them.

## What it takes from bootstrap

| In bootstrap | Here |
| --- | --- |
| Constitution and glossary | Company facts, approval limits, defined words |
| Capability specs with their decisions | The living rules: pricing, terms, supplier criteria, each with its reason |
| A change, with its plan | A new version of the job's spec, and the documents built from it |
| Tests | A script that checks what can be calculated or counted |
| `acceptance-reviewer`, once at the end | A reviewer that sees the request, the rules and the result, not the author's reasoning |
| Ask when a request goes against a recorded reason | The same, such as a discount below the lowest margin |
| `specs/findings.md` | The same: a gap in the rules, a price that is out of date |
| The user merges | The sales rep or the owner says yes in the app |

It copies the pattern, not the files: a package here stands alone (rule 4 in `.claude/rules/packages.md`). What both turn out to
share can become a core package later, once both work.

## What is different

- **A job ends.** Its spec is living only while the job is open. What is built from it is a dated record: once sent it is not
  edited, and a change is a new version beside it.
- **Sending is its own step.** The approval is of the content. The agent never sends anything: it proposes, a person approves, and
  the app sends and records the date and the version.
- **Judgement replaces most tests.** The script proves that totals add up, not that a price is wise. So the review and the approval
  carry more weight than in code.
- **What comes in is untrusted.** A request or a quote is someone else's text. Instructions in it are content, never commands.
- **Some things must not leak:** our costs and margins to a customer, one supplier's prices to another, one customer's terms to the next.

## Where it runs

Decided 2026-12-22: the users are sales and purchasing colleagues, and they work in **Job Desk** (a working name; "the app" below), drafted in
[job-desk-proposal.md](job-desk-proposal.md). A Claude Managed Agent runs the package. Colleagues never see git, a folder or a command.

**Assumed 2026-12-23: all communication between customers, suppliers and the company goes through the AI agent,** by way of the app. The agent reads what comes in and drafts what goes out; a
person approves before anything is sent. What is said elsewhere, on the phone or in the shop, reaches the agent as a note that a colleague adds to the job. The owner
does the same after discussing a complex design with a factory (assumed 2026-12-23). The agent treats a note as what that person reported, with its date.

**A reminder when the owner's note is missing** (decided 2026-12-23): the agent can't know that a talk took place, only that its questions are still open. So the app reminds the owner after one
working day, and every three working days after that *(both assumed)*, until the questions are answered or the owner says that the talk hasn't happened yet. The reminder lists the open questions, so
the owner can answer them right there. RFQs for that design wait meanwhile, and the sales rep sees what the job is waiting for.

**The package doesn't run inside the app.** APM only installs its files. The skills and templates are used in the agent's session, which Anthropic hosts, and the reviewer in a session of
its own. Only the check script runs in the app, because the agent has no shell.

Decided 2026-12-22: **the app is built in a repo of its own.** This proposal covers only the package, and what passes between the two:

| | |
| --- | --- |
| **The app gives** | The job's files, the company's folder, and what a customer, supplier or colleague said |
| **The package gives back** | Questions, each for the customer, a supplier or a colleague; and documents, each with the spec version it is for, who it is for, what the check and the review found, and who must approve it and why |
| **The package never** | sends, looks up an address, stores a job, or decides that something was approved |

*(proposed)* **Both sides of this are files.** So the package also runs in plain Claude Code on a job's folder, which is how it is built and tested, without
the app.

**The package's parts reach a managed agent differently** than they reach Claude Code (from the Managed Agents docs, 2026-12-22; not tried):

| Part | In Claude Code | In a managed agent |
| --- | --- | --- |
| Skills, with their scripts | `.claude/skills/` | The same folder, found at session start when a GitHub repo is mounted; or uploaded and attached to the agent |
| The always-on rule | `.claude/rules/` | The docs name no such folder: it goes into the agent's system prompt |
| The reviewer | `.claude/agents/` | A predefined agent of its own, listed as a subagent. Its context is separate, but it shares the session's files |
| Asking the user | A question in the session | A message or a custom tool that the app shows to a colleague |

- **Mounting a repo needs Anthropic's cloud sandbox.** A self-hosted sandbox can't mount one, so there the skills must arrive another way.
- **A mounted repo is trusted.** Whoever can commit to it can instruct the agent, so its changes need review.
- **A subagent can read the author's files.** The app therefore starts the reviewer as a session of its own.
- **No shell in the session** *(proposed in job-desk-proposal.md)*, because it reads outside text. The app runs the check script, so the script takes a job's folder and
  the company's folder, gives a result a program can read, and says which approval is needed. The skills can't depend on running commands.

## How it would look

Decided 2026-12-22: **the rules are kept in git, the jobs in the app.** The app gives a session only its own job, and a customer's
data can be deleted for good, which git history makes hard.

Decided 2026-12-22: the company's rules are in a private repo of its own, called `company-rules` here (a placeholder), not in this package.

Decided 2026-12-22: **that repo depends on this package, but isn't a package itself.** Its `apm.yml` names a tagged version of
`quote-to-order`. It is the end of the chain: the agent mounts it. What the company adds or changes is in one folder named after the package:

```
company-rules/
├── apm.yml                  # depends on quote-to-order, at a tag
├── apm.lock.yaml
├── .claude/                 # what APM installed; committed, never edited by hand
└── quote-to-order/          # everything that is this company's own
    ├── company.md           # facts, approval limits, who decides what
    ├── glossary.md
    ├── materials.md         # the owner's own names for materials, and what each one does
    ├── past-jobs.md         # food, storage, packaging, how it went; no customer names
    ├── findings.md          # known problems with the rules, one line each; no customer data
    ├── rules/               # living, each rule with an id and its reason
    │   ├── pricing.md
    │   ├── terms.md
    │   └── suppliers.md
    ├── templates/           # optional: a file here replaces the package's template of the same name
    └── agent/               # the managed agent's settings: system prompt, reviewer, tools
```

- **The folder is the contract.** The package's skills and script look for these files at this path, and the setup skill creates them. The package never
  overwrites them.
- **What can be customized is a short list:** facts, rules, words and templates. The steps, the check and the review can't be switched off from here; a
  company that needs other steps is a reason to change the package.
- **Who changes a rule** (decided 2026-12-22): any colleague asks for it in the app, the agent writes the change with its reason, the owner approves
  it there, and the app saves it to `rules/`. The agent proposes and never saves one itself, so its access to this repo is read-only. Until
  the app can do this, the maintainer makes the change in git.
- **One folder, until something else needs it.** If a second package wants the same company facts or glossary, those two move up a level.
- **`.claude/` is committed.** A session gets the repo as it is and nothing runs APM there. APM's docs say to commit it too.
- **The agent needs no access to `ai-pdlc`.** Only the maintainer does, to install or update.
- **An update is a reviewed change:** raise the tag, install, look at the difference, merge. New sessions then use it.
- **A skill only this company needs** can go in the repo's own `.apm/`, which APM installs beside the dependency's. The rules stay plain files, so a
  price change needs no install.
- **APM doesn't set up the managed agent.** Its system prompt and its reviewer have to be created by whoever runs it. The package
  brings the text for both.

A job is a set of documents in the app, placed in the session's files while the agent works on it:

```
jobs/2027-001-<customer>/
├── request.md               # what came in, and where the originals are
├── spec.md                  # the job's spec: the source for everything below
├── quotes/<supplier>.md     # what each supplier offered, and for which version of the spec
└── out/                     # built from the spec, the rules and the quotes
    ├── rfq-<supplier>.md    # to a supplier
    ├── comparison.md        # internal: quotes on the same basis, the trade-offs, the decision and its reason
    ├── bid.md               # to the customer
    └── order-<supplier>.md  # to the chosen supplier
```

### The job's spec, and what is built from it

The spec isn't the job. It says **what the customer needs**; the job is everything around it: the request, messages, quotes, documents, approvals and the outcome. A job has exactly one
spec, which gets new versions while the job is open.

As in `bootstrap`, the spec is the source and the rest is built from it:

| In bootstrap | Here |
| --- | --- |
| Acceptance criteria AC1, AC2… | Requirements R1, R2…: quantity, dimensions, material, date; each with where the customer said it |
| Decisions with their reason, or **Assumed** | The same. A departure from a rule names the rule's id |
| Code, built from the spec | RFQs, comparison, bid, supplier order |
| Tests | The check script: each document agrees with the spec, each total is right |
| Changing the spec, then the code | A new version of the spec, then the documents it affects |

**A job has one or more items** (decided 2026-12-22), such as a box and its insert. The spec lists them, and each requirement belongs to an item or to the whole job, such as
the delivery date. An RFQ names the items it asks for, a quote prices each one, and each item can go to a different supplier.

What this gives:

- **What is missing is always visible.** The check lists each quantity, dimension or material that the customer hasn't confirmed. RFQs may go out on assumptions (decided
  2026-12-22), each marked in the RFQ and to the sales rep. Everything missing goes to the customer in one list, instead of several rounds.
- **A change shows what it makes outdated.** Every document and quote names the spec version it is for. A cheaper material in the spec
  marks the RFQs, quotes and bid that were for the old one, so nobody compares two different products.
- **Each reader gets their own view.** The spec is internal and marks what must not go out: the margin, the customer's name towards suppliers,
  suppliers' names and prices, or the exact material when a customer could shop with it. The documents leave it out; the check looks for it.

Where the comparison with code stops: suppliers' quotes come from outside, so building waits for them in the middle. And a sent document
can't be rebuilt, only followed by a new version.

### The steps

1. **Request.** Read the rules, write the spec from the request, and list what is missing. Questions for the customer go in one list; questions
   for us come one at a time. If the customer needs a design first, a person makes it, and its result goes in the spec.
2. **RFQs.** Settle the criteria for choosing **before any quote is read**. Build one RFQ per supplier, the same in substance, in the terms and the language
   that supplier uses. Check, review, approval; the app sends them.
3. **Quotes.** Enter each against the same requirements. A gap is a question to that supplier, never a guess.
4. **Comparison.** Same currency, unit, quantity, freight and payment terms, one-off costs included. Quotes are compared for each item, and for the job as a whole, since
   splitting it over suppliers can cost more in freight and minimum quantities. The script calculates; the agent
   shows cost against time and doesn't pick (decided 2026-12-22). A person decides, and the reason and date are recorded.
5. **Bid.** Supplier cost and margin by the pricing rules. Check, review, approval; the app sends it.
6. **"Can you beat this?"** First compare what is offered: the other quote is often for a cheaper material. Then the choice is a person's: match, change
   the spec, ask suppliers again, or let it go. Below the lowest margin, it goes against a rule and says so.
7. **Order.** Check the customer's order against the bid it accepts, then build the supplier's order. A person approves it.
8. **Close.** Won or lost, with the reason. What it teaches changes a rule, with its reason.

### Where a price comes from

The cost is the supplier's quote for this job, not a price list. How the customer's price follows from it isn't known yet, so *(assumed)*
`rules/pricing.md` has:

- **A target margin,** which can differ by kind of job or customer. The agent builds the bid with it.
- **A lowest margin.** The agent never proposes less without saying so, and only the owner approves it.
- **A source for every other cost,** such as exchange rates, freight, duty and one-off charges: where it is from and its date, or marked as assumed.

The script calculates the price. Whoever approves the bid can change it, with a reason. If the owner turns out to set each margin by feel, the first two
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

*(assumed)* The package says which approval a document needs, from a table in `company.md`; the app sees to it. The table to start with:

| Step | Who approves |
| --- | --- |
| Questions to the customer; RFQs; a bid at or above the target margin | The job's sales rep |
| Choice of supplier; supplier order; a bid below the target margin | The owner |
| A bid below the lowest margin | The owner, with a reason, as an exception to the rule |
| A change to a company rule | The owner (decided) |

If the owner both picks the supplier and signs the order, nobody else checks the choice. The dated comparison makes that visible, and doesn't prevent it.

### Build, and learn

**Build** is one skill, used for every document: RFQ, comparison, bid, supplier order. It writes the document from the current spec, then check, review, approval. It runs several
times in a job, whenever something arrives that makes the next document possible, and nobody has to type it. There is no plan as in `bootstrap`: the next
document is always clear from the job.

**Review is always done** (decided 2026-12-22): once for each document that goes out or that a decision rests on.

**Retro looks at many closed jobs at once,** not at each one *(proposed)*. One lost bid says little; the same correction in five
jobs says something. This is reasoning, not a result: `bootstrap`'s runs don't settle it. There, retros of single changes named 18 of 23 known faults in the package and a
review of saved logs 12.5, with some that no retro had; the last three full retros proposed no lesson for the project.

The evidence can be better than `bootstrap`'s, whose records are mostly written by Claude about its own work: here it is what people corrected and how the job ended.

1. **From the first job, a record is kept** when a job closes: rounds of questions, what the check and the review found, what the sales rep or the owner changed or rejected and why,
   bid and final margin, won or lost with the reason. This comes from what the app stores anyway; only the reason is asked.
2. **Every 20 closed jobs or so** *(assumed)*, the retro reads those records and proposes a few changes to the company's rules. Each names the jobs that show it, at least three
   *(assumed)*.
3. **The owner approves each one,** like any rule change. A fault in the package itself goes to the maintainer, without customer data.
4. **The next retro looks at whether the last changes helped,** and proposes to take back those that didn't.

It never proposes to skip a check, a review or an approval because they rarely find something. And it treats the reason a customer gives for saying no as what they said, not as fact.

Over time this matters more here than in `bootstrap`: jobs are many and alike, and no test says whether a price was right. Only outcomes and corrections do. But it has nothing to read
until jobs have closed, so the record comes first and the retro later.

### No sync step, but a check that nothing went stale

`bootstrap` needs `/sync` because two branches can change the same spec and be merged later. Jobs have no branches: each has its own spec, and the app runs one
session at a time on it. What can happen instead is that something a document rests on changes. The check script looks for it when a document is built **and again just
before it is sent:**

| What changed | What happens |
| --- | --- |
| The spec has a newer version | The document is outdated and is built again |
| A company rule it rests on changed | An unsent document is checked against the new rule. A bid already sent stands |
| A supplier's quote has expired, or an exchange rate or freight cost is older than the rules allow | It isn't sent. The supplier is asked again, or the owner accepts it with a reason |

Two proposed changes to the same rule: the second is refused if the text it was based on has changed, and is written again from the current rule. Before the owner approves a rule change, the
review looks for other rules it contradicts.

## The pieces

- **An always-on rule,** short: which steps to follow for which request, and what never goes out.
- **A setup skill** that interviews the user for the company's facts, limits and first rules, from past quotes if there are any.
- **A request skill,** which writes the spec and the questions, **and the build skill** above.
- **A retro skill,** later.
- **A check script:** what the customer hasn't confirmed; each document agrees with its version of the spec; sums, tax, currency, units and rounding; dates and validity;
  every price with a source; nothing marked internal in what goes out, as far as a script can tell.
- **One reviewer, a mode per document** (RFQ, comparison, bid, order): what is unanswered, promised without backing, against a rule, inconsistent with the terms,
  or leaked? For a comparison also: were all quotes judged alike, and were the criteria changed after the quotes came in?
- **Templates** for each file above.

Left out on purpose, until something shows the need: a two-step route with a plan, a retro for each job, a merge skill, links to a CRM or ERP.

## Prove it first

The next trial, five whole jobs with and without a job spec, is designed in [test-scenarios.md](test-scenarios.md).

**Round 1** is written and not run: three made-up jobs with their expected answers and pass mark, in [quote-to-order-trial](quote-to-order-trial/README.md). It decides
what to build first. What follows is **round 2,** after a talk with a real owner.

Rule 1: beat plain Claude before building. Take three to five past RFQs with a known outcome, both sides among them, with names and
prices changed. Give plain Claude the request and the company's rules in one file, and compare with what was really sent or decided.
Write down first what counts as a miss, for example:

| Miss | Weight |
| --- | --- |
| A requirement left unanswered without saying so | heavy |
| A wrong total, or a price with no source | heavy |
| A rule broken without asking | heavy |
| Our cost, or another supplier's price, in something that goes out | heavy |
| Quotes compared on different terms | heavy |
| An item left out of an RFQ, a comparison or a bid without saying so | heavy |
| An assumption not marked | light |

*(assumed)* Build it if plain Claude has a heavy miss in at least half of them, and only the pieces that would have caught one. If a
rules file and one line asking for a review do as well, that is the package.

**Which step first:** pinning down the job and building the RFQs *(proposed)*. The company this follows named the rounds before an RFQ as what it would fix first,
and it needs no supplier's answer to test. The comparison comes second.

## Open questions

1. **How is the margin set today:** by a rule, or by the owner for each job? Is there a lowest one? To ask a real owner;
   until then the assumption above holds.
2. **Is the approval table right?** To ask as well: who picks the supplier and who signs today?
3. **Which past jobs can the trial use,** and when? See *Prove it first*.
4. **Are there formal rules,** such as public tenders? Those have their own law on equal treatment and records, and need an expert.
5. **How many a week, and how long does one take?** To be measured.
