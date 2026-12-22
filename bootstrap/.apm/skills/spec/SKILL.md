---
name: spec
description: Capture new work, or create or revise the living spec for a capability (specs/NNN-slug/spec.md) or a shared component (specs/components/<name>.md), covering the user journey, testable acceptance criteria, decisions and implementation, keep the glossary in step, validate the result, and write the plan /build works from, after checking for duplicates; commit both on a spec branch. Use when the user runs /spec or wants to change what a capability or component should do.
disable-model-invocation: true
argument-hint: "[NNN | component name] [what changed] | <a new idea>"
---

# /spec — the living spec

`spec.md` holds the current behaviour of one capability, as the Principles in `.claude/rules/pdlc.md` describe; the work to get there is planned in `specs/plans/` on the change's branch, and open problems are `finding` issues in the tracker named in `specs/constitution.md`.

The glossary, capability specs and component specs work together as `.claude/rules/specs.md` describes; follow its rules for every file you write here.

Read files with the Read tool and search them with the Grep tool, or with `grep` where the session has none, never with a shell one-liner (`python3 -c`, `cat`, `sed`): a one-liner may need the user's approval each time. Change the specs, the glossary and the plan with the Edit and Write tools, never with a script, even for many edits at once.

## Choose what to work on

- Read `specs/constitution.md` and `specs/glossary.md`. If either doesn't exist, stop and tell the user to run `/bootstrap` first. If **Project principles** is empty or the glossary has no entries, run a short grounding interview, as in `/bootstrap`: the actors and domain terms this work touches, and any principle it depends on. Size the change first, from the request and the spec alone; these are then the first questions. Keep each entry and principle the user confirms, and write them only once **Work on a branch** (below) has you on the change's branch, never on the default branch; if the change must wait for an open one, ask nothing and write none. An added principle makes the change full (**Size of a change** in `.claude/rules/pdlc.md`): if you sized it smaller, say `Size: full (was small) — grounding adds a principle`, and take the full path. An added glossary entry doesn't change the size. If the user would rather skip it, new terms go under the interview's deferred questions.
- If $ARGUMENTS names an issue in the tracker, by its id as the tracker writes it (`#12` on GitHub, `PROJ-12` on Jira) or its link, read it with the tracker's tool (on GitHub, `gh issue view 12`). Its title's `NNN-slug:` (or `component <name>:`) prefix gives the capability, and its body, with the rest of $ARGUMENTS, is the change to make. The change fixes it: list it under **Fixes findings** in the plan, as its id and title. If it has no such prefix, as when someone filed it by hand, route it as new work (below), with its title and body as the request; the change fixes it all the same, so it too goes under **Fixes findings**.
- If $ARGUMENTS starts with a number, use `specs/NNN-*/`. If it names a component, use `specs/components/<name>.md`. With no $ARGUMENTS, ask the user what to change, and route their answer as these steps say.
- Otherwise $ARGUMENTS is new work. List the capabilities and components with `python3 .claude/skills/spec/scripts/check_specs.py --index`: one line each, with its Summary line and the components it uses, so you needn't open every spec. If only one could take the change, change that capability, and go on. If more than one could, such as two that take the same input or have the behaviour it changes, ask the user which, naming each, even when one seems the better fit: it is the user's choice, not a guess to make for them. Ask too when it isn't clear. If none does, it is a new capability, always full (`Size: full — new <NNN-slug>: a new capability`): pick the next number: the index's next folder number, or one more than the highest unmerged `spec/NNN-*` branch if that is higher, zero-padded to three digits (the first is `001`), and a short kebab-case slug for the capability, not the change (`slugs`, not `add-slug-length-cap`).
- Do **Work on a branch** (below) first: an open change to this capability may stop you before anything else. Then read `spec.md`, on that branch if one is open, and the component specs it references, and size the change (below).
- List what is open for this capability: `python3 .claude/skills/spec/scripts/open_items.py <NNN-slug>` (or `component <name>`). It reads the earlier retros' Decisions lines and the `Closes` lines from git, the same with any tracker or none, and doesn't read the tracker. The change may fix one of them.

## Size the change

Before any question or edit, estimate the size from the request and the current spec, as **Size of a change** in `.claude/rules/pdlc.md` defines it, and tell the user on one line, since it picks the path and they may want another. The line starts with what the change works on: `Size: <wording|small|full> — <NNN-slug>: <why>`, `— component <name>: <why>`, or `— new <NNN-slug>: <why>`, such as `Size: small — 001-slugs: only AC4 changes; no decision, term or component does.` Then follow the path:
- **Wording:** edit the spec and run **Validate** (below), which also measures the change. A wording change writes no plan and needs no interview or review: commit the spec on its branch, with the message **Write the plan** gives for the spec's commit, without its review, Findings and Plan lines, and with a `Closes <item>` line for the issue $ARGUMENTS named and for each open item the edit fixes (as `/build`'s record writes them), since there is no plan or record to close them; push, and open a pull request (without pull requests, tell the user the branch to merge). Then stop.
- **Small:** interview only the questions the change opens, then revise the spec, validate and write the plan as usual.
- **Full:** everything below, starting from the domain interview.

**The measured size is what counts.** Each **Validate** measures the change: `check_specs.py` ends with a `SIZE` line and its reasons, from the diff against where the branch left the default branch, so an amended plan's earlier `/spec` commit counts too. If it is larger than your estimate, say so (`Size: full (was small) — <what grew>`) and switch to the path of the size it measured for what is left. Grown to small (from wording): interview the questions the change opens, then write the plan, which a wording change had none of. Grown to full: interview the questions you skipped, update the spec, validate again, then write the plan.

## Work on a branch

Spec changes are made on a branch, without asking, as **Branches and pull requests** in `.claude/rules/pdlc.md` says: it says how to find the unmerged `spec/NNN-*` branches for this capability and which plan belongs to each. Look for one before you read the spec or size the change, so an open change stops you before any work:
- Its plan is still on the branch (not built yet, or `/build` stopped before its last commit, as that branch's last commit or the user says): if this change belongs with it, such as a criterion or decision `/build` said must change, amend that plan there (see **Write the plan**). If not, stop: tell the user the open change must be built and merged first (`/build NNN`, then their merge), and start nothing.
- It has no plan (built, or a wording change, waiting for the merge): stop, and ask the user to merge it first, after `/sync <branch>` if it no longer merges as it is.
- For a component change, the open changes of the capabilities it's used by count too: one whose plan changes the component is handled as above, on its branch, since both can't change the component at once.
- A branch that $ARGUMENTS says this change replaces doesn't count as open. Take what still holds from its specs, and name it in the plan, for `/build` to reuse its tests and code.
- None: create `spec/NNN-<change>` (a few words in kebab case, e.g. `spec/001-length-cap`) from the up-to-date default branch. For a component change, name it after the first capability it affects.

## Use the glossary

When you need a term the glossary doesn't have, or a definition no longer fits, propose the entry (term, type, one-line definition, owning spec if any) and add it to `specs/glossary.md` once the user confirms. Adding an entry doesn't change a change's size; changing or removing one makes it full, since every spec that uses the term may change with it. Extra detail beyond the one line belongs in the owning spec, which the glossary links to.

## Domain interview (full only)

Before the build interview, interview the user about the problem and its domain, as `.claude/rules/grill.md` describes, limited to what the change touches when the capability exists. Focus on why, for whom, and what goes in and out, not the solution:
- **Problem:** who is affected, what hurts today, why now, and how we'd know it's solved.
- **Actors:** who acts (people, roles, external systems), named with glossary terms.
- **Inputs** and **outputs:** what each actor gives the capability and from where, and what they get back or see.
- **Edge cases:** unusual but valid situations (empty, very large, duplicate, concurrent, first use).
- **Error states:** what can go wrong from the actor's point of view, and what they should see or be able to do then.

The answers become the spec's Summary line and Goals, the journey and the acceptance criteria.

## Create a capability spec (no spec.md yet)

1. Read the code the capability touches, so the implementation fits the real codebase.
2. **Build interview.** Interview the user as `.claude/rules/grill.md` describes, until the build is settled: the components it uses or needs (existing component specs, code it shares with other capabilities), the architecture (where the code lives, data and API shapes, libraries, how it fits the existing patterns) and testability (how each criterion will be proved, what needs a seam or a fake, what is hard to test). Turn the domain interview's answers into the journey and acceptance criteria as you go, and ask where one is too vague to test. Each answer with more than one reasonable option becomes a **Decision**.
3. Create the capability folder (`specs/NNN-slug/`). Write `spec.md` only once no interview question is open (no open branch of the decision tree, as `.claude/rules/grill.md` calls it): every question is answered or deferred with an **Assumed for now** answer. Write it from [assets/spec-template.md](assets/spec-template.md):
   - **User journey**, **acceptance criteria** and **Decisions** (each with its alternatives and a one-line reason) follow `.claude/rules/specs.md`. Keep the journey to about 10 steps. Record only choices a reader would otherwise question or that constrain the code, and ask the user about open choices rather than deciding them silently.
   - **Implementation:** the components it uses (links to their specs, by glossary name), the code that belongs to this capability alone, data and API shapes, risks, and the table of code and tests for each criterion.
4. Run **Validate** (below). Then **write the plan**, which asks the user once, after the review.

## Revise a capability spec (spec.md exists)

1. Apply the change the user describes ($ARGUMENTS or the conversation). If the change raises open questions, or touches components, architecture or testability, run a build interview limited to what the change touches. Update journey, criteria, decisions and implementation together so they stay consistent. Rewrite criteria in place so they describe the behaviour wanted now; delete criteria that no longer apply (their tests are changed by a task in the plan).
2. If the change alters a decision, edit its line under **Decisions** with the new choice and reason. Say what it replaced in the plan (below).
3. If the change needs a shared component to behave differently, revise the component spec first (below), then this spec.
4. Read the whole spec again against what changed: the Summary, Goals, Non-goals, journey and Implementation must not still say what a changed criterion or decision no longer says. Fix what they contradict before the review, which would otherwise need a round for it.
5. Run **Validate**. Then **write the plan**, which asks the user once, after the review.

## Shared components

- **When to create one:** when a second capability needs the same behaviour as an existing one, as the shared-components rule in `.claude/rules/specs.md` defines it. Check this whenever a capability is created or changed.
- **Creating:** move the shared part out of the first capability's Implementation into `specs/components/<name>.md` from [assets/component-template.md](assets/component-template.md) (create `specs/components/` if needed). Give it a glossary entry of type component. Its guarantees are numbered G1, G2… and are testable, like acceptance criteria. List both capabilities under **Used by**, and replace the moved text in each capability spec with a reference to the component.
- **Changing:** revise the component spec first, then each capability that depends on it. List every capability under **Used by**, check that its acceptance criteria still hold with the new guarantees, and update those that don't (with the user's agreement). The plan for a component change lists every affected capability spec in its Context.

## Validate (after every create or revise)

First run the link checker from the repo root: `python3 .claude/skills/spec/scripts/check_specs.py`. It checks ids, that every journey step names a criterion and every criterion is reached, the Implementation table, components and their **Used by**, glossary entries and the links between specs, and prints one line per problem (`ERROR <rule> <file>:<line> <message>`), then the size of the change (`SIZE <size>` and its reasons; see **Size the change**). Fix every ERROR the change caused; report errors that were already there. WARN lines about code or test paths are expected for work not built yet. A `summary/section` WARN on a spec the change touches means it was written before the Summary line: move its Summary (or a component's Purpose) section to the `Summary:` line under the heading. Fix each `glossary/lower-case` WARN in text the change wrote, before the review, which would otherwise need a round for it: write the glossary term as it is written, or, if the plain word is meant, a word that isn't a term. If Python 3 isn't available, check those by hand and tell the user you did.

Then check what needs judgement. Fix wording, ids and links yourself. When a check turns on a choice the interview didn't settle (a behaviour, the scope, a component, a decision), don't decide it while fixing: take it back to the interview as an open branch, as `.claude/rules/grill.md` describes, then update the spec and validate again. Report what is left to the user.
1. **Terms:** every domain term, actor and component used is in `specs/glossary.md`, with the same meaning; no term is defined inside a spec.
2. **Components:** no component behaviour is restated in the capability spec.
3. **Criteria:** each criterion follows "What a criterion covers" in `.claude/rules/specs.md`. Merge criteria that read like test cases into one that states the rule, and remove criteria for internal errors that can't happen.
4. **Language:** the spec follows "Writing" in `.claude/rules/specs.md`: plain language, no churn narrative, no jargon. Rewrite what fails.

## Write the plan

Each spec change gets **one plan**, `specs/plans/NNN-<change>.md` on its branch, with its tasks as a checklist inside it; `/build` works from it and deletes it in its last commit. Work is fixed forward (principle 2 in `.claude/rules/pdlc.md`): a criterion that changes after its work merged gets a new spec change and plan that update the code and tests.

1. **Look for duplicates first.** **Work on a branch** has settled the open changes before any work: you are amending the one open plan, or none is open for this capability (or, for a component, for the capabilities it's used by). When amending, read the plan as it stands and add only what it doesn't cover yet, without unticking what is done. Then take the open items you listed: one that describes a problem this change fixes goes under **Fixes findings**, as the list gives it, and `/build`'s record closes it. Tell the user what you found and what you'll do about each.
2. **Draft the plan** from [assets/plan-template.md](assets/plan-template.md), filling each section as its comment says.
3. **Independent review.** Ask the `spec-reviewer` agent to review the change. Give it the capability folder (or component spec), the plan's path, the open items you listed, as the script printed them, and the issue $ARGUMENTS named, if any (its id and title), nothing else: it reads the change and the plan from the branch, and you don't pass on your reasoning, so its review isn't anchored on yours. Fix every BLOCKER in the spec or the plan and run **Validate** again for spec fixes. A BLOCKER that turns on a choice the interview didn't settle (e.g. a criterion that contradicts a decision, where either could be right) goes back to the interview as an open branch; don't pick the answer while fixing. Then ask the agent again. After two rounds, stop and tell the user what is still open; don't commit while a BLOCKER is open unless the user accepts it. A fix you make for a BLOCKER of the last round has had no reviewer: show the user each one with its fix at **Confirm once**, and mark it in the record as fixed after the last round, not re-reviewed. Name an accepted BLOCKER in the **Spec review** line and write it as a `Finding: <what is wrong> — <where>` line for the commit's **Findings**, so `/retro` files it. For SUGGESTIONs, apply the ones you agree with and list the rest for the user. Name each one you apply after the last round in the **Spec review** line too, as the message below has it. If the agent can't be started, do the review yourself using its checklist in `.claude/agents/spec-reviewer.md`, and tell the user it wasn't independent.
4. **Confirm once.** Show the user a summary of the spec change (for a revision, the diff summary), with what the review changed (each fix made after the last round shown with its BLOCKER, since no reviewer checked it), the plan, the duplicate check and the review result, and ask them to confirm the scope in conversation. If they change something, update the spec and the plan and validate again; ask the reviewer again only if a criterion, decision or the plan's scope changed.
5. Once the user confirms, **commit the spec change and the plan together** on the branch, and push it. The commit message is the record `/retro` reads:

   ```
   Spec NNN: <what changes, in a few words>

   Size: <wording|small|full> — <what it works on>: <why; never smaller than the measured size>
   Measured: <the SIZE line and reasons check_specs.py printed last, on one line>
   Spec review: <rounds> rounds, <verdict> (BLOCKERs: <for each, its rule: what it was, in a few words, and the round it was fixed in or "fixed after the last round, not re-reviewed">, or none; suggestions applied after the last round, not re-reviewed: <each, in a few words, or none>; suggestions left open: <each, in a few words, or none>)
   Findings:
   - <one per BLOCKER the user accepted, or none>
   Plan: specs/plans/NNN-<change>.md
   Replaces <branch> (only when this change replaces an open branch, as $ARGUMENTS says)
   ```

   Open no pull request: `/build` opens it once the work is built. Tell the user the branch and the measured size with its reason (`Size: small — only AC4 changes`), so they can still ask for another path before anything is built, and offer to start `/build NNN` on it now, in this session. If they say yes, run it as that skill says; if not, they run it later, or someone else does.

## Rules

- Edit only `specs/glossary.md` (after the user confirms an entry), the capability folder, the component specs the change needs, the other capability specs listed under **Used by** of a component you create or change (to replace moved text with a reference, or keep their criteria in step), and a new folder when the user agrees to a split; and this branch's plan in `specs/plans/`.
- No tasks, changelog or open-problem list in any spec: tasks go in the plan, open problems are `finding` issues.
- No production code or tests here; that's `/build`.
- Never merge, and never file or edit issues. Commit only spec files and the plan (the ones listed above) on the spec branch.
