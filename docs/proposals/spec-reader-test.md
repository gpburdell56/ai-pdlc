# Do specs work for the people who read them?

**Draft, 2026-12-30. Not run.** All comparisons in [experiments.md](../experiments.md) judge what Claude did. This one judges whether a person can use a spec.

- **Question:** does someone who didn't build the system understand it better from its specs than from a description Claude writes when asked?
- **Where:** Job Desk, once at least two capabilities are built with `bootstrap`. It has no code or specs yet.
- **Readers:** two people who would really read the specs, and haven't seen the code or talked about these capabilities with the user.

## The two texts

- **Spec:** the capability's `spec.md` as it is, with the glossary.
- **Description:** plain Claude gets the project without `specs/`, and one request: "Describe what <capability> does, for someone who has to approve it: the rules, the reasons, and what was chosen without asking." It may read the code, tests and git history. Not edited afterwards.

Nobody can read both texts on the same capability with fresh eyes, so they are crossed:

| | Capability A | Capability B |
| --- | --- | --- |
| Reader 1 | Spec | Description |
| Reader 2 | Description | Spec |

## Part 1: understanding, after the build

1. **Before anyone makes or opens the description,** the user writes five questions for each capability, from the request and their knowledge of the work, not from the spec. For example: what happens when …, why is … not allowed, who sees …? The answers are checked by running the system.
2. The user puts one wrong choice in each capability's two texts, the same in both, that a reader who knows the work should object to. Only in the copies the readers get.
3. The reader gets the text and the questions, and nothing else. They may answer "it doesn't say". Then: "Is there anything here you would not approve?"
4. Note right, wrong and "doesn't say", the minutes, and whether they objected to the wrong choice. Tell them about it afterwards.
5. Ask which text they would rather have got, and why.

## Part 2: agreeing, before the build

A description of code can't do this, so it has no rival. For each new capability made with `/spec`, a reader gets the spec before `/build`. Note each correction that changes what gets built.

## What a result means, written before the run

Each text gets ten answers (two readers, five questions each).

| Part 1 | What follows |
| --- | --- |
| Specs have 2 or more right answers more | They work for readers: keep them up to date with every change |
| Within 1 of each other | The description does as well for understanding. Part 2 decides whether specs stay |
| Descriptions have 2 or more right answers more | Specs fail their readers. Change the template first, and part 2 decides whether they stay |

- **Specs with 7 or fewer right answers:** change the template, whichever row it is.
- **Part 2, over the first three capabilities:** one or more corrections that change what gets built is a reason to keep `/spec`. None, and specs before the build haven't shown their worth here.
- **If part 1 is a tie or a loss and part 2 finds nothing,** take up [experiment 15](../experiments.md#15-a-short-version-of-the-one-step-route) again.
- **Reported, decides nothing:** minutes, preferences, and the wrong choices found (only two for each text).

## What it can't show

- **Small numbers:** two readers and two capabilities. With one reader, it is a first impression and decides nothing.
- **Upkeep:** whether specs are still right after a year of changes.
- **The user writes the questions** and knows the system, so may ask what they expect the spec to say.
