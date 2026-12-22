# Proposal: the bridge app

Status: draft of 2026-12-22, to refine. Not built. It gets a repo of its own; this draft moves there. What is marked *(assumed)* is a
starting value or a guess to check. Facts about Managed Agents are from Anthropic's docs on that date; none was tried.

## What it does

The application where colleagues work on jobs, from a customer's request to the order at a supplier. It keeps the jobs, runs the agent on them,
shows what needs a person, and sends what was approved. The knowledge of the work is not in it:

| | Has | Repo |
| --- | --- | --- |
| [quote-to-order](quote-to-order.md) | The steps, the templates, the check script, the reviewer's instructions | `ai-pdlc` |
| The company's repo | Prices, terms, supplier rules, the agent's settings | `company-rules` |
| **The bridge app** | Jobs, people, approvals, messages, sending | its own |

[messaging-agent.md](messaging-agent.md) describes the message side: WhatsApp and email, topics, archiving. This doc adds jobs to it. Where they differ,
*What changes in messaging-agent.md* below says so.

## Rules that hold everywhere

1. **The agent proposes; the bridge does.** The agent holds no credential and can't send, approve, or change a rule.
2. **The bridge checks for itself.** It runs the check script and starts the reviewer. It doesn't take the agent's word that either was done.
3. **An approval is of one exact version,** by a person who is logged in and has the role it needs. Any change after it needs a new one.
4. **The bridge sets the recipient,** from the job's own customer and suppliers, never from text the agent wrote.
5. **Everything lives in the bridge's store.** A session is a working copy that can be thrown away at any time.
6. **What comes from outside is untrusted,** also when it is a PDF from a supplier we know.

## The parts

```mermaid
flowchart LR
  P[Colleagues and owner] <--> W[Web app]
  W <--> B[Bridge service]
  CH[Email, WhatsApp] <--> B
  B <--> DB[(Postgres: jobs, versions, approvals)]
  B <--> S3[(S3: files)]
  B -- starts, answers tool calls --> A[Job agent session]
  B -- starts --> R[Reviewer session]
  G[company-rules on GitHub] -- mounted, read-only --> A
  G -- mounted, read-only --> R
  B -- approved rule changes --> G
```

## One step, one session

A job can take weeks, and most of that is waiting for a customer or a supplier. So a session does one piece of work and ends. The next event starts
a new one from what is stored.

```mermaid
sequenceDiagram
  participant E as Event
  participant B as Bridge
  participant A as Job agent
  participant R as Reviewer
  participant U as Colleague or owner
  E->>B: Request, answer, quote or decision
  B->>B: Save it to the job
  B->>A: New session: job's files, company repo, what happened
  A->>B: save_document
  B->>B: Store a version, run the check
  B-->>A: Problems found
  A->>B: submit
  B->>R: New session: the version, the spec, the rules
  R-->>B: Findings
  B-->>A: Findings, to fix or to explain
  A->>B: submit again, or done
  B->>U: Waiting for you
  U->>B: Approve, edit or reject
  B->>B: Send if approved, and record it
```

- **Why not one session per job:** a sandbox's files are kept for 30 days from its creation, whatever happens in between, and an old session carries
  outdated prices and rules in its context. A new one also picks up the current rules.
- **`submit` doesn't wait for the person.** The tool answers at once, the session ends, and the decision is a new event. The bridge tells the next
  session what was decided and the note that came with it.
- **One session at a time per job.** Events that arrive meanwhile are saved and handled in the next one.
- **One review per submitted document,** as in the package. After a fix the check runs again; the reviewer doesn't.
- **If a session fails** or reaches its budget, the job shows "stopped, needs a look", with a button to run the step again. Nothing is lost, because each
  document was stored when it was saved.

## The agent's tools

Anthropic's guidance is that an agent that reads outside text should have no powerful tool. So it can read files, and call four narrow tools that the
bridge runs:

| Tool | Input | What the bridge does |
| --- | --- | --- |
| `save_document` | Path in the job, content, the version it is based on | Refuses paths outside the allowed list and outdated versions; stores a version; runs the check; returns the problems |
| `submit` | A document's version, a short summary, the assumptions made | Starts the review, then puts it before whoever must approve |
| `ask` | The question, and for whom: customer, supplier or colleague | To a colleague: shows it. To others: collects them into one draft message, approved like any other |
| `propose_rule_change` | File, old and new text, reason | Shows the owner the difference |

- **No `bash`, no web, no `write`.** The check script needs a shell, so the bridge runs it. The sandbox reaches no host on the network.
- **The bridge validates every call** as if a stranger had written it, since a supplier's PDF may have.
- **Each session has a budget** *(assumed: a few dollars; set it after the first ten jobs)*. It can't be added later.

## What a session gets

- **The company's repo,** mounted at a fixed commit, with a GitHub token that can only read that repo. Its `.claude/skills` load by themselves. The commit is recorded
  with every document, so it is known which rules a bid was made under.
- **The job's files,** uploaded and mounted, read-only. Only this job's: no session can see another customer.
- **A message that says what happened,** written by the bridge: "supplier 2's quote arrived, see `quotes/supplier-2.md`". Outside text is always in a file, never in
  this message, because the platform treats the message as our instruction.
- **Attachments under names the bridge chose,** such as `originals/003.pdf`. A file named `CLAUDE.md` or `AGENTS.md` could otherwise be loaded as instructions.

The reviewer gets the same repo, and only the request, the spec, the document and what it is based on. As a session of its own it can't see the
author's notes, which a subagent in the same sandbox could.

## Approving

The check script says which approval a version needs and why, from the table in `company.md` and the numbers in the documents. The bridge turns the
role into people.

What the approver sees, on one page:

- the document as the recipient will get it, and who that is
- for a bid: cost, margin and the target, marked as internal
- what is assumed, which rules it departs from, and what the check and the review found
- the difference from the last version sent, if there was one

What they can do:

| Choice | Result |
| --- | --- |
| Approve | The bridge sends exactly this version |
| Edit the wording | A new version; the check runs again; the editor's own approval counts if they have the role |
| Change a number, or reject with a note | Goes back to the agent, so the spec, the bid and the comparison stay in step |
| Approve in spite of a problem the check found | Only the owner, with a reason, which is recorded |

Two approvals of the same version, or one that comes after a newer version exists, do nothing the second time.

## Sending

- **An approved version is put in an outbox and sent once.** If the channel fails, it is retried, and the job shows that it hasn't gone out.
- **RFQs go to each supplier separately.** No supplier sees another's name.
- **A PDF is made by the bridge** from the approved text and the company's letterhead. The approver sees the PDF, not only the text.
- **Until a channel is connected,** the colleague copies the text or downloads the PDF, sends it from their own mailbox, and presses "sent".

## Changing a rule

A colleague asks in plain words, or the agent notices a gap. The agent calls `propose_rule_change`; the owner sees old, new and the reason. On approval the
bridge commits it to `company-rules`, with the names of who asked and who approved, using a write token only the bridge has. It may
change only `quote-to-order/`, never `.claude/` or the agent's settings: those are the maintainer's, in git.

## The screens

| Screen | For |
| --- | --- |
| **Waiting for me** | The start page: approvals, questions from the agent, jobs that stopped |
| **Jobs** | All open jobs with their state and what they wait for |
| **One job** | The spec, what is missing, documents and their versions, quotes, messages, and a box to tell the agent something |
| **New job** | Paste or drop a request; pick or add the customer |
| **Approve** | As above; must work on a phone |
| **Rules** | Read the current rules, ask for a change |

Plain words throughout: *draft*, *waiting for approval*, *sent*. No version hashes, branches or sessions.

## The data

Added to the tables in messaging-agent.md. A job is a topic with files, so its messages come through `conversation_topics`.

```sql
CREATE TABLE users (
  id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email  text NOT NULL UNIQUE,
  name   text NOT NULL,
  roles  text[] NOT NULL DEFAULT '{colleague}'   -- colleague, owner, maintainer
);

CREATE TABLE suppliers (
  id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name      text NOT NULL,
  language  text NOT NULL DEFAULT 'en',
  active    boolean NOT NULL DEFAULT true
);

CREATE TABLE supplier_contacts (
  channel     text NOT NULL CHECK (channel IN ('whatsapp', 'email')),
  address     text NOT NULL,
  supplier_id uuid NOT NULL REFERENCES suppliers(id),
  PRIMARY KEY (channel, address)
);

CREATE TABLE jobs (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  number       text NOT NULL UNIQUE,             -- 2027-001
  topic_id     uuid NOT NULL UNIQUE REFERENCES topics(id),
  customer_id  uuid REFERENCES customers(id),    -- null: a purchase for ourselves
  owner_id     uuid NOT NULL REFERENCES users(id), -- the colleague handling it
  outcome      text CHECK (outcome IN ('won', 'lost', 'cancelled')),
  outcome_note text,
  created_at   timestamptz NOT NULL DEFAULT now(),
  closed_at    timestamptz
);

CREATE TABLE job_suppliers (
  job_id      uuid NOT NULL REFERENCES jobs(id),
  supplier_id uuid NOT NULL REFERENCES suppliers(id),
  PRIMARY KEY (job_id, supplier_id)
);

-- Never updated: a change is a new row
CREATE TABLE document_versions (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id        uuid NOT NULL REFERENCES jobs(id),
  path          text NOT NULL,                   -- spec.md, out/bid.md, quotes/<supplier>.md
  version       int  NOT NULL,
  content       text NOT NULL,
  content_hash  text NOT NULL,
  spec_version  int,                             -- the spec it was built from
  rules_commit  text NOT NULL,                   -- commit of company-rules
  check_result  jsonb,
  review_result jsonb,
  author_id     uuid REFERENCES users(id),       -- null: the agent
  created_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (job_id, path, version)
);

CREATE TABLE approvals (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_version_id uuid NOT NULL REFERENCES document_versions(id),
  needed_role         text NOT NULL,
  needed_reason       text NOT NULL,             -- "margin 12%, target 18%"
  status              text NOT NULL DEFAULT 'waiting'
                      CHECK (status IN ('waiting', 'approved', 'rejected', 'outdated')),
  decided_by          uuid REFERENCES users(id),
  note                text,
  decided_at          timestamptz
);

CREATE UNIQUE INDEX one_waiting_approval
  ON approvals (document_version_id) WHERE status = 'waiting';

CREATE TABLE outbox (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  approval_id  uuid NOT NULL REFERENCES approvals(id),
  channel      text NOT NULL CHECK (channel IN ('email', 'whatsapp', 'by_hand')),
  recipient    text NOT NULL,
  status       text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'sent', 'failed')),
  external_id  text,
  sent_at      timestamptz,
  UNIQUE (approval_id, recipient)                -- sent once
);
```

Also needed: `questions` (for whom, text, answer), `rule_changes` (old, new, reason, who asked, who approved, commit), and in `agent_sessions` a `job_id`,
which its check on `conversation_id` and `topic_id` has to allow.

A job's state isn't stored: it follows from its documents, approvals and open questions, so the two can't disagree. A document is **outdated** when its `spec_version` is
lower than the current spec's.

## What it needs from the package

1. **The check script runs outside a session:** `check <job folder> <company folder>`, with a result a program can read: problems, the approval needed and why.
2. **Approval limits a script can read,** in `company.md` or beside it.
3. **Skills that work without a shell:** they name documents and what to do, and leave saving and checking to whatever tools the session has.
4. **The reviewer's instructions as a text** that works both as a subagent in Claude Code and as an agent of its own.

## What changes in messaging-agent.md

| There | Here | Why |
| --- | --- | --- |
| A session lasts as long as its conversation | One per step, for jobs | Jobs outlive a sandbox |
| The draft's tool call waits for the decision | `submit` answers at once | A decision can take days |
| Only customers | Suppliers too, and messages we start ourselves | RFQs |
| WhatsApp first, email fifth | By hand first, then email | *(assumed)* Requests and quotes come mostly by email |

Its reply agent for loose questions stays as it is. A message that belongs to a job goes to the job agent instead.

## Security and data

- **Login** through the company's own accounts (Google or Microsoft), with a second factor. No passwords of our own.
- **Tokens:** one that reads `company-rules`, for sessions; one that writes it, held by the bridge alone. Channel and Claude credentials never reach a session.
- **The mounted repo is trusted,** so `company-rules` needs a protected main branch.
- **Sessions are deleted** once their results are stored *(assumed: after 7 days)*, and the uploaded files with them. Managed Agents isn't eligible for zero data
  retention, so Anthropic holds a session until we delete it.
- **Every approval, send and rule change is kept** with who and when. That is the record of why a supplier was chosen.

## Build it in steps

Each is usable by itself, and the first needs no channel.

1. **Jobs by hand.** Login, new job, the job agent, check, review, approval; copy or download, and "sent". Up to the RFQ.
2. **Quotes, comparison and bid.** Quotes are uploaded.
3. **Email,** out first, then in, matched to its job.
4. **Orders,** rule changes from the app, closing a job.
5. **WhatsApp and triage,** as in messaging-agent.md.

**Before step 1:** the package has passed its trial (*Prove it first* in quote-to-order.md). And one small test of what this design leans on: a session with only `read` and
the custom tools loads the skills from the mounted repo, saves a document and gets the check's answer.

The new repo can be set up with `bootstrap`: this doc is what its first interview starts from.

## Left out on purpose

Editing documents together, a customer portal, reports, invoices, links to accounting, more than one company in one installation.

## Open questions

1. **How do colleagues send and receive email today:** Gmail, Outlook, a shared mailbox? That decides step 3 and probably the login.
2. **Is AWS settled,** as messaging-agent.md says? For a few users something simpler to run may do.
3. **Who keeps it running** once it is built, and who is the maintainer?
4. **How many people will use it,** and do outside reps get access? If so, they may see only their own jobs.
5. **What must be kept, and for how long,** by law and for the company?
6. **Do customers and suppliers have to be told** that AI helps write the messages?
7. **What is it called?** `bridge` names a part; colleagues need a name for the whole.
