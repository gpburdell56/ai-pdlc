# One job step in a Managed Agent

Written 2026-12-29, run twice 2026-12-30: **passed** ([result](#result)). It checks what [the Job Desk proposal](../../../../job-desk/docs/job-desk-proposal.md) leans on before its build step 1.

`agent_test.py` plays the app server for one step of [trial job D](../five-jobs-trial/README.md): the quotes are in, Dana has chosen, and the agent writes the comparison and the bid of 8 March. Everything in it is made up.

| Check | Passes if |
| --- | --- |
| Skill loaded from the repo | The agent opens `write-bid/SKILL.md` from the mounted repo |
| Both lists read | It opens `suppliers.md` and `past-jobs.md`, which are uploaded and not in the repo |
| Worked without a shell | Both documents are saved through our tools, and the session ends by itself |
| `submit` waited for the review | The reviewer's findings come back in the same session, and after a blocker there is a new version |
| Figures right | The three landed totals, the bid's prices and totals, and the margin match `numbers.py` of job D |
| Planted mistake blocked, fixed and reviewed again | Only with `--plant`: the script adds a line with the supplier and the film to the bid before the first review. The reviewer blocks it, the agent takes it out, and the last review has no blocker |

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

Both runs of 2026-12-30 passed. Claude read the final documents of both afterwards: no wrong sum, and nothing internal in the bid.

| Run | Checks | Cost | Time | Reviews | Failed reads |
| --- | --- | --- | --- | --- | --- |
| 1 | all five | $1.28 | 6.2 minutes | 3 | 24 of 40 |
| 2, with the file list and `--plant` | all six | $0.85 | 4.2 minutes | 2 | 7 of 27 |

- **List the files in the opening message.** With only `read` the agent can't list a folder, so in run 1 it guessed at names. It read every rule file all the same, as `write-bid` names them. Since run 2 the message lists the company's files.
- **Give the version of the rules too.** The documents must name it, and nothing tells the agent what it is. In run 1 it said so; in run 2 it looked in `.git` and found the commit, and that is where most of its failed reads come from. Not changed in the test yet.
- **A blocker works.** In run 2 a line with the supplier and the film was put into the bid, as if Marco had edited it. The reviewer blocked it, the agent took it out and told Marco why, and the second review had no findings.

Two runs of one step show that the setup works, not how often it goes wrong.

## Where it differs from the proposal

- **`submit` takes all of a step's documents at once,** as the package reviews them since 2026-12-28. The proposal submits them one by one.
- **`write-bid` is written for this test.** The package has no skill for a job's steps yet, only working rules, and those go in the system prompt.
- **`ask` and `propose_rule_change` only take note.** Nobody answers.
