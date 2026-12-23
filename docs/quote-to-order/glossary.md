# Glossary and domain model for quote-to-order and its app

Status: draft of 2026-12-22, to refine. [quote-to-order.md](quote-to-order.md) and [messaging-agent.md](messaging-agent.md) use these words as defined here. Once built,
the business terms go with the package and the app's terms with the app; the company's own words, such as names of materials, belong in its own `glossary.md`.

## The model

```mermaid
erDiagram
  CUSTOMER ||--o{ JOB : "asks for"
  JOB ||--|| SPEC : "is described by"
  SPEC ||--|{ ITEM : lists
  ITEM ||--|{ REQUIREMENT : has
  JOB ||--o{ RFQ : "sends out"
  SUPPLIER ||--o{ RFQ : receives
  RFQ ||--o{ QUOTE : "is answered by"
  JOB ||--o{ COMPARISON : has
  COMPARISON }o--|{ QUOTE : weighs
  JOB ||--o{ BID : "offers the customer"
  JOB ||--o| CUSTOMER_ORDER : "is won by"
  JOB ||--o{ SUPPLIER_ORDER : "is placed with"
  SUPPLIER ||--o{ SUPPLIER_ORDER : receives
  JOB }o--o{ MESSAGE : "is discussed in"
  CONVERSATION ||--|{ MESSAGE : contains
  JOB ||--o{ SESSION : "is worked on in"
```

**The path of a job:** request → spec → RFQs → quotes → comparison → bid → customer order → supplier orders → closed.

Four pairs that are easy to mix up:

| | | The difference |
| --- | --- | --- |
| **Quote** | **Bid** | A quote comes in, from a supplier to us. A bid goes out, from us to the customer |
| **Job** | **Conversation** | A job is work, a conversation is a channel. One chat can be about two jobs, so each message is linked to its job, not the whole conversation |
| **Conversation** | **Session** | A conversation is between people. A session is Claude at work, and nobody outside sees it |
| **Check** | **Review** | A script checks what can be calculated. An agent reviews what needs judgement. Neither is an approval: only a person approves |

## Terms

Types: **domain term**, **actor**, **component**. *Where* says who needs the word: the package, the app or both.

| Term | Type | Definition | Where |
| --- | --- | --- | --- |
| Approval | domain term | A person's yes to one exact version of a document, with their name and the date | both |
| Bid | domain term | What we offer the customer: price and terms for the items in the spec. Not "quote" or "offer" | both |
| Bridge | component | The app's service: routes messages, runs agents, checks, sends. Colleagues never see the word | app |
| Brief | domain term | Later: a topic's current state, decisions and next steps, in a few lines | app |
| Build | domain term | Writing one document from the current spec, then check, review and approval | both |
| Check | domain term | The script's result on a document: totals, missing fields, agreement with the spec, the approval needed | both |
| Colleague | actor | Anyone at the company who uses the app | both |
| Comparison | domain term | The quotes for one spec version on the same basis, with the trade-offs but no pick, and later the choice and its reason. Internal | both |
| Conversation | domain term | Messages with one customer or supplier on one channel, from first message until it is closed. An email thread is one | app |
| Customer | actor | Who asks us for something and pays for it | both |
| Customer order | domain term | The customer's acceptance of a bid, in their own format. Their "PO" | both |
| Document | domain term | Something written for a job: spec, RFQ, comparison, bid, supplier order, message. A quote is stored as one | both |
| Item | domain term | One product in a spec, with its own requirements and quantity | both |
| Job | domain term | One request from a customer that is decided on as a whole, from the request until it is won, lost or cancelled and closed | both |
| Maintainer | actor | Who looks after the app, the package's version and the company's repo | app |
| Message | domain term | One text in or out on a channel, with its attachments | app |
| Owner | actor | The person who runs the company, and approves what a sales rep can't. Only this meaning | both |
| Quote | domain term | A supplier's answer to an RFQ: price and terms. Not "offer" | both |
| Request | domain term | What the customer first sent, unchanged | both |
| Requirement | domain term | One thing an item must meet (R1, R2…), with where the customer said it | both |
| Record | domain term | What is kept of a closed job to learn from: rounds, findings, corrections, margins, outcome and reason | both |
| Retro | domain term | A look at the records of many closed jobs, which proposes changes to rules | both |
| Review | domain term | The reviewer agent's findings on a document, once per submitted document | both |
| RFQ | domain term | Our request to one supplier for a quote. What the customer sends us is a request, not an RFQ | both |
| Rule | domain term | A company rule on prices, terms or suppliers, with an id and its reason | both |
| Sales rep | actor | The colleague responsible for a job, one for each job. Can be the owner. Not its "owner" | both |
| Session | domain term | One run of an agent. For a job: one step. Ends, and can be deleted without losing anything | app |
| Spec | domain term | The job's items, requirements and decisions: the source its documents are built from. Internal | both |
| Supplier | actor | Who makes or sells us the goods. Not "factory" or "vendor" | both |
| Supplier order | domain term | Our order to a supplier. Our "PO" | both |
| Topic | domain term | Later: a goal that isn't a job, such as a complaint, that messages are grouped under | app |
| Version | domain term | One saved state of a document. Never changed: a change is the next version. Not "revision" | both |

"Order" alone isn't used: it is a customer order or a supplier order.

## Choices in this model

- **One request is one job, with one or more items** (decided 2026-12-22). A box and its insert are two items of one job when the customer decides on them together. Each item can go
  to a different supplier.
- **"Can you beat this?" stays in the same job** *(proposed)*: a new version of the spec or the bid, not a new job.
- **A repeat order is a new job** *(proposed)*, whose spec starts as a copy. Prices are asked again.
- **A job has at most one customer order** *(proposed)*. An order for part of it is recorded as what was won.
- **An RFQ goes to one supplier.** Three suppliers asked are three RFQs, each with its own version and send date.
- **A supplier can answer more than once.** Each new price is a new version of their quote, tied to the spec version it is for.
- **"Approver" isn't a role** (decided 2026-12-23): it is the sales rep or the owner, depending on the document. The two aren't combined, so questions and RFQs don't wait for the owner.
- **"Sales rep", not "handler"** (decided 2026-12-23): it is the company's own word.
- **No outside reps** (assumed 2026-12-23): requests come from customers, directly or through one of our sales reps. To check with a real owner.

## To check with someone who does this work

1. How often does one request have several items, and do they go to different suppliers?
2. What do they call a job today: job, project, order, inquiry? The app should use their word.
3. How often is a job a repeat, and is the old price reused?
