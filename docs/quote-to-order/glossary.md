# Glossary for quote-to-order and Job Desk

Status: draft of 2026-12-22, simplified 2026-12-23. Only words that mean something special here, or are easy to mix up. Words that only the app needs are in
[job-desk-proposal.md](job-desk-proposal.md); the company's own words, such as names of materials, belong in its own `glossary.md`.

**Out of date since 2026-12-23:** the package has no job spec and no check script any more, and suppliers and past jobs are kept in the app's database ([quote-to-order-proposal.md](quote-to-order-proposal.md)). The entries for "Spec" and "Check", and the path of a job, still have to follow.

**The path of a job:** request → spec → RFQs → quotes → comparison → bid → customer order → supplier orders.

```mermaid
flowchart LR
  C[Customer] -- request --> J[Job, with its spec and items]
  J -- RFQs --> S[Suppliers]
  S -- quotes --> K[Comparison]
  K -- the owner chooses --> B[Bid]
  B --> C
  C -- customer order --> O[Supplier orders]
  O --> S
```

## The job

| Term | Meaning |
| --- | --- |
| **Request** | What the customer first sent, unchanged |
| **Job** | One request that is decided on as a whole, until it is won, lost or cancelled |
| **Item** | One product in a job, with its own requirements and quantity |
| **Spec** | The job's items, what each one must meet and who said so, and what was decided. All documents are built from it. Internal |
| **RFQ** | Our request to one supplier for a quote. What the customer sends us is a request |
| **Quote** | A supplier's price and terms, **to us** |
| **Comparison** | The quotes on the same basis, with the trade-offs but no pick; later the choice and its reason. Internal |
| **Bid** | Our price and terms, **to the customer** |
| **Customer order** | The customer's acceptance of a bid, in their own format. Their "PO" |
| **Supplier order** | Our order to a supplier. Our "PO" |

## People

| Term | Meaning |
| --- | --- |
| **Sales rep** | The colleague responsible for a job, one for each job. Can be the owner |
| **Owner** | The person who runs the company. Decides what a sales rep can't. Never used for who has a job |
| **Supplier** | Who makes or sells us the goods, factories and printers included |

## Control

| Term | Meaning |
| --- | --- |
| **Check** | A script looks at what can be calculated: totals, missing fields, agreement with the spec |
| **Review** | A second agent looks at what needs judgement |
| **Approval** | The sales rep or the owner says yes to one exact version of a document. A sent version never changes: a change is a new version |

## System

| Term | Meaning |
| --- | --- |
| **Job Desk** | The app where colleagues work, "the app" for short. A working name. It starts the agent, passes files in and drafts out, runs the check, collects approvals and sends |
| **AI agent** | "The agent" for short. Claude, working on one step of a job with the package's instructions. It drafts and asks; it never sends or approves. It runs outside the app |

## Choices behind these words

- **One request is one job, with one or more items** (decided 2026-12-22). A box and its insert are two items of one job when the customer decides on them together. Each item can go
  to a different supplier.
- **"Can you beat this?" stays in the same job** *(proposed)*: a new version of the spec or the bid, not a new job.
- **A repeat order is a new job** *(proposed)*, whose spec starts as a copy. Prices are asked again.
- **A job has at most one customer order** *(proposed)*. An order for part of it is recorded as what was won.
- **An RFQ goes to one supplier,** and a supplier can answer more than once. Each new price is a new version of their quote, tied to the spec version it is for.
- **"Approver" isn't a role** (decided 2026-12-23). The sales rep and the owner aren't combined, so questions and RFQs don't wait for the owner.
- **"Sales rep", not "handler"** (decided 2026-12-23): it is the company's own word.
- **"Job Desk"** (working name, 2026-12-23), not "bridge" or "agentic app": the agent doesn't run inside it. If the company says something else for "job", the name follows. In the app's own design, the part that does the work is the "app server".
- **"AI agent", not just "agent"** (decided 2026-12-23), wherever a reader meets it first: in this trade an agent is often a person, such as a sourcing agent.
- **The agent is between everyone** (assumed 2026-12-23): all communication between customers, suppliers and the company goes through it, and a person approves what goes out.
- **No outside reps** (assumed 2026-12-23): requests come from customers, directly or through one of our sales reps. To check with a real owner.

## To check with someone who does this work

1. How often does one request have several items, and do they go to different suppliers?
2. What do they call a job today: job, project, order, inquiry? The app should use their word.
3. How often is a job a repeat, and is the old price reused?
