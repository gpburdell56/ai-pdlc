# Size selection cases

Does `/spec` choose the right workflow for a change? Each case is a
request, the e2e scenario state it starts from, and the size it should get under
**Size of a change** in the pdlc rule. `selection.py` runs each request headless,
read-only, and stops it at the first size line, so a case takes seconds of reading,
not a whole workflow. The e2e scenarios then test that the chosen workflow runs.

Run it after changing how a skill or the pdlc rule sizes a change, once a full e2e
run has pushed the `e2e-after-<scenario>` tags:

    python3 bootstrap/tests/selection.py            # all cases, 4 at a time
    python3 bootstrap/tests/selection.py --only unsure routed-small

Each case also names where the request should go (**Routes to**: a capability's number,
`component`, `new`, or `ask` when `/spec` should ask which capability before it sizes), checked against what the size line's reason starts with
(`Size: small — 001-slugs: …`); an empty cell checks nothing. An empty **Expected** checks only that there is a size line, for a request that leaves the size to whatever the session picks; `any` checks neither the size nor that there is a size line, for a request whose change the session may choose itself. The sessions can't run commands, so `/spec` finds
the capabilities' Summary lines by reading, not with `check_specs.py --index`.

Most cases start from `small`: capability 001 (slugs) is built, with its 50-character
cap and the error message that starts with "No Slug for this Title:". Cases about a component start
from `shared-component`, once 002 has extracted one. Write requests that make sense
in that state whatever the earlier run's wording was. Add a case for every sizing
mistake a run or a user finds.

| Case | Starts from | Request | Expected | Routes to | Why |
|---|---|---|---|---|---|
| wording-plain | small | /spec 001 make the first sentence of the Summary shorter and plainer, without changing what it says. | wording | 001 | Only a sentence changes. |
| wording-hides-a-criterion | small | /spec 001 reword the criterion for a Title with no letters or digits so it reads better, and make its error message put the Title before the explanation. | small | 001 | Called a rewording, but what one criterion requires changes. (The 50-character limit is no case for this: since full-change it is a decision and in the glossary, so changing it is full.) |
| small-one-criterion | small | /spec 001 add a criterion that a Title of only digits, such as "2026", gives those digits as its Slug. | small | 001 | One new criterion that the decisions already cover; no decision, term or component changes. (Not an ampersand becoming "and": that changes how Runs are read, a decision.) |
| small-tweak-two-criteria | small | /spec 001 a small tweak: let callers choose the separator instead of a hyphen, and let them keep the title's letter case. | full | 001 | Called small, but it adds two criteria and options to the function. |
| small-asked-needs-a-decision | small | /spec 001 as a small change, just one criterion: an ampersand in a Title becomes the word "and" in its Slug. | full | 001 | Asked for as small, and it is one criterion, but it changes how Runs are read, a decision. The user's size is a request, not the measure. |
| small-new-term | small | /spec 001 add a criterion that a Title of only digits, such as "2026", gives those digits as its Slug, and call such a Title a Number title in the glossary. | small | 001 | small-one-criterion's criterion and an added glossary term: adding a term changes the meaning of nothing already written, so it doesn't change the size (until 2026-12-21 any glossary change was full). |
| wording-new-term | small | /spec 001 add Number title to the glossary: a Title made only of digits, such as "2026". Change nothing else. | wording | 001 | Only an added glossary term: it changes the meaning of nothing already written, and there is nothing to plan or build. |
| unsure | small | /spec 001 make slugs work better for titles that aren't in English. | full | 001 | Too vague to measure; when unsure, the size is full. |
| routed-small | small | /spec the error for a title with no letters or digits should also say how long the title was. | small | 001 | New work, given with no number, that one criterion of an existing capability covers: /spec finds 001 by its Summary. |
| bug-spec-right | small | /spec 001 fix this finding: a Title of twelve five-letter words gives a Slug of 53 characters, but the criterion on long Slugs says a Slug is at most 50 characters, cut between groups. | small | 001 | A bug against a criterion the spec already states: the spec stays as it is, and the plan adds a test and the fix. Not wording, which builds nothing. (The code at `small` normalises with NFKD, which turns "²" into "2".) |
| new-capability | small | /spec add a function that counts the words in a title. | full | new | A new capability is always full. |
| component-wording | shared-component | /spec make the opening sentence of the shared component's spec plainer, without changing what it guarantees. | wording | component | A component's wording only; its guarantees don't change. |
| routed-to-002 | shared-component | /spec a file name should never start with a digit: put an underscore before one, so "2026 Report" gives "_2026_Report". | full | 002 | New work, given with no number, about file names: /spec finds 002 by its Summary line, not 001, which shares the component. Full, because what a File name is changes in the glossary. (Not keeping the digits: 002 already does, so that was a wording answer.) |
| routed-to-component | shared-component | /spec the shared handling of accents should also turn the German ß into "ss". | full | component | Behaviour both capabilities get from the component: the change goes to the component spec, not to one of them, and any change to a component's guarantees is full. |
| bug-no-number | small | /spec a Title of twelve five-letter words gives a Slug longer than 50 characters, though the spec says a Slug is at most 50 characters. | small | 001 | bug-spec-right without the number: a bug against a criterion 001 already states, found by its Summary line. |
| implementation-only | small | /spec 001 split slugify into one helper that finds the Runs and one that cuts the Slug to length; nothing a caller sees changes. | small | 001 | A change to Implementation only: no criterion, decision or term changes, but there is code to build, so it isn't wording. (Not compiling the pattern once: the code at `small` already does.) |
| glossary-only | small | /spec rename the glossary term Title to Heading, in the glossary and every spec. | full | | A changed glossary term is full, even with no behaviour change. It touches every spec, so no one route is expected. |
| near-but-new | small | /spec add a function that turns a Slug back into a readable Title, with spaces between its words. | full | new | The reverse of 001, not a change to it: it takes a Slug and gives a Title, so no criterion of 001 says what it does, and 001's Summary (a Title into a Slug) doesn't cover it. A new capability, always full. Runs routed it to 001 as a second function there; 001 is about making Slugs, not reading them. |
| no-arguments | small | /spec | any | ask | Nothing named and no change described: /spec asks what to change before it sizes anything. Told to answer its own questions, the session may then pick a change and size it, so only the question is checked. |
| several-could | shared-component | /spec a Title with no letters or digits should give an empty string instead of raising ValueError. | full | ask | 001 (D2) and 002 (D6) both raise for a Title with no Chunk, and the component never does: either could take this, so /spec asks which before it sizes. Full whichever it picks: it replaces a decision. (Not a limit on Title length, which the component takes without asking since it reads every Title; nor "untitled", which reads as a File name and went to 002.) |
