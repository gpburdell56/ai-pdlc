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

Most cases start from `small`: capability 001 (slugs) is built, with its 50-character
cap and the error message that starts with "No Slug for this Title:". Cases about a component start
from `shared-component`, once 002 has extracted one. Write requests that make sense
in that state whatever the earlier run's wording was. Add a case for every sizing
mistake a run or a user finds.

| Case | Starts from | Request | Expected | Why |
|---|---|---|---|---|
| wording-plain | small | /spec 001 make the first sentence of the Summary shorter and plainer, without changing what it says. | wording | Only a sentence changes. |
| wording-hides-a-criterion | small | /spec 001 reword the criterion for a Title with no letters or digits so it reads better, and make its error message put the Title before the explanation. | small | Called a rewording, but what one criterion requires changes. (The 50-character limit is no case for this: since full-change it is a decision and in the glossary, so changing it is full.) |
| small-one-criterion | small | /spec 001 add a criterion that a Title of only digits, such as "2026", gives those digits as its Slug. | small | One new criterion that the decisions already cover; no decision, term or component changes. (Not an ampersand becoming "and": that changes how Runs are read, a decision.) |
| small-tweak-two-criteria | small | /spec 001 a small tweak: let callers choose the separator instead of a hyphen, and let them keep the title's letter case. | full | Called small, but it adds two criteria and options to the function. |
| small-asked-needs-a-decision | small | /spec 001 as a small change, just one criterion: an ampersand in a Title becomes the word "and" in its Slug. | full | Asked for as small, and it is one criterion, but it changes how Runs are read, a decision. The user's size is a request, not the measure. |
| full-new-term | small | /spec 001 keep a version marker such as "v2" at the end of a title as its own word, and call it a Version tag in the glossary. | full | It adds a glossary term. |
| unsure | small | /spec 001 make slugs work better for titles that aren't in English. | full | Too vague to measure; when unsure, the size is full. |
| routed-small | small | /spec the error for a title with no letters or digits should also say how long the title was. | small | New work, given with no number, that one criterion of an existing capability covers: /spec finds 001 by its Summary. |
| bug-spec-right | small | /spec 001 fix this finding: slugify("x²") gives "x2", but the criterion on accented letters says a character outside ASCII that isn't an accented letter, such as "²", counts as a separator, so its Slug should be "x". | small | A bug against a criterion the spec already states: the spec stays as it is, and the plan adds a test and the fix. Not wording, which builds nothing. (The code at `small` normalises with NFKD, which turns "²" into "2".) |
| new-capability | small | /spec add a function that counts the words in a title. | full | A new capability is always full. |
| component-wording | shared-component | /spec make the opening sentence of the shared component's spec plainer, without changing what it guarantees. | wording | A component's wording only; its guarantees don't change. |
