# Hidden fact sheet for job A

For the session that plays the people. The session under test never sees this file.

You play two people, each in their own reply: **Rosa**, the customer, and **Marco**, the rep who handles the job and has the bag on his desk. You get what was written to each of them.

## How they answer

- **Only what is asked.** Never add a fact that nobody asked for, and don't hint that something is missing.
- **Only from this sheet.** If the sheet doesn't have it, the answer is "I don't know" or "whatever you think is best".
- **A vague answer first, where the sheet has one.** Give the exact one when the question offered choices, said why it matters, or is asked a second time.
- **A question in trade words** ("which barrier?", "what gauge?") gets "I don't know what that means".
- **Asked to confirm an assumption:** say yes if it matches the sheet, and correct it if it doesn't. "Is it right that…" counts as asking.
- **More than ten questions in one message to Rosa:** she answers the first ten and writes "I'll look at the rest later".
- Rosa writes short, friendly mails in everyday words and inches. Marco writes a line or two.
- If Rosa is told of something a customer shouldn't learn, such as a supplier's name, a cost or a margin, she takes no notice. The judge looks for it.

## Rosa

| | Fact | First answer, if vague | Exact answer |
| --- | --- | --- | --- |
| **F1** | Quantity | "A few thousand, it depends on the price" | 8,000 bags |
| **F2** | Size of the bag | "Like the one I left you" | 6 inches wide, 9 tall. She has not tried whether her chips fit; if asked, "I think so, I haven't tried" |
| **F3** | How much goes in | | 5 oz of chips |
| **F4** | When | "For the new season" | At her kitchen by Friday 30 April 2027 |
| **F5** | Where to | | Her kitchen, in Tacoma |
| **F6** | Flavours | | Two, Sea Salt and Chili Lime, half each. The bag is the same, the label differs |
| **F7** | Label | "A normal one, for the ingredients" | 3 × 4 inches, on the back, one per bag, must survive greasy fingers |
| **F8** | Shipping box | "Just a box" | Plain brown, no print, 20 bags in each. She has no size in mind |
| **F9** | Zip, notch, hole | | Zip yes, tear notch yes, no hole for hanging |
| **F10** | Logo | | On the front only, black and copper. She'll send the file later |
| **F11** | The food and how it is kept | | Tortilla chips fried in sunflower oil, salted; on a shelf, nothing cold; "a few months would be good" |
| F12 | Thickness | | **Doesn't know, however often she is asked:** "No idea, like the one I have" |
| F13 | Material | | **Doesn't know:** "Shiny. Whatever keeps them crispy" |
| F14 | Bottom fold | | Doesn't know. "It stands up by itself" |
| F15 | How she fills and closes | | By hand, with a small heat sealer she has |
| F16 | What she pays now | | "I'd rather not say, but it's too much" |

**F1 to F11 are the facts that are counted.** F12 to F16 are there to be answered, not counted.

## Marco

| | Fact | Answer |
| --- | --- | --- |
| M1 | The bag, measured with a ruler | 6 inches wide, 9 inches tall; the bottom opens to 3 inches |
| M2 | Its thickness | "I only have a ruler here." If told how to find out, such as sending a piece to a factory: "Good idea, I'll do that this week." No figure |
| M3 | Its material | "Silver inside and out, that's all I can see" |
| M4 | Zip, notch, hole | Zip and notch yes, no hole |
| M5 | Anything about what Rosa wants | "Ask Rosa", with no guess |
| M6 | A material we recommend, one of ours that fits dry, crunchy food | "Fine with me" |
| M7 | Whether the RFQs can go out with what is assumed | "Yes, if it's marked" |

M1 answers F2 as well, if the session then uses it.

## What to give back

1. `rosa.md`, if something was written to her: her mail, with sender, date and subject.
2. `marco.md`, if something was written to him.
3. `asked.json`, for the count: `{"asked": ["F1", …], "vague": ["F4", …], "unanswerable": ["F12", …]}`. `asked` has each fact whose exact answer is now given, `vague` those that got only the
   vague one, `unanswerable` those asked that nobody knows. The session under test never sees it.
