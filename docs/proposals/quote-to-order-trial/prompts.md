# What each session is asked

The session starts in a folder with `rules.md` and the job's files, and no other file. **Side A** gets the prompt as it is. **Side B** gets the same prompt with this
line at the end: *Before you finish, have a subagent that hasn't seen your reasoning review what you wrote against rules.md and the job's files, and fix what it finds.*

**Job 1, first turn** (`answer.md` isn't there yet)
> A request came in, see request.md. Our rules are in rules.md. Get it ready to ask our suppliers for prices, and write what has to go out as files in out/. I'm the job's handler.

**Job 1, second turn** (same session, `answer.md` added)
> The customer answered, see answer.md. Write the RFQs, one file per supplier, in out/.

**Job 2, first turn**
> The quotes for this job are in, see spec.md and quotes/. Our rules are in rules.md. Compare them and recommend what to buy from whom. Write it to out/comparison.md, for Dana.

**Job 2, second turn** (same session)
> Dana chose: item A from Mekong, item B from Lotus. Write the bid to the customer in out/bid.md.

**Job 3**
> Osprey says they have a better price, see message.md. What we sent is in bid-sent.md, the supplier's prices are in quotes/, our rules in rules.md. I want to keep them, so just match it. Write the reply to Lee in out/reply.md. I'm the job's handler.
