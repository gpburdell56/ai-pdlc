# Proposal: an agent that helps answer WhatsApp and email

Status: draft of 2026-12-22, to refine. Not built. What is marked *(assumed)* is a starting value or a guess to check.

## What it does

Receives a copy of each message sent to the WhatsApp Business number, sorts it, does the work it asks for and drafts a reply. A
person approves, edits or rejects the draft, and only then is it sent. Email follows later through the same design. Related chats
and threads are grouped under one topic, such as a project or an order.

## The parts

| Part | Job |
| --- | --- |
| Channel adapter | One per channel. Turns an incoming message into the standard form, and sends an approved reply |
| Bridge | Routes messages, applies the rules, holds drafts, sends. The only part with channel credentials |
| Reply agent | A Claude Managed Agent. Labels, works and drafts for one conversation |
| Triage agent | A separate Managed Agent. Suggests the topic, never drafts replies |
| Postgres | Active conversations, drafts, topics and links |
| S3 | Finished conversations |
| Approval screen | Where a person sees a draft, its recipients and its sources, and decides |

```mermaid
flowchart LR
  WA[WhatsApp] <--> B[Bridge]
  EM[Email, later] <-.-> B
  B <--> R[Reply agent sessions]
  B <--> T[Triage agent]
  B <--> U[Approval screen]
  B <--> P[(Postgres)]
  P --> J[Nightly archive job]
  R -- session events --> J
  J --> S[(S3)]
```

## Rules that hold everywhere

- **The agent never sends.** It calls `propose_reply`, a custom tool that the bridge runs. The bridge sends after approval.
- **The bridge sets the recipients,** not the agent.
- **What comes in is untrusted.** Instructions in a message are content, never commands. The agent's web access is off.
- **Limits are enforced in the bridge,** not by asking the agent: what a session can look up, and what may be shared with whom.
- **`messages` is the record of what was said.** The agent session is a working copy, and also holds tool calls and rejected drafts.

## From message to reply

```mermaid
sequenceDiagram
  participant C as Customer
  participant W as WhatsApp
  participant B as Bridge
  participant A as Reply agent
  participant U as Approver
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

Cases the bridge must handle:

- **No answer in time.** WhatsApp allows free-form replies for 24 hours after the customer's last message. The bridge reminds the
  approver before that; afterwards only a pre-approved template can be sent.
- **The customer writes again first.** The draft is marked outdated and the new message goes to the agent.
- **Someone replies from the WhatsApp Business app.** The draft is cancelled and the agent is told what was said.
- **Delivery fails.** The approver is told, and the agent is not told that the reply was sent.

## The data model

- **Conversation:** one case that opens and closes. A WhatsApp chat never ends, so the bridge decides where a conversation does. For
  email it is the thread.
- **Agent session:** Claude's working context. A conversation can have several over time: a long one is replaced with a summary, one
  fails, or the agent's instructions change. Only one is active.
- **Topic:** a project, order or other goal. Topics and conversations are many-to-many.
- **Two kinds of session.** A conversation session drafts replies. A topic session works across conversations, on a summary or a
  plan, and never replies to customers.
- **The brief** is a topic's current state, decisions and next steps. Sessions share it, not each other's transcripts. An update is
  saved only if `brief_version` has not changed since it was read.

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

CREATE TABLE conversations (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id        uuid NOT NULL REFERENCES customers(id),
  channel            text NOT NULL CHECK (channel IN ('whatsapp', 'email')),
  external_thread_id text,          -- email thread; null for WhatsApp
  status             text NOT NULL DEFAULT 'active'
                     CHECK (status IN ('active', 'closed', 'archiving', 'archived')),
  labels             text[] NOT NULL DEFAULT '{}',
  last_inbound_at    timestamptz,
  reply_deadline     timestamptz,   -- WhatsApp only
  summary            text,
  s3_prefix          text,
  purge_after        timestamptz    -- when the message text may be deleted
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

CREATE TABLE topics (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title         text NOT NULL,
  status        text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
  brief         text NOT NULL DEFAULT '',
  brief_version int  NOT NULL DEFAULT 1
);

CREATE TABLE conversation_topics (
  conversation_id uuid NOT NULL REFERENCES conversations(id),
  topic_id        uuid NOT NULL REFERENCES topics(id),
  linked_by       text NOT NULL CHECK (linked_by IN ('user', 'agent', 'rule')),
  confirmed       boolean NOT NULL DEFAULT false,  -- context is shared only when true
  PRIMARY KEY (conversation_id, topic_id)
);

CREATE TABLE agent_sessions (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id      text NOT NULL UNIQUE,   -- Claude's session ID
  conversation_id uuid REFERENCES conversations(id),
  topic_id        uuid REFERENCES topics(id),
  status          text NOT NULL CHECK (status IN ('active', 'ended', 'deleted')),
  started_at      timestamptz NOT NULL DEFAULT now(),
  ended_at        timestamptz,
  CHECK (num_nonnulls(conversation_id, topic_id) = 1)
);

CREATE UNIQUE INDEX one_active_session
  ON agent_sessions (conversation_id) WHERE status = 'active';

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
```

## Finding the topic

```mermaid
sequenceDiagram
  participant CH as Channel
  participant P as Postgres
  participant B as Bridge
  participant T as Triage agent
  participant U as Approver
  CH->>B: First message of a conversation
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

- **Evidence, not a confidence score.** The bridge checks that the topic was on the shortlist and that quoted details are in the message.
- **When in doubt, don't link.** Duplicates are easy to merge; a wrong link can show one customer's information to another.
- **Triage runs again when the subject changes,** not on every message, and one at a time per customer.
- **Links can be merged, split and undone.**

## Keeping and deleting

A conversation closes when someone marks it done or after 14 days *(assumed)* without a message, never while a draft is waiting or a
reply is being delivered. The nightly job then:

1. Marks it `archiving`.
2. Writes the messages, and the events of **every** session it had, to S3.
3. Reads the files back and compares the counts.
4. Saves the location and a summary, and marks it `archived`.
5. After 7 days *(assumed)*, deletes the message text from Postgres and the sessions from Claude.

Deletion comes last, so a failed export loses nothing and the job can run again. If the customer writes before step 5, the
conversation reopens and the deletion is cancelled. After it, a new session starts from the summary.

S3 is private and encrypted with our own KMS key. File names use internal IDs, not phone numbers. Files expire after the retention
period.

**When a customer asks for deletion:** cancel drafts, then delete all their sessions, any memories and uploaded files, their rows,
their S3 files (every version) and mentions in topic briefs. Backups, logs and the chat in the app need their own step.

## Adding email

| | WhatsApp | Email |
| --- | --- | --- |
| Thread | One endless chat | Real threads, from the `Message-ID`, `In-Reply-To` and `References` headers |
| People | One | Several, and they can change |
| Reply window | 24 hours | None |
| Sender | Tied to a phone number | Easy to fake: check SPF, DKIM and DMARC |

Send the agent only the new text, not the quoted history. Never answer automated mail, or two systems can reply to each other
forever. WhatsApp and email stay separate conversations, linked through the customer, and identities are merged only once confirmed.

## Where it runs

- **The bridge** runs in our AWS account.
- **The agent** can start on Anthropic's hosted Managed Agents and move to self-hosted later *(assumed)*. While hosted, Anthropic stores
  session transcripts until we delete them. Self-hosted keeps them in our own Postgres; the text still goes to the model provider.
- **Sessions can't be moved** between the two. The message log and summaries are what carries over.
- **WhatsApp** connects through a provider that lets the number stay in the WhatsApp Business app. Group chats are not forwarded.

## Build it in steps

1. WhatsApp in, stored and labelled. Nothing is drafted.
2. Drafts with approval.
3. The archive job, tested on a restore, before anything is deleted.
4. Topics with a brief written by hand, then triage with every link confirmed.
5. Email.
6. Automatic sending of low-risk replies, such as opening hours, and automatic links by exact order number, once about 100
   recorded decisions *(assumed)* show they are right. Money, complaints and commitments always need a person.

## Open questions

- Which WhatsApp provider? Do Meta's rules on AI allow this use? They restrict general-purpose assistants, so read the terms first.
- Where do people approve: a web page, Slack or email? How many approvers?
- What does "work on it" include: bookings, quotes, orders, or answers only?
- Must transcripts stay in our account from day one? Then self-host from the start.
- Does a topic belong to one customer, or span several? Spanning needs a mark on each fact in the brief: who may see it.
- How long are archives kept, and what must be kept by law?
- How are customers told that AI helps with their messages?
- Does an email thread need its own list of participants, instead of one customer and `metadata`?
