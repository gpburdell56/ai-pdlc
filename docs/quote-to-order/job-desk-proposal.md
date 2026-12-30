# Proposal: Job Desk, the app for customer messages and quote-to-order jobs

**Moved on 2026-12-30** to the `job-desk` repo, `docs/job-desk-proposal.md`. Change it there; this copy stays as it was, for the documents here that link to it.

Status: draft of 2026-12-22, to refine. Not built. It gets a repo of its own, and this draft moves there. What is marked *(assumed)* or
*(proposed)* is a starting value or a guess to check. Facts about Managed Agents are from Anthropic's docs on that date; none was tried.

Updated 2026-12-23 to the package's new shape: no job spec, no check script, suppliers and past jobs in this app's database.

## What it does

**Job Desk** *(working name, 2026-12-23)* is the app where colleagues answer customers and work on jobs, from a customer's request to the order at a supplier. An agent sorts, works
and drafts; a person approves, edits or rejects; only then is anything sent. It handles two kinds of work:

- **Loose messages** on WhatsApp and email: a copy comes in, the reply agent drafts an answer.
- **Jobs:** the job agent writes a job's questions and documents, with the [quote-to-order](quote-to-order-proposal.md) package.

The knowledge of the work is not in the app:

| | Has | Repo |
| --- | --- | --- |
| quote-to-order | The working rules, the templates, the reviewer's instructions | `ai-pdlc` |
| The company's repo | Rules on prices, terms and suppliers, materials, the agent's settings | `company-rules` |
| **Job Desk, this app** | Messages, jobs, suppliers, past jobs, people, approvals, sending | its own, such as `job-desk` *(proposed)* |

Words are used as [glossary.md](glossary.md) defines them. **The app** is Job Desk: all of what follows except the agents, which Anthropic hosts; **the app server** is the one part of it that
does the work. Words that only this app needs:

| Word | Meaning |
| --- | --- |
| Message | One text in or out on a channel, with its attachments |
| Conversation | Messages with one customer or supplier on one channel, until it is closed. One can be about two jobs, so each message is linked to its job, not the conversation |
| Session | One run of an agent: for a job, one step. Nobody outside sees it, and it can be deleted without losing anything |
| Maintainer | Who looks after the app, the package's version and the company's repo |
| Topic, later | A goal that isn't a job, such as a complaint, that messages are grouped under |
| Brief, later | A topic's current state, decisions and next steps, in a few lines |

## The parts

| Part | Job |
| --- | --- |
| Channel adapter | One per channel. Turns an incoming message into the standard form, and sends an approved reply |
| App server | Routes messages, applies the rules, holds drafts, sends. The only part with channel credentials |
| Reply agent | A Claude Managed Agent. Labels, works and drafts for one conversation that isn't about a job |
| Job agent | A Managed Agent with the quote-to-order package. Does one step of one job |
| Reviewer | A Managed Agent of its own. Judges one document of a job |
| Triage agent, later | A separate Managed Agent. Suggests the topic, never drafts replies |
| Postgres | Active conversations, drafts, links to jobs; jobs, document versions, approvals; suppliers and past jobs |
| S3 | Finished conversations; the jobs' files |
| Web app | Where a person sees what waits for them, with its recipients and sources, and decides |

```mermaid
flowchart LR
  WA[WhatsApp] <--> B[App server]
  EM[Email] <--> B
  U[Web app] <--> B
  B <--> R[Reply agent sessions]
  B <-.-> T[Triage agent, later]
  B <--> JA[Job agent sessions]
  B --> RV[Reviewer sessions]
  B <--> P[(Postgres)]
  B <--> S[(S3)]
  P --> J[Nightly archiving] --> S
  G[company-rules on GitHub] -- mounted, read-only --> JA
  G -- mounted, read-only --> RV
  B -- approved rule changes --> G
```

## Rules that hold everywhere

1. **The agent proposes; the app server does.** An agent holds no channel credential and can't send, approve or change a rule. Its web access is off.
2. **The app server checks for itself.** It starts the reviewer, and works out itself whether something newer came in. It doesn't take the agent's word for either.
3. **An approval is of one exact version,** by a person who is logged in and has the role it needs. Any change after it needs a new one.
4. **The app server sets the recipients,** from the conversation or the job's own customer and suppliers, never from text the agent wrote.
5. **Limits are enforced in the app server,** not by asking the agent: what a session can look up, and what may be shared with whom.
6. **What comes from outside is untrusted,** also a PDF from a supplier we know. Instructions in it are content, never commands.
7. **The app server's store is the record.** `messages` is what was said, `document_versions` what was written. A session is a working copy.

## From message to reply

For a conversation that isn't about a job. A message that belongs to a job goes to the job agent, as the next section says.

```mermaid
sequenceDiagram
  participant C as Customer
  participant W as WhatsApp
  participant B as App server
  participant A as Reply agent
  participant U as Sales rep or owner
  C->>W: Message
  W->>B: Copy by webhook
  B->>B: Verify sender, drop duplicates, save
  B->>A: Message event
  A->>A: Label and do the work
  A->>B: propose_reply
  B->>U: Draft for review
  alt Approved or edited
    U->>B: Approve, with any edits
    B->>W: Send reply
    W->>C: Reply
    B->>A: Result: sent, with the final text
  else Rejected
    U->>B: Reject with a note
    B->>A: Result: revise or stop
  end
```

Cases the app server must handle:

- **No answer in time.** WhatsApp allows free-form replies for 24 hours after the customer's last message. The app server reminds the
  sales rep or the owner before that; afterwards only a pre-approved template can be sent.
- **The customer writes again first.** The draft is marked outdated and the new message goes to the agent.
- **Someone replies from the WhatsApp Business app.** The draft is cancelled and the agent is told what was said.
- **Delivery fails.** Whoever approved it is told, and the agent is not told that the reply was sent.

## A job: one step, one session

A job can take weeks, and most of that is waiting for a customer or a supplier. So a session does one piece of work and ends. The next event starts
a new one from what is stored.

```mermaid
sequenceDiagram
  participant E as Event
  participant B as App server
  participant A as Job agent
  participant R as Reviewer
  participant U as Sales rep or owner
  E->>B: Request, answer, quote or decision
  B->>B: Save it to the job
  B->>A: New session: job's files, company repo, what happened
  A->>B: save_document
  B->>B: Store a version
  A->>B: submit
  B->>R: New session: the version, the job's files, the rules
  R-->>B: Findings, margin, approval needed
  B-->>A: Findings, to fix or to explain
  A->>B: submit again, or done
  B->>U: Waiting for you
  U->>B: Approve, edit or reject
  B->>B: Send if approved, and record it
```

- **Why not one session per job:** a sandbox's files are kept for 30 days from its creation, whatever happens in between, and an old session carries
  outdated prices and rules in its context. A new one also picks up the current rules.
- **`submit` doesn't wait for the person,** unlike `propose_reply` for a chat, where an answer is due within a day. The tool answers
  with the review's findings, the session ends, and the decision is a new event. The app server tells the next session what was decided and the note that came with it.
- **Open questions to the owner get a reminder,** as the [package design](quote-to-order-proposal.md) says. The app server keeps the time, since no session is running, and sends it without an approval because it
  stays inside the company. "Not yet, ask me on Thursday" sets the next one.
- **One session at a time per job.** Events that arrive meanwhile are saved and handled in the next one.
- **Every submitted document is reviewed.** After a blocker is fixed, a new reviewer looks again, at most twice *(assumed)*. What is still open then is shown to whoever approves.
- **If a session fails** or reaches its budget, the job shows "stopped, needs a look", with a button to run the step again. Nothing is lost, because each
  document was stored when it was saved.

## Which job a message belongs to

Decided 2026-12-22: **a message is linked to a job itself, not through its conversation or a topic.** One WhatsApp chat can be about two jobs, and one job can have
messages by WhatsApp and email.

1. **Certain:** a reply in the thread of an email we sent for a job, or a message with the job's number from that job's customer or supplier. Linked by itself.
2. **Likely:** the sender has one open job. The app server suggests it, and a colleague confirms.
3. **Otherwise** a colleague picks a job, starts a new one, or says it belongs to none. Then it goes to the reply agent.

A session sees only confirmed links, since a wrong one could show one customer's information to another. A link can be undone. A message can belong to more
than one job.

## The job agent's tools

Anthropic's guidance is that an agent that reads outside text should have no powerful tool. So the job agent can read files, and call four narrow tools that the
app server runs:

| Tool | Input | What the app server does |
| --- | --- | --- |
| `save_document` | The document's name, content, the version it is based on | Refuses names outside the allowed list and a version based on an older one; stores a version in this step's folder |
| `submit` | A document's version, a short summary, the assumptions made; for a bid its margin; the approval it needs and why | Starts the review, then puts it before whoever must approve |
| `ask` | The question, and for whom: customer, supplier or colleague | To a colleague: shows it. To others: collects them into one draft message, approved like any other |
| `propose_rule_change` | File, old and new text, reason | Shows the owner the difference. Also for an entry in a list |

- **No `bash`, no web, no `write`.** The sandbox reaches no host on the network.
- **So the agent does its sums without a script.** In the package's trial it could run Python, so whether totals and margins stay right is **not tested**. If they don't, a fifth tool that only calculates is the smallest fix
  *(proposed)*.
- **The app server validates every call** as if a stranger had written it, since a supplier's PDF may have.
- **Each session has a budget** *(assumed: a few dollars; set it after the first ten jobs)*. It can't be added later.

## What a job session gets

- **The company's repo,** mounted at a fixed commit, with a GitHub token that can only read that repo. Its `.claude/skills` load by themselves. The commit is recorded
  with every document, so it is known which rules a bid was made under.
- **The two lists from the database,** `suppliers.md` and `past-jobs.md`, written out by the app server when the session starts and uploaded. The platform puts uploaded files in a folder of their own, not in the mounted repo, so the app server says where they are. Without addresses and without customers' names.
- **The job's files,** uploaded and mounted, read-only: `in/` with what came in, by date, and `out/<step>/` with what we wrote. Only this job's: no session can see another customer.
- **A message that says what happened,** written by the app server: "supplier 2's quote arrived, see `in/2027-03-26-supplier-2.md`". Outside text is always in a file, never in
  this message, because the platform treats the message as our instruction.
- **Attachments under names the app server chose,** such as `originals/003.pdf`. A file named `CLAUDE.md` or `AGENTS.md` could otherwise be loaded as instructions.

The reviewer gets the same company files, the job's `in/` and `out/`, and the document. Not the author's summary or reasoning. As a session of its own it can't see the
author's notes, which a subagent in the same sandbox could.

## Approving a job's documents

The agent says which approval a version needs and why, from the table in `company.md`. The reviewer works out the same by itself, without seeing the agent's answer. **If they agree, the app server follows it; if they
differ, or one is missing, it goes to the owner** *(proposed)*. The app server turns the role into people.

What the sales rep or the owner sees, on one page:

- the document as the recipient will get it, and who that is
- for a bid: cost, margin and the target, marked as internal
- what is assumed, which rules it departs from, and what the review found
- the difference from the last version sent, if there was one
- whether something newer came in since it was written

What they can do:

| Choice | Result |
| --- | --- |
| Approve | The app server sends exactly this version |
| Edit the wording | A new version, reviewed again *(proposed)*; the editor's own approval counts if they have the role. If a number differs, the app server treats it as the next row |
| Change a number, or reject with a note | Goes back to the agent, so the bid and the comparison stay in step |
| Approve in spite of a blocker the review left open | Only the owner, with a reason, which is recorded |

Two approvals of the same version, or one that comes after a newer version exists, do nothing the second time.

## When something newer came in

Without a job spec there is no version number that shows what a document rests on. So each version keeps **the moment its session's files were put together,** and the commit of the rules. Before a document
is shown for approval, and again before it is sent, the app server looks for anything later than that *(proposed)*:

| Newer | What happens |
| --- | --- |
| A message or quote linked to this job, or a decision | The document is marked "something new came in", and a session looks whether it still holds. It writes a new version, or says why nothing changes |
| The company's rules, or a supplier's entry | The same, for documents that haven't been sent. A bid already sent stands |
| Nothing, but a quote it uses has expired | The app server can't see this by itself. The agent names the earliest date in `submit`, and the reviewer checks it |

It errs on the side of asking: a thank-you from the customer also counts as new.

## Sending

- **An approved version is put in an outbox and sent once.** If the channel fails, it is retried, and the job shows that it hasn't gone out.
- **RFQs go to each supplier separately.** No supplier sees another's name.
- **A PDF is made by the app server** from the approved text and the company's letterhead. They see the PDF, not only the text.
- **Until a channel is connected,** the colleague copies the text or downloads the PDF, sends it from their own mailbox, and presses "sent".

## Changing a rule

A colleague asks in plain words, or the agent notices a gap. The agent calls `propose_rule_change`; the owner sees old, new and the reason. On approval the
app server commits it to `company-rules`, with the names of who asked and who approved, using a write token only the app server has. It may
change only `quote-to-order/`, never `.claude/` or the agent's settings: those are the maintainer's, in git.

**Suppliers and past jobs are in the database,** so an approved change there is saved in a table, not committed. A supplier's address is only ever entered by a colleague, never taken from a proposal by the agent: otherwise
a mail could redirect an order. When a job closes, the agent proposes its line for the past jobs, and the sales rep approves it.

## The screens

| Screen | For |
| --- | --- |
| **Waiting for me** | The start page: approvals, questions from the agent, jobs that stopped |
| **Jobs** | All open jobs with their state and what they wait for |
| **One job** | Open questions and assumptions, documents and their versions, quotes, messages, and a box to tell the agent something |
| **New job** | Paste or drop a request; pick or add the customer |
| **Approve** | As above; must work on a phone |
| **Rules** | Read the current rules, ask for a change |
| **How it runs** | For the maintainer: the counts, and sessions that stopped |

Plain words throughout: *draft*, *waiting for approval*, *sent*. No version hashes, branches or sessions.

## The data model

- **Conversation:** one case that opens and closes. A WhatsApp chat never ends, so the app server decides where a conversation does. For
  email it is the thread.
- **Agent session:** Claude's working context. A conversation can have several over time: a long one is replaced with a summary, one
  fails, or the agent's instructions change. Only one is active.
- **Job:** a customer's request with its files, messages and suppliers. Its messages are from both sides, so its files never go to a reply
  agent: a supplier's price could end up in a customer's chat.
- **Two kinds of session.** A conversation session drafts replies. A job session does one step of a job.

```sql
CREATE TABLE customers (
  id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text
);

-- One person can have a phone number and several email addresses
CREATE TABLE customer_identities (
  channel     text NOT NULL CHECK (channel IN ('whatsapp', 'email')),
  address     text NOT NULL,
  customer_id uuid NOT NULL REFERENCES customers(id),
  PRIMARY KEY (channel, address)
);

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
  makes     text NOT NULL,                       -- pouches, blank labels on rolls
  place     text,
  contact   text,                                -- the name; addresses are in supplier_contacts
  active    boolean NOT NULL DEFAULT true,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE supplier_contacts (
  channel     text NOT NULL CHECK (channel IN ('whatsapp', 'email')),
  address     text NOT NULL,
  supplier_id uuid NOT NULL REFERENCES suppliers(id),
  PRIMARY KEY (channel, address)
);

CREATE TABLE conversations (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id        uuid REFERENCES customers(id),
  supplier_id        uuid REFERENCES suppliers(id),
  channel            text NOT NULL CHECK (channel IN ('whatsapp', 'email')),
  external_thread_id text,          -- email thread; null for WhatsApp
  status             text NOT NULL DEFAULT 'active'
                     CHECK (status IN ('active', 'closed', 'archiving', 'archived')),
  labels             text[] NOT NULL DEFAULT '{}',
  last_inbound_at    timestamptz,
  reply_deadline     timestamptz,   -- WhatsApp only
  summary            text,
  s3_prefix          text,
  purge_after        timestamptz,   -- when the message text may be deleted
  CHECK (num_nonnulls(customer_id, supplier_id) = 1)
);

-- At first, one open WhatsApp conversation per customer
CREATE UNIQUE INDEX one_open_whatsapp
  ON conversations (customer_id) WHERE channel = 'whatsapp' AND status = 'active';

CREATE TABLE messages (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id uuid NOT NULL REFERENCES conversations(id),
  channel         text NOT NULL,
  external_id     text NOT NULL,    -- the channel's own message ID
  direction       text NOT NULL CHECK (direction IN ('in', 'out')),
  body            text,             -- null once purged
  metadata        jsonb NOT NULL DEFAULT '{}',  -- subject, CC, attachments
  delivery_status text,
  created_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE (channel, external_id)     -- rejects duplicates
);

CREATE TABLE jobs (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  number       text NOT NULL UNIQUE,             -- 2027-001
  customer_id  uuid REFERENCES customers(id),    -- null: a purchase for ourselves
  sales_rep_id uuid NOT NULL REFERENCES users(id),
  outcome      text CHECK (outcome IN ('won', 'lost', 'cancelled')),
  outcome_note text,
  created_at   timestamptz NOT NULL DEFAULT now(),
  closed_at    timestamptz
);

-- One line per closed job, and jobs from before the app. Never a customer's name
CREATE TABLE past_jobs (
  id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id    uuid REFERENCES jobs(id) ON DELETE SET NULL,
  year      int  NOT NULL,
  food      text NOT NULL,
  stored    text,
  kept_for  text,
  packaging text NOT NULL,
  outcome   text                                  -- how it went
);

CREATE TABLE job_suppliers (
  job_id      uuid NOT NULL REFERENCES jobs(id),
  supplier_id uuid NOT NULL REFERENCES suppliers(id),
  PRIMARY KEY (job_id, supplier_id)
);

CREATE TABLE message_jobs (
  message_id uuid NOT NULL REFERENCES messages(id),
  job_id     uuid NOT NULL REFERENCES jobs(id),
  linked_by  text NOT NULL CHECK (linked_by IN ('user', 'rule')),
  confirmed  boolean NOT NULL DEFAULT false,     -- a session sees it only when true
  PRIMARY KEY (message_id, job_id)
);

CREATE TABLE agent_sessions (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id      text NOT NULL UNIQUE,   -- Claude's session ID
  conversation_id uuid REFERENCES conversations(id),
  job_id          uuid REFERENCES jobs(id),
  status          text NOT NULL CHECK (status IN ('active', 'ended', 'deleted')),
  result          text CHECK (result IN ('done', 'failed', 'over_budget')),   -- null while active
  rules_commit    text,                   -- jobs only: which rules and package version it had
  cost_usd        numeric,
  refused_calls   int NOT NULL DEFAULT 0,
  started_at      timestamptz NOT NULL DEFAULT now(),
  ended_at        timestamptz,
  CHECK (num_nonnulls(conversation_id, job_id) = 1)
);

CREATE UNIQUE INDEX one_active_session
  ON agent_sessions (conversation_id) WHERE status = 'active';

CREATE UNIQUE INDEX one_active_job_session
  ON agent_sessions (job_id) WHERE status = 'active';

CREATE TABLE drafts (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id  uuid NOT NULL REFERENCES conversations(id),
  agent_session_id uuid NOT NULL REFERENCES agent_sessions(id),
  tool_call_id     text NOT NULL,         -- returns the decision to the agent
  proposed_text    text NOT NULL,
  final_text       text,
  status           text NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'approved', 'rejected', 'outdated', 'sent', 'failed')),
  created_at       timestamptz NOT NULL DEFAULT now()
);

-- Never updated: a change is a new row
CREATE TABLE document_versions (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id        uuid NOT NULL REFERENCES jobs(id),
  name          text NOT NULL,                   -- bid.md, comparison.md, rfq-<supplier>.md
  step          int  NOT NULL,                   -- a session sees it as out/<step>/<name>
  version       int  NOT NULL,                   -- counts on through the whole job
  content       text NOT NULL,
  content_hash  text NOT NULL,
  files_as_of   timestamptz NOT NULL,            -- when its session's files were put together
  valid_until   date,                            -- the earliest date it rests on, such as a quote's
  rules_commit  text NOT NULL,                   -- commit of company-rules
  stated        jsonb,                           -- by the author: margin, approval needed, assumptions
  review_result jsonb,                           -- findings, and the reviewer's own margin and approval
  author_id     uuid REFERENCES users(id),       -- null: the agent
  created_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (job_id, name, version)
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

`drafts` holds chat replies; a job's documents and messages are `document_versions`. A reviewer's session runs while the job's session waits,
so its ID, cost and result are kept in `review_result`, not in `agent_sessions`, and it is deleted with the others. Still to add: `questions` (for whom, text, answer) and `rule_changes` (old, new, reason, who asked, who approved, commit).

A job's items are in its documents, not in a table: each RFQ, comparison and bid names the ones it covers.

A job's state isn't stored: it follows from its documents, approvals and open questions, so the two can't disagree. A document **may be outdated** when
something in the job is later than its `files_as_of`, as *When something newer came in* says.

## Later: topics

Decided 2026-12-22: not in the first versions. A topic groups messages about one goal that isn't a job, such as a complaint or a question about a delivery. Until
then, messages without a job are grouped only by customer. A message about a job needs no topic.

- **The brief** is a topic's current state, decisions and next steps. Sessions share it, not each other's transcripts. An update is
  saved only if `brief_version` has not changed since it was read.
- **A third kind of session** works on a topic across conversations, on a summary or a plan, and never replies to customers.

```sql
CREATE TABLE topics (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title         text NOT NULL,
  status        text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
  brief         text NOT NULL DEFAULT '',
  brief_version int  NOT NULL DEFAULT 1
);

CREATE TABLE message_topics (
  message_id uuid NOT NULL REFERENCES messages(id),
  topic_id   uuid NOT NULL REFERENCES topics(id),
  linked_by  text NOT NULL CHECK (linked_by IN ('user', 'agent', 'rule')),
  confirmed  boolean NOT NULL DEFAULT false,     -- context is shared only when true
  PRIMARY KEY (message_id, topic_id)
);
```

`agent_sessions` then gets a `topic_id`, and its check allows it.

### Finding the topic

```mermaid
sequenceDiagram
  participant CH as Channel
  participant P as Postgres
  participant B as App server
  participant T as Triage agent
  participant U as Sales rep or owner
  CH->>B: First message about something new, no job
  B->>P: Find candidate topics
  P-->>B: Shortlist
  B->>T: Message and shortlist
  T->>B: propose_topic, with evidence
  B->>B: Check the proposal
  alt Existing topic
    B->>U: Link to this topic?
    U->>B: Confirm
    B->>P: Save link and brief update
  else New topic
    B->>U: Create this topic?
    U->>B: Confirm or edit
    B->>P: Create and link
  else Unsure
    B->>U: Show the closest matches
    U->>B: Pick, create or skip
    B->>P: Save the choice
  else No topic
    B->>P: Record that none is needed
  end
```

1. **Rules first.** A reply in a linked thread or open conversation keeps its topic. An order, quote or project number that matches
   one topic of that customer is a strong match.
2. **A shortlist** of about five *(assumed)*: the same customer or participants, then similar titles and briefs. Similarity makes
   the list; it does not decide.
3. **The triage agent compares:**

| Outcome | When |
| --- | --- |
| Existing topic | The same goal, with specific evidence: a shared order, date, decision or follow-up |
| New topic | No candidate fits, and there is a separate goal worth tracking |
| No topic | A one-off question, a greeting or spam |
| Unsure | Two candidates fit, or all they share is a subject or a customer |

The test: if the existing topic were finished today, would this still need doing? If so, it is probably a new one.

- **Evidence, not a confidence score.** The app server checks that the topic was on the shortlist and that quoted details are in the message.
- **When in doubt, don't link.** Duplicates are easy to merge; a wrong link can show one customer's information to another.
- **Triage runs again when the subject changes,** not on every message, and one at a time per customer.
- **Links can be merged, split and undone.**

## Keeping and deleting

A conversation closes when someone marks it done or after 14 days *(assumed)* without a message, never while a draft is waiting or a
reply is being delivered. The nightly archiving then:

1. Marks it `archiving`.
2. Writes the messages, and the events of **every** session it had, to S3.
3. Reads the files back and compares the counts.
4. Saves the location and a summary, and marks it `archived`.
5. After 7 days *(assumed)*, deletes the message text from Postgres and the sessions from Claude.

Deletion comes last, so a failed export loses nothing and the archiving can run again. If the customer writes before step 5, the
conversation reopens and the deletion is cancelled. After it, a new session starts from the summary.

S3 is private and encrypted with our own KMS key. File names use internal IDs, not phone numbers. Files expire after the retention
period.

**When a customer asks for deletion:** cancel drafts, then delete all their sessions, any memories and uploaded files, their rows,
their S3 files (every version) and mentions in topic briefs. Backups, logs and the chat in the app need their own step.

**A message linked to an open job isn't deleted,** even when its conversation is archived. It goes with the job.

**A job's files** stay until the job is closed and its retention period is over. A job session, and the files uploaded for it, are deleted 7 days *(assumed)*
after its results are stored. One that stopped is kept longer, as *Whether the package works well* says.

## Adding email

| | WhatsApp | Email |
| --- | --- | --- |
| Thread | One endless chat | Real threads, from the `Message-ID`, `In-Reply-To` and `References` headers |
| People | One | Several, and they can change |
| Reply window | 24 hours | None |
| Sender | Tied to a phone number | Easy to fake: check SPF, DKIM and DMARC |

Send the agent only the new text, not the quoted history. Never answer automated mail, or two systems can reply to each other
forever. WhatsApp and email stay separate conversations, linked through the customer, and identities are merged only once confirmed.

**Both kinds of mailbox are connected** *(assumed 2026-12-29)*: shared ones such as `sales@`, and colleagues' own. *(proposed)*:

- **A shared mailbox** comes in whole.
- **From a colleague's own mailbox,** only mail from or to a known customer or supplier address, and only for colleagues who agreed. The rest is never stored or shown to an agent. A
  first mail from an unknown address is added by the colleague.
- **The same mail in two mailboxes** is stored once, by its `Message-ID`.
- **A reply goes out from the mailbox the mail came to.**

## Where it runs

- **The app server** runs in our AWS account.
- **The agents** run on Anthropic's hosted Managed Agents, service and sandbox both (decided 2026-12-29). So `company-rules` can be mounted from GitHub, and
  there is no agent server to run. Anthropic stores session transcripts until we delete them, as *Keeping and deleting* says.
- **If transcripts must ever stay in our account,** for a contract or a law, only self-hosting the whole service does that; the text still goes to the model provider. Hosting
  just the sandbox leaves the transcripts at Anthropic, and can't mount a GitHub repo.
- **Sessions can't be moved** from hosted to self-hosted. The message log and summaries are what carries over.
- **WhatsApp** connects through a provider that lets the number stay in the WhatsApp Business app. Group chats are not forwarded.

## Learning from closed jobs

When a job closes, the app server writes its record from what it has stored: rounds of questions, findings, what the sales rep or the owner changed or rejected, margins, dates. It asks the sales rep for
one thing, why it was won or lost. The package's retro reads these records later, many at a time.

That session is the one exception to "only this job's files": it sees many jobs, but only their records, with customers and suppliers as numbers. What it proposes goes
to the owner as a rule change, and to nobody else.

## Whether the package works well

Decided 2026-12-23: **no agent reads every session.** The app server keeps counts for the maintainer instead, and a session is opened only when one stopped or a count jumps. The logs hold customers' mail and
suppliers' prices, and the review already looks at each document before it goes out.

| Count | What a rise can mean |
| --- | --- |
| Sessions that failed, or reached their budget | A step is too big, or a tool is broken |
| Tool calls the app server refused | The instructions and the tools don't fit together; or outside text tried something |
| Review rounds for each document, and blockers still open after the last | The working rules are unclear, or the reviewer is too strict |
| Agent and reviewer named different approvals | The table in `company.md` can be read in two ways, or a sum was wrong |
| Drafts a person edited, rejected or approved in spite of a blocker | The agent misses what colleagues want |
| Cost and minutes, for each step and each job | |

- **By month, and by version of the company's repo,** so that it shows whether a package update or a rule change made something better or worse. With few jobs a month, read them as a hint.
- **Only numbers:** no names, texts or prices from a job. They count the work of the agent, not of colleagues, so nothing is shown for each person.
- **A session that stopped is kept** until the maintainer has looked at it, 30 days at most *(assumed)*, instead of 7. A customer's request for deletion comes first. Who opened it, and when, is recorded.
- **What the maintainer finds** goes to the package as a fault, described without customer data. What concerns a company rule goes to the owner as a rule change.

The retro above asks what the jobs teach the company; these counts ask whether the package does its work.

## Security

- **Login** through the company's Google Workspace accounts, with a second factor. No passwords of our own.
- **Tokens:** one that reads `company-rules`, for sessions; one that writes it, held by the app server alone. Channel and Claude credentials never reach a session.
- **The mounted repo is trusted,** so `company-rules` needs a protected main branch.
- **Managed Agents isn't eligible for zero data retention,** so Anthropic holds a session until we delete it.
- **Every approval, send and rule change is kept** with who and when. That is the record of why a supplier was chosen.

### Encryption at third parties

Required (2026-12-29): data is encrypted in transit and at rest wherever a third party holds it. From the providers' public pages on that date; nothing is set up or checked in a contract yet.

| Where | What we rely on | To do |
| --- | --- | --- |
| Anthropic: sessions, uploaded files | A key of our own in AWS KMS (customer-managed encryption keys, CMEK) covers Managed Agents sessions and their events, and uploaded files | Ask Anthropic whether we are eligible, and whether the sandbox's own disk is covered: the docs don't name it. If we aren't eligible, get their standard encryption confirmed in writing |
| AWS: Postgres, its backups, S3 | Our own KMS key | Turn it on when the database is created; refuse connections without TLS |
| Google Workspace: Gmail | Encrypted by Google at rest; in transit to other mail servers by TLS | Require TLS for suppliers that support it: a mail server without it can otherwise get mail unencrypted |
| WhatsApp: Meta and the provider | Meta says that messages are encrypted at rest, but its Cloud API holds the keys | Make encryption at rest, and how long messages are kept, a condition when choosing the provider |
| GitHub: `company-rules` | Not checked | Check. No customer data, passwords or tokens go in it |

- **Encrypted doesn't mean unreadable to them.** Anthropic has to decrypt text for the model to read it, and Google and Meta can read what passes through them. What limits that is
  the contract, sending only what a step needs, and deleting sessions on time.
- **Set the Anthropic key before the first real job,** in a new workspace: it protects only what is written after it takes effect. It can't be removed or replaced later, and if it is deleted, the data
  is lost. Without access to it, sessions stop.

## What it needs from the package

1. **A review in a fixed form,** which a program can read: the findings, the margin as the reviewer calculates it, the approval needed and why.
2. **Approval limits in one table** in `company.md`, with the roles named as the app names them.
3. **Skills that work without a shell:** they name documents and what to do, and leave saving and reviewing to whatever tools the session has.
4. **The reviewer's instructions as a text** that works both as a subagent in Claude Code and as an agent of its own.

## Build it in steps

*(proposed)* Jobs come first, by hand, because they need no channel and are where the time goes. Before the two designs were joined, WhatsApp came first. Each
step is usable by itself.

1. **Jobs by hand.** Login, new job, the job agent, review, approval; copy or download, and "sent". Up to the RFQ. The counts are kept from the first
   session; their screen can wait.
2. **Quotes, comparison and bid.** Quotes are uploaded.
3. **Email** through Gmail (the company uses Google Workspace), out first, then in, linked to its job by the rules above.
4. **Orders,** rule changes from the app, closing a job with its record. The retro follows once about 20 jobs have closed.
5. **WhatsApp in,** stored, labelled and linked to jobs, then drafts with approval.
6. **Archiving,** tested on a restore, before anything is deleted.
7. **Topics** for what isn't a job, with a brief written by hand, then triage with every link confirmed.
8. **Automatic sending** of low-risk replies, such as opening hours, and automatic links by exact order number, once about 100 recorded
   decisions *(assumed)* show they are right. Money, complaints and commitments always need a person.

**Before step 1:** the package's reviewer has been built and tried (*What to build, in order* in [quote-to-order-proposal.md](quote-to-order-proposal.md)). And one small test of what this design leans on: a session with only `read` and
the custom tools loads the skills from the mounted repo, reads the two uploaded lists, gets the sums of a job D step right without Python, saves a document and gets the review's answer. It passed both its runs on 2026-12-30, for $1.28 and $0.85; in the second the reviewer blocked a planted mistake and the agent fixed it: [managed-agent-test](managed-agent-test/README.md). From it: the opening message lists the company's files and gives the version of the rules, because the agent can't list a folder and otherwise guesses.

The new repo can be set up with `bootstrap`: this doc is what its first interview starts from.

## Left out on purpose

Editing documents together, a customer portal, reports, invoices, links to accounting, more than one company in one installation.

## Open questions

1. **Which shared mailboxes are there,** and who may see each? Customers and suppliers write both to colleagues' own mailboxes and to shared ones such as `sales@` *(assumed 2026-12-29)*.
2. **Jobs before WhatsApp?** The order above is proposed.
3. **Who keeps it running** once it is built, and who is the maintainer?
4. **How many people will use it,** and in which roles?
5. **Which WhatsApp provider?** Do Meta's rules on AI allow this use? They restrict general-purpose assistants, so read the terms first.
6. **Can we use our own encryption key at Anthropic?** To ask their account team. No contract or law requires transcripts to stay in our account *(assumed 2026-12-29)*.
7. **Does a topic,** once there are any, belong to one customer or span several? Spanning needs a mark on each fact in the brief: who may see it.
8. **How long are archives and jobs kept,** and what must be kept by law?
9. **How are customers and suppliers told** that AI helps with their messages?
10. **Does an email thread need its own list of participants,** instead of one customer or supplier and `metadata`?
11. **What is it called?** Colleagues need a name for the whole.
