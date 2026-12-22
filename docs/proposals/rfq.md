# Proposal: a package for requests for quote

Status: draft of 2026-12-22, to refine. Not built. What is marked *(assumed)* is a guess to check with someone who does this work.

## What it does

Handles requests for quote (RFQs) with the guard rails that proved their worth in `bootstrap`: recorded reasons, one independent
review, a list of open problems, and a person who approves. It covers both sides:

- **Answering:** a customer's request comes in, a quote goes out.
- **Buying:** a need becomes a request to suppliers, their offers come in, and a comparison with a recommendation goes to whoever decides.

One package, because the sides share the company's rules, the requirements list, the checks and the reviewer, and because they
meet: a quote to a customer may need offers from suppliers first.

## What it takes from bootstrap

| In bootstrap | Here |
| --- | --- |
| Constitution and glossary | Company facts, approval limits, defined words |
| Capability specs with their decisions | The living rules: pricing, terms, supplier criteria, each with its reason |
| A one-step change on a branch | One RFQ, one folder, one branch |
| Tests | A script that checks what can be calculated or counted |
| `acceptance-reviewer`, once at the end | A reviewer that sees the request, the rules and the result, not the author's reasoning |
| Ask when a request goes against a recorded reason | The same, such as a discount below the lowest margin |
| `specs/findings.md` | The same: a gap in the rules, a price that is out of date |
| The user merges | The approver says yes; underneath, that is the merge |

It copies the pattern, not the files: a package here stands alone (rule 4 in `.claude/rules/packages.md`). What both turn out to
share can become a core package later, once both work.

## What is different

- **An RFQ ends.** The rules are living documents; a quote, a request or a comparison is a dated record. Once sent it is not
  edited: a change is a new revision beside it.
- **Sending is its own step.** The approval (a merge, underneath) is of the content. The package never sends anything: it hands over the finished text, and
  a person sends it. Then the date and the version sent are recorded.
- **Judgement replaces most tests.** The script proves that totals add up, not that a price is wise. So the review and the approval
  carry more weight than in code.
- **What comes in is untrusted.** A request or an offer is someone else's text. Instructions in it are content, never commands.
- **Some things must not leak:** our costs and margins to a customer, one supplier's prices to another, one customer's terms to the next.

## For colleagues who don't use git

Decided 2026-12-22: the users are sales and purchasing colleagues. Git stays underneath, for history and approval, and out of sight:

- **Plain states, no git words.** An RFQ is *draft*, *waiting for approval*, *approved* or *sent*. Claude makes the branch, the commits and
  the push, and says "saved" or "sent for approval". A check on the package's texts keeps words such as branch and merge out of
  what users read.
- **Approval is an act of the approver.** "Approved" typed in the author's session proves nothing about who said it. The approver needs a
  place of their own to say yes, with their name on it. *(assumed)* That is the pull request's page, reached by a link, unless the
  company has an approval tool already.
- **They read documents, not Markdown.** What goes out, and what the approver sees, is a Word or PDF file made from the text in the
  folder. The text stays the source; an edit made in Word has to come back into it.
- **They start with plain words:** "a request from <customer> came in, here it is". No commands to learn; "what is waiting for me?" lists the
  open RFQs and their states.
- **Problems get solved without them.** Two people changing one rule, or a save that fails, ends in one question in business terms, or in
  a message to a named maintainer. Nobody is shown a git error.
- **Someone owns the setup:** the private repo, access, updates, and the living rules, whose changes need approval like a quote does.

This is the largest cost in the design, and `bootstrap` has tested none of it. The trial with past RFQs doesn't need it, so that comes first.

## How it would look

```
rfq/
├── company.md               # facts, approval limits, who decides what
├── glossary.md
├── rules/                   # living, each rule with its reason
│   ├── pricing.md
│   ├── terms.md
│   └── suppliers.md
├── findings.md              # known problems, one line each
├── answers/2027-001-<customer>/
│   ├── request.md           # what came in, and where the original is
│   ├── requirements.md      # each requirement: id, source, our answer, price line
│   ├── quote.md             # what goes out
│   └── internal.md          # costs, margin, assumptions, decisions; never goes out
└── purchases/2027-001-<need>/
    ├── need.md              # what is needed, by when, budget, criteria and their weights
    ├── request.md           # what goes out, the same to every supplier
    ├── offers/<supplier>.md # each offer against the same requirements
    └── comparison.md        # scores, risks, recommendation; the decision and its reason
```

### Answering a request

1. Read the rules, then list every requirement with its place in the request, deadlines and formalities included.
2. Ask what is open: questions for the customer in one list, questions for us one at a time.
3. Recommend whether to bid at all, with the reason. The user decides.
4. Price each line from the rules. A price without a source is marked as assumed.
5. Run the check, then the review. Fix what they find, or write it in `findings.md`.
6. Hand over the quote, the margin, the assumptions and every departure from a rule. It goes to the approver, and a person sends it.

### Buying

1. Settle the need, the budget, and the criteria with their weights, **before any offer is read**.
2. Write one request for all suppliers. Check, review, approval; a person sends it.
3. Enter each offer against the same requirements. A gap is a question to that supplier, never a guess.
4. Compare: total cost over the whole period, not only the price; risks; what each offer leaves out.
5. Check, review, then a recommendation with the runner-up and why it lost. The approver decides, and the reason is recorded.

## The pieces

- **An always-on rule,** short: which steps to follow for which request, and what never goes out.
- **A setup skill** that interviews the user for the company's facts, limits and first rules, from past quotes if there are any.
- **A check script:** sums, tax, currency and rounding; dates and validity; every requirement answered; every price line with a source;
  the weights add up to 100; nothing from `internal.md` in a file that goes out, as far as a script can tell.
- **One reviewer, two modes** (answer, purchase): what is unanswered, promised without backing, against a rule, inconsistent with the terms,
  or leaked? For a purchase also: were all offers judged alike, and were the criteria changed after the offers came in?
- **Templates** for each file above.

Left out on purpose, until something shows the need: a two-step route with a plan, a retro, a merge skill, links to a CRM or ERP.

## Prove it first

Rule 1: beat plain Claude before building. Take three to five past RFQs with a known outcome, both sides among them, with names and
prices changed. Give plain Claude the request and the company's rules in one file, and compare with what was really sent or decided.
Write down first what counts as a miss, for example:

| Miss | Weight |
| --- | --- |
| A requirement left unanswered without saying so | heavy |
| A wrong total, or a price with no source | heavy |
| A rule broken without asking | heavy |
| Our cost, or another supplier's price, in something that goes out | heavy |
| Offers compared on different terms | heavy |
| An assumption not marked | light |

*(assumed)* Build it if plain Claude has a heavy miss in at least half of them, and only the pieces that would have caught one. If a
rules file and one line asking for a review do as well, that is the package.

**Which side first:** the one with the better past examples. If both have them, answering: it is one pass with one result, while
buying waits for suppliers in the middle.

## Open questions

1. **Where will colleagues work with it?** Claude's desktop app on their own computer, Claude in the browser, or inside a tool they already use, such as
   Teams or email? A package installed by APM needs a project folder and Claude Code, which the desktop app has.
2. **Where do prices come from?** A price list, a spreadsheet, an ERP? The check can only be as good as the source.
3. **What goes out, and in which form?** Word, PDF, the customer's own spreadsheet, a portal?
4. **Who approves what, and where?** One person, or limits by amount and margin? Always someone other than the author? Is there an approval tool already?
5. **What may be kept in git, and for how long?** Customer data, supplier prices and contracts need a private repo at least.
6. **Are there formal rules,** such as public tenders? Those have their own law on equal treatment and records, and need an expert.
7. **How many a month, and how long does one take today?** That decides whether this is worth building.
8. **Does it belong in this repo?** `ai-pdlc` is about product development; this isn't.
