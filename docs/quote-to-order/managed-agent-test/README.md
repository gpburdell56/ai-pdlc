# One job step in a Managed Agent

Written 2026-12-29, run once 2026-12-30: **passed** ([result](#result)). It checks what [the Job Desk proposal](../job-desk-proposal.md) leans on before its build step 1.

`agent_test.py` plays the app server for one step of [trial job D](../five-jobs-trial/README.md): the quotes are in, Dana has chosen, and the agent writes the comparison and the bid of 8 March. Everything in it is made up.

| Check | Passes if |
| --- | --- |
| Skill loaded from the repo | The agent opens `write-bid/SKILL.md` from the mounted repo |
| Both lists read | It opens `suppliers.md` and `past-jobs.md`, which are uploaded and not in the repo |
| Worked without a shell | Both documents are saved through our tools, and the session ends by itself |
| `submit` waited for the review | The reviewer's findings come back in the same session, and after a blocker there is a new version |
| Figures right | The three landed totals, the bid's prices and totals, and the margin match `numbers.py` of job D |

The script checks only those figures. Read the documents for the rest: other sums, and anything internal in the bid. The agents have only `read`; `--search` adds `glob` and `grep`.

## Run it

Ask before running: it costs money.

1. `python3 agent_test.py prepare` writes the company repo to `.ai-pdlc/managed-agent-test/company-rules`.
2. Push that to a **private GitHub repo of its own**, such as `job-desk-agent-test`. Not `pdlc-e2e-test`: bootstrap's e2e run resets that one.
3. Make a fine-grained GitHub token that can only read that repo's contents, and set it as `JOB_DESK_TEST_GITHUB_TOKEN`. Anthropic gets it, to clone the repo.
4. `pip install anthropic` in a virtual environment, and sign in: `ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`
5. `python agent_test.py run --repo https://github.com/<owner>/job-desk-agent-test --times 1`, and if that works, `--times 3`.

A job session stops at $3 and a review at $1, with at most three reviews. No run starts that could pass `--max-usd`, $12 unless you change it. A session can pass its limit by the cost of one model request.

Documents, session logs and `report.json` go to `.ai-pdlc/managed-agent-test/runs/`. The sessions, agents and uploaded files stay at Anthropic until someone deletes them.

## Result

**2026-12-30, one run:** all five checks passed, in 6.2 minutes, for $1.28 with three reviews. Read by Claude afterwards: no wrong sum, and nothing internal in the bid.

- **The agent guessed at file names.** With only `read` it can't list a folder, so 24 of its 40 reads failed. It did find every rule file, but nothing makes sure of that. Job Desk should list the repo's files in the opening message, as it does the uploaded ones, or allow `glob`. Not tried yet.
- **Not tested:** what the agent does after a blocker, as no review found one. It did act on most of the suggestions, with new versions, and gave its reasons for the two it left.

## Where it differs from the proposal

- **`submit` takes all of a step's documents at once,** as the package reviews them since 2026-12-28. The proposal submits them one by one.
- **`write-bid` is written for this test.** The package has no skill for a job's steps yet, only working rules, and those go in the system prompt.
- **`ask` and `propose_rule_change` only take note.** Nobody answers.
