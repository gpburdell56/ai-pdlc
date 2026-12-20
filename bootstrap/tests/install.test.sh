#!/usr/bin/env bash
# Installs this package into a fresh throwaway consumer repo and checks what
# APM deploys for Claude Code. Usage: tests/install.test.sh [workdir]
set -uo pipefail

PKG="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${1:-$(mktemp -d)}/consumer"
fails=0
pass() { printf '  ok   %s\n' "$1"; }
fail() { printf '  FAIL %s\n' "$1"; fails=$((fails + 1)); }
# Checks pipe into grep -q, which under pipefail fails at random when grep exits
# before the command feeding it has written everything (SIGPIPE): run them without it.
# A check may read $? from the command before it, so pass that on.
check() { local rc=$?; if (set +o pipefail; (exit "$rc"); eval "$2"); then pass "$1"; else fail "$1"; fi; }

echo "== package lint ($PKG)"
for dir in "$PKG"/.apm/skills/*/; do
  name="$(basename "$dir")"
  check "skill $name: SKILL.md name matches folder" \
    "grep -qx 'name: $name' '$dir/SKILL.md'"
  check "skill $name: has a description" \
    "grep -q '^description: ' '$dir/SKILL.md'"
  check "skill $name: user-invoked only" \
    "grep -qx 'disable-model-invocation: true' '$dir/SKILL.md'"
  for link in $(grep -o '](assets/[^)]*)' "$dir/SKILL.md" | sed 's/](//; s/)$//'); do
    check "skill $name: link $link resolves" "[ -f '$dir/$link' ]"
  done
done
for agent in spec-reviewer acceptance-reviewer; do
  check "agent $agent: exists" "[ -f '$PKG/.apm/agents/$agent.agent.md' ]"
done
for A in "$PKG"/.apm/agents/*.agent.md; do
  agent="$(basename "$A" .agent.md)"
  check "agent $agent: name matches file" "grep -qx 'name: $agent' '$A'"
  check "agent $agent: description says which skill calls it" "grep -q '^description: .*/\(spec\|build\)' '$A'"
  check "agent $agent: description allows an explicit user request, never self-starting" \
    "grep '^description: ' '$A' | grep -qi 'user explicitly asks' && grep '^description: ' '$A' | grep -qi 'never on your own initiative'"
  check "agent $agent: read-only tools (no Write or Edit)" "grep -q '^tools: ' '$A' && ! grep '^tools: ' '$A' | grep -qE 'Write|Edit'"
  check "agent $agent: never edits, reports only" "grep -qi 'never edit' '$A'"
  check "agent $agent: report format with BLOCKER, SUGGESTION and VERDICT" "grep -q 'BLOCKER' '$A' && grep -q 'SUGGESTION' '$A' && grep -q 'VERDICT' '$A'"
  check "agent $agent: a skill calls it and falls back when it can't start" \
    "grep -rq '\`$agent\`' '$PKG/.apm/skills' && grep -rq '.claude/agents/$agent.md' '$PKG/.apm/skills'"
done
check "apm.yml declares MIT license" "grep -qx 'license: MIT' '$PKG/apm.yml'"
check "apm.yml does not restrict targets" "! grep -q '^targets:' '$PKG/apm.yml'"
R="$PKG/.apm/instructions/coding.instructions.md"
check "coding rule exists and applies everywhere (no applyTo)" "[ -f '$R' ] && ! grep -q '^applyTo:' '$R'"
check "coding rule: spec first, then a failing test, then code" "grep -qi 'revise the spec first' '$R' && grep -qi 'failing test' '$R'"
check "coding rule: simplest working implementation" "grep -qi 'simplest working implementation' '$R'"
check "coding rule: nothing speculative" "grep -qi \"can't happen\" '$R'"
check "coding rule: validate untrusted input at boundaries" "grep -qi 'boundar' '$R' && grep -qi 'untrusted' '$R'"
check "coding rule: never commit secrets" "grep -qi 'never commit secrets' '$R' && grep -qi 'environment variables' '$R'"
check "coding rule: least privilege" "grep -qi 'least privilege' '$R'"

echo "== workflow rules"
S="$PKG/.apm/skills"
T="$S/spec/assets/spec-template.md"
C="$S/bootstrap/assets/constitution.md"
P="$PKG/.apm/instructions/pdlc.instructions.md"
# project-agnostic rules live in the package, the constitution holds project facts
check "pdlc rule exists and applies everywhere (no applyTo)" "[ -f '$P' ] && ! grep -q '^applyTo:' '$P'"
check "pdlc rule: order of authority, highest first" \
  "[ \"\$(sed -n '/^## Order of authority/,/^## [^O]/p' '$P' | grep -oE '^[0-9]+\. \*\*[^*]+\*\*' | sed 's/^[0-9]*\. //' | tr -d '*' | paste -sd'|' -)\" = 'Package rules|Constitution|Glossary|Component specs|Capability specs|Tests|Code' ]"
check "pdlc rule: the higher layer wins; a lower one never changes a higher one" \
  "grep -qi 'higher one wins' '$P' && grep -qi 'never changes a higher' '$P'"
check "pdlc rule: plans, findings and retros have no authority" "grep -qi 'no authority' '$P' && grep -qi 'plans' '$P'"
check "pdlc rule: constitution may add or tighten, never contradict" "grep -qi 'tighten' '$P' && grep -qi 'contradict' '$P'"
check "pdlc rule: shared principles" \
  "grep -qi 'fixed forward' '$P' && grep -qi 'tracker holds findings' '$P' && grep -q 'glossary.md' '$P' && grep -qi 'small steps' '$P' && grep -qi 'humans decide' '$P' && grep -qi '/retro' '$P'"
check "pdlc rule: base definition of done" "grep -q '^## Definition of done' '$P'"
check "pdlc rule: default spec limits the constitution can override" "grep -qi 'spec limits' '$P'"
check "constitution: no shared principles left in it" \
  "! grep -qi 'fixed forward' '$C' && ! grep -qi 'small steps' '$C' && ! grep -qE '^## (Order of authority|Principles|Definition of done)\$' '$C'"
check "constitution: points to the pdlc rule and may only add or tighten" \
  "grep -q '.claude/rules/pdlc.md' '$C' && grep -qi 'tighten' '$C' && grep -qi 'contradict' '$C'"
check "constitution: project principles and extra done items" \
  "grep -q '^## Project principles' '$C' && grep -q '^## Definition of done: additions' '$C'"
check "coding rule points to the order of authority" "grep -q 'pdlc.md' '$R'"
check "specs rule points to the order of authority" "grep -q 'pdlc.md' '$PKG/.apm/instructions/specs.instructions.md'"
check "specs README shows the order of authority" "grep -qi 'order of authority' '$S/bootstrap/assets/specs-readme.md' && grep -q 'pdlc.md' '$S/bootstrap/assets/specs-readme.md'"
check "/build checks the base and project definition of done" "grep -q 'pdlc.md' '$S/build/SKILL.md'"
check "/retro proposes package changes for shared rules" "grep -q 'pdlc.md' '$S/retro/SKILL.md' && grep -qi 'package' '$S/retro/SKILL.md'"
check "spec-reviewer flags conflicts with a higher layer" "grep -qi 'higher layer' '$PKG/.apm/agents/spec-reviewer.agent.md'"
check "acceptance-reviewer flags tests that contradict the spec" \
  "grep -qi 'contradict' '$PKG/.apm/agents/acceptance-reviewer.agent.md' && grep -q 'pdlc.md' '$PKG/.apm/agents/acceptance-reviewer.agent.md'"
check "spec template heading names its kind" "head -1 '$T' | grep -q '^# Capability NNN: '"
check "component template heading names its kind" "head -1 '$S/spec/assets/component-template.md' | grep -q '^# Component: '"
check "/bootstrap offers to slim a constitution that still has the shared principles" \
  "grep -qi 'shared principles' '$S/bootstrap/SKILL.md'"
check "README lists the pdlc rule" "grep -q '\`pdlc\`' '$PKG/README.md'"
# issue tracker: the home of tasks, history and open problems
check "constitution records an issue tracker" "grep -q '^- \*\*Issue tracker:\*\*' '$C'"
check "/bootstrap asks for an issue tracker for findings only, and none is fine" \
  "grep -qi 'issue tracker' '$S/bootstrap/SKILL.md' && grep -qi 'only for findings' '$S/bootstrap/SKILL.md'"
check "spec template has no Tasks section" "! grep -q '^## Tasks' '$T'"
check "spec template has no Changelog section" "! grep -q '^## Changelog' '$T'"
check "spec template has no Open findings section" "! grep -q '^## Open findings' '$T'"
check "no skill or rule refers to a Changelog section" "! grep -rq 'Changelog' '$PKG/.apm'"
check "specs rule forbids tasks and changelog in specs" \
  "grep -qi 'no tasks, changelog' '$PKG/.apm/instructions/specs.instructions.md'"
check "/spec writes one plan per change in specs/plans/, its tasks as a checklist" \
  "grep -q 'specs/plans/' '$S/spec/SKILL.md' && grep -qi 'checklist' '$S/spec/SKILL.md' && ! grep -qi 'file the issue' '$S/spec/SKILL.md'"
check "/spec looks for duplicates in unmerged plans and open findings" \
  "grep -qi 'duplicate' '$S/spec/SKILL.md' && grep -qi 'unmerged' '$S/spec/SKILL.md' && grep -qi 'open .finding' '$S/spec/SKILL.md'"
check "/spec amends the plan of an unmerged branch that already covers the change" "grep -qi 'amend' '$S/spec/SKILL.md'"
I="$S/spec/assets/plan-template.md"
check "plan template exists and is linked from /spec; the issue template is gone" \
  "[ -f '$I' ] && grep -q '](assets/plan-template.md)' '$S/spec/SKILL.md' && [ ! -e '$S/spec/assets/issue-template.md' ]"
for section in "Goal" "Acceptance criteria" "Decisions" "Where to work" "How to work" "Tasks" "Definition of done" "Out of scope"; do
  check "plan template has a '$section' section" "grep -q '^## $section' '$I'"
done
# A plan points to the spec change by criterion id, instead of copying the spec: the
# spec on the plan's branch is the one source of each criterion.
check "plan is enough for a subagent, together with the spec on its branch" \
  "grep -qi 'subagent' '$S/spec/assets/plan-template.md' && grep -qi 'spec on the same branch' '$S/spec/assets/plan-template.md' && ! grep -qi 'verbatim' '$S/spec/SKILL.md'"
check "plan template lists criteria and decisions by id, without copying their text" \
  "grep -q '(added|changed|removed)' '$I' && ! grep -q 'Given' '$I' && ! grep -qi 'copied' '$I'"
check "plan template: git show on the commit that added the plan gives the old wording" "grep -q 'git show' '$I'"
check "plan template points to the coding rule instead of repeating it" \
  "grep -q 'coding.md' '$I' && ! grep -qi 'least privilege' '$I' && ! grep -qi 'untrusted' '$I'"
check "/spec commits the plan and opens a draft pull request without asking first" \
  "! grep -qi 'before filing' '$S/spec/SKILL.md' && grep -q 'gh pr create --draft' '$S/spec/SKILL.md'"
# The trace reads pull requests and filed issues from the gh calls in the log, so no
# skill writes a line for them.
check "no skill writes a Pull request: or Filed: line" "! grep -rqE 'Pull request: <|Filed: <' '$S'"
check "trace: no gh or issue.py patterns; plans and records instead" "! grep -q 'gh issue\\|gh pr create\\|issue\\.py' '$S/retro/scripts/trace.py' && grep -q 'plan.committed' '$S/retro/events.md' && grep -q 'build.recorded' '$S/retro/events.md'"
check "/spec and /build need no tracker" "! grep -qi 'no issue tracker' '$S/spec/SKILL.md' '$S/build/SKILL.md'"
check "/build takes its work from plans on unmerged spec branches and ticks their checklists" \
  "grep -q 'specs/plans/' '$S/build/SKILL.md' && grep -qi 'checklist' '$S/build/SKILL.md' && ! grep -qi 'open issues labelled' '$S/build/SKILL.md'"
check "/build notes open problems on Finding: lines and files no issue" \
  "grep -q 'Finding: <' '$S/build/SKILL.md' && ! grep -qi 'file it once they agree' '$S/build/SKILL.md' && ! grep -q 'gh issue' '$S/build/SKILL.md'"
check "/retro files the round's findings in one batch, after showing them, each titled with its capability" \
  "grep -qi 'one batch' '$S/retro/SKILL.md' && grep -q '<NNN-slug>: ' '$S/retro/SKILL.md' && grep -q 'component <name>: ' '$S/retro/SKILL.md'"
check "fix forward: skills mention reopening only to forbid it" "! grep -rhi 'reopen' '$S' | grep -qvi 'never reopen'"
check "fix forward: /spec files new work for changed criteria" "grep -qi 'fixed forward' '$S/spec/SKILL.md'"
check "/build reports spec gaps no plan covers" "grep -qi 'no plan covers' '$S/build/SKILL.md'"
check "/retro reads the work merged since the last retro from git" "grep -qi 'since the last retro' '$S/retro/SKILL.md' && grep -q 'git log' '$S/retro/SKILL.md' && ! grep -qi 'closed since' '$S/retro/SKILL.md'"
check "definition of done: every task in the plan, and the record" "grep -qi 'every task in the plan' '$P' && grep -qi 'record' '$P'"
check "specs rule: specs/plans/ is the one place for tasks" "grep -q 'specs/plans/' '$PKG/.apm/instructions/specs.instructions.md'"
check "the link checker's --size ignores plans" "grep -q '\"plans\"' '$S/spec/scripts/check_specs.py'"
check "nothing refers to idea.md or labels other than finding any more" "! grep -rq 'idea.md' '$PKG/.apm' && ! grep -rq 'spec:NNN-slug' '$PKG/.apm' && ! grep -rq 'component:<name>' '$PKG/.apm'"
# glossary, user journey, implementation, shared components
G="$S/bootstrap/assets/glossary.md"
K="$S/spec/assets/component-template.md"
SR="$PKG/.apm/instructions/specs.instructions.md"
check "glossary template exists with the three entry types" \
  "[ -f '$G' ] && grep -qi 'domain term' '$G' && grep -qi 'actor' '$G' && grep -qi 'component' '$G'"
check "/bootstrap creates specs/glossary.md from the template" \
  "grep -q 'specs/glossary.md' '$S/bootstrap/SKILL.md' && grep -q '](assets/glossary.md)' '$S/bootstrap/SKILL.md'"
check "spec template has a User journey section" "grep -q '^## User journey' '$T'"
check "spec template has an Implementation section instead of Plan" \
  "grep -q '^## Implementation' '$T' && ! grep -q '^## Plan' '$T'"
check "spec template points to the glossary" "grep -q 'glossary.md' '$T'"
check "component template exists and is linked from /spec" \
  "[ -f '$K' ] && grep -q '](assets/component-template.md)' '$S/spec/SKILL.md'"
for section in "Purpose" "Interface" "Guarantees" "Decisions" "Implementation" "Used by"; do
  check "component template has a '$section' section" "grep -q '^## $section' '$K'"
done
check "/spec proposes missing glossary entries" "grep -qi 'propose' '$S/spec/SKILL.md' && grep -q 'glossary.md' '$S/spec/SKILL.md'"
check "/spec extracts a component only for a second capability" "grep -qi 'second capability' '$S/spec/SKILL.md'"
check "/spec revises the component spec first and checks dependents" \
  "grep -qi 'component spec first' '$S/spec/SKILL.md' && grep -q 'Used by' '$S/spec/SKILL.md'"
check "/spec validates after every edit" "grep -q '^## Validate' '$S/spec/SKILL.md'"
check "/spec validates journey-to-criteria links" "grep -qi 'journey step' '$S/spec/SKILL.md'"
check "specs rule: use glossary terms, never define them in specs" \
  "grep -q 'glossary.md' '$SR' && grep -qi 'never define' '$SR'"
check "specs rule: don't restate component behaviour" "grep -qi 'restate' '$SR'"
check "pdlc rule: default line limit 400" "grep -q '\*\*400\*\* lines' '$P'"
check "plan template sends the reader to the glossary instead of copying terms" \
  "! grep -q '^## Terms' '$I' && grep -q 'glossary.md' '$I'"
check "/build reads the component specs its plan names" "grep -qi 'component spec' '$S/build/SKILL.md'"
check "/idea uses glossary terms" "grep -q 'glossary.md' '$S/idea/SKILL.md'"
# plain language
check "specs rule: plain language, active voice, one idea per sentence" \
  "grep -qi 'plain language' '$SR' && grep -qi 'active voice' '$SR' && grep -qi 'one idea per sentence' '$SR'"
check "specs rule: no churn narrative, with the word list" \
  "grep -qi 'churn' '$SR' && grep -qi 'previously' '$SR' && grep -qi 'no longer' '$SR' && grep -qi 'we decided' '$SR'"
check "specs rule: no jargon; needed terms go in the glossary" "grep -qi 'jargon' '$SR'"
check "specs rule: code names allowed in Implementation" "grep -qi 'code names' '$SR'"
check "specs rule: Decisions may name rejected options" "grep -qi 'rejected options' '$SR'"
check "/spec validates language" "grep -qE '^[0-9]+\. \*\*Language:\*\*' '$S/spec/SKILL.md'"
check "/spec writes plans in plain language too" "grep -qi 'plain language' '$S/spec/SKILL.md'"
# what a criterion covers: decisions in the spec, examples in tests
check "specs rule: a human decision goes in the spec, its consequences only in tests" \
  "grep -qi 'human decision' '$SR' && grep -qi 'only in tests' '$SR'"
check "specs rule: error behaviour that is a product choice is a criterion" "grep -qi 'error behaviour' '$SR'"
check "specs rule: no criteria for internal errors that can't happen" "grep -qi \"can't happen\" '$SR'"
check "spec template: examples and edge cases go in tests" "grep -qi 'edge cases go in tests' '$T'"
check "/spec flags criteria that read like test cases" "grep -qE '^[0-9]+\. \*\*Criteria:\*\*' '$S/spec/SKILL.md' && grep -qi 'test cases' '$S/spec/SKILL.md'"
check "/build: one criterion may need several tests, each named with its id" \
  "grep -qi 'several tests' '$S/build/SKILL.md' && grep -qi 'criterion id' '$S/build/SKILL.md'"
# reviewer agents
check "pdlc rule: independent review before filing and closing" \
  "grep -qi 'independent review' '$P' && grep -qi 'reasoning' '$P'"
check "pdlc rule: reviews only at their steps or on request; constitution may add, never remove" \
  "grep -qi 'or when the user asks' '$P' && grep -qi 'never remove' '$P'"
check "pdlc rule: hand-edited specs are reviewed at the next /spec" "grep -qi 'by hand' '$P'"
# maintainer rule for agents (lives in the monorepo, not the package)
MR="$PKG/../.claude/rules/package-agents.md"
check "maintainer rule for agents exists, scoped to agent files" "[ -f '$MR' ] && grep -q 'bootstrap/.apm/agents/' '$MR' && grep -q '^paths:' '$MR'"
check "maintainer rule: when an agent is worth it, and what stays in the main session" \
  "grep -qi 'anchored' '$MR' && grep -qi 'main session' '$MR'"
check "maintainer rule: conventions" \
  "grep -qi 'read-only' '$MR' && grep -q 'VERDICT' '$MR' && grep -qi 'fallback' '$MR' && grep -q 'install.test.sh' '$MR'"
check "maintainer rule: one caller, or an explicit user request" "grep -qi 'user explicitly asks' '$MR'"
check "root CLAUDE.md points to the maintainer rule" "grep -q '.claude/rules/package-agents.md' '$PKG/../CLAUDE.md'"
check "README links to the maintainer rule" "grep -q 'package-agents.md' '$PKG/README.md'"
SA="$PKG/.apm/agents/spec-reviewer.agent.md"; AA="$PKG/.apm/agents/acceptance-reviewer.agent.md"
check "spec-reviewer: glossary meaning and restated components" "grep -qi 'glossary' '$SA' && grep -qi 'restate' '$SA'"
check "spec-reviewer: criteria that read like test cases" "grep -qi 'test cases' '$SA'"
check "spec-reviewer: language rules" "grep -qi 'plain language' '$SA' && grep -qi 'churn' '$SA' && grep -qi 'jargon' '$SA'"
check "spec-reviewer: the plan is self-contained, judged before reading the specs" "grep -qi 'self-contained' '$SA' && grep -qi 'before reading' '$SA'"
check "acceptance-reviewer: tests prove each criterion" "grep -qi 'prove' '$AA' && grep -qi 'criterion' '$AA'"
check "spec-reviewer: the plan lists every criterion the change adds, changes or removes, by its id" \
  "grep -qi 'adds, changes or removes' '$SA' && ! grep -qi 'copied' '$SA'"
check "acceptance-reviewer: reads each criterion's wording in the spec on the branch" "grep -qi 'spec on the branch' '$AA'"
check "/build reads the criteria in the spec on its branch" "grep -qi 'spec on its branch' '$S/build/SKILL.md'"
check "pdlc rule: a plan points to a spec change, it isn't a copy" \
  "! grep -qi 'copy of the spec' '$P' && grep -qi 'points to' '$P'"
# Workarounds: what /build had to get around is written down where /retro reads it.
check "/build notes each workaround when it happens and lists them in the record" \
  "grep -qi 'workaround' '$S/build/SKILL.md' && grep -qi 'when it happens' '$S/build/SKILL.md' && grep -q 'Workarounds' '$S/build/SKILL.md'"
check "/retro reads the records' Workarounds and proposes a fix for recurring ones" \
  "grep -q 'Workarounds' '$S/retro/SKILL.md' && grep -qi 'more than one change' '$S/retro/SKILL.md' && grep -q '^## Workarounds' '$S/retro/assets/retro-template.md'"
check "plan template: the record lists the workarounds" "grep -i 'record' '$I' | grep -qi 'workarounds'"
check "e2e: every build record has Review, Process and Workarounds lines" \
  "grep -q '^check_build_record()' '$PKG/tests/e2e.sh' && grep -A4 '^check_build_record()' '$PKG/tests/e2e.sh' | grep -q 'Workarounds' && grep -q 'build-record' '$PKG/tests/scenarios/04-small.md'"
# The size, checked independently before committing: the plan records it and the
# spec-reviewer compares it with the measure on the diff.
# The plan template's comments say what goes in each section; /spec doesn't restate them.
check "/spec drafts the plan from the template's comments, without restating them" \
  "[ \"\$(sed -n '/^2\. \*\*Draft the plan\*\*/,/^3\. /p' '$S/spec/SKILL.md' | grep -c '^   - ')\" = 0 ] && grep -q 'latest size line' '$S/spec/assets/plan-template.md' && grep -qi 'tests of criteria that changed or were removed' '$S/spec/assets/plan-template.md'"
check "/spec's Validate lists only the checks the script can't make" "! grep -q '^2\. \*\*Journey:\*\*' '$S/spec/SKILL.md' && ! grep -q '^4\. \*\*Implementation:\*\*' '$S/spec/SKILL.md'"
check "plan template has a Size line" "grep -q '^- \*\*Size:\*\*' '$I'"
check "/spec fills in the plan's Size line from its size line" "grep -q 'Size:\*\* <small|full> — <why, as on the latest size line' '$S/spec/assets/plan-template.md'"
check "spec-reviewer: measures the change with --size and blocks a size smaller than the measure" \
  "grep -q 'check_specs.py --size' '$SA' && grep -q '\`size\`' '$SA' && grep -qi 'smaller than' '$SA'"
RV="$PKG/tests/reviewer.py"
check "reviewer test: runs the spec-reviewer agent itself, read-only and isolated" \
  "grep -q -- '--agent' '$RV' && grep -q 'disallowedTools' '$RV' && grep -q 'setting-sources' '$RV' && grep -q 'strict-mcp-config' '$RV'"
check "reviewer test: a decision change called small is blocked, and the same change called full isn't" \
  "grep -qx '+size' '$PKG/tests/reviewer/cases/decision-called-small/expect' && grep -qx -- '-size' '$PKG/tests/reviewer/cases/decision-called-full/expect'"
check "CLAUDE.md says when to run the reviewer test" "grep -q 'reviewer.py' '$PKG/../CLAUDE.md'"
check "reviewer test runs the acceptance-reviewer on built work, with a proof case; CLAUDE.md and README say so" \
  "grep -q 'acceptance-reviewer' '$RV' && grep -q '^+proof' '$PKG/tests/reviewer/cases/test-cannot-fail/expect' && grep 'reviewer.py' '$PKG/../CLAUDE.md' | grep -q 'acceptance-reviewer' && grep 'reviewer.py' '$PKG/README.md' | grep -q 'acceptance-reviewer'"
check "acceptance-reviewer: catches tests that can't fail (not run, mocked, copied expected values)" \
  "grep -qi 'never ran' '$AA' && grep -qi 'mock' '$AA' && grep -qi 'copied' '$AA'"
check "acceptance-reviewer: coding rule" \
  "grep -qi 'simplest' '$AA' && grep -qi \"can't happen\" '$AA' && grep -qi 'untrusted' '$AA' && grep -qi 'secrets' '$AA' && grep -qi 'least privilege' '$AA'"
check "reviewers handle a direct request with no plan" "grep -qi 'no plan' '$SA' && grep -qi 'no plan' '$AA'"
check "spec-reviewer reads the plan from the branch, not from its prompt, under the rule plan" \
  "grep -q 'git diff -- specs/' '$SA' && ! grep -qi 'full text of the drafted issue' '$SA' && grep -q '\`plan\`' '$SA' && ! grep -q '\`issue\`' '$SA'"
check "acceptance-reviewer checks the work against the plan" "grep -q 'specs/plans/' '$AA' && ! grep -qi 'issue text' '$AA'"
check "acceptance-reviewer: definition of done" "grep -qi 'definition of done' '$AA'"
check "/spec asks spec-reviewer before showing the draft" "grep -q 'spec-reviewer' '$S/spec/SKILL.md'"
check "both reviews ask again after fixing and stop after two rounds (package-agents: a fixed number of rounds)" \
  "grep 'spec-reviewer. agent' '$S/spec/SKILL.md' | grep -q 'ask the agent again' && grep 'spec-reviewer. agent' '$S/spec/SKILL.md' | grep -q 'After two rounds, stop' && grep -q 'After two rounds, stop' '$S/build/SKILL.md'"
check "/build asks acceptance-reviewer before closing" "grep -q 'acceptance-reviewer' '$S/build/SKILL.md'"
check "skills review by hand when the agent can't start" \
  "grep -qi 'do the review yourself' '$S/spec/SKILL.md' && grep -qi 'do the review yourself' '$S/build/SKILL.md'"
check "/build puts the review result in the record" "grep -qi 'review result' '$S/build/SKILL.md'"
check "/retro reads review results" "grep -qi 'review result' '$S/retro/SKILL.md'"
check "README lists the agents" "grep -q 'spec-reviewer' '$PKG/README.md' && grep -q 'acceptance-reviewer' '$PKG/README.md'"
# cross-spec link checker
CK="$S/spec/scripts/check_specs.py"
check "link checker ships with the spec skill" "[ -x '$CK' ] || [ -f '$CK' ]"
check "link checker's own tests pass" "python3 -m unittest discover -s '$PKG/tests' -p 'test_*.py' >/dev/null 2>&1"
check "/spec runs the link checker in Validate" "grep -q 'scripts/check_specs.py' '$S/spec/SKILL.md'"
check "/spec checks by hand when Python is missing" "grep -qi 'python' '$S/spec/SKILL.md' && grep -qi 'by hand' '$S/spec/SKILL.md'"
check "/build runs the link checker before starting" "grep -q 'check_specs.py' '$S/build/SKILL.md'"
check "/retro runs the link checker as a health check" "grep -q 'check_specs.py' '$S/retro/SKILL.md'"
# Permission rules ship with the package, so a user isn't prompted for every
# command the skills run and e2e tests the same rules a user gets.
check "/bootstrap shows the permission rules and adds them to .claude/settings.json once the user agrees" \
  "grep -q 'scripts/permissions.py' '$S/bootstrap/SKILL.md' && grep -q '.claude/settings.json' '$S/bootstrap/SKILL.md' && grep -q -- '--write' '$S/bootstrap/SKILL.md'"
check "/bootstrap may write .claude/settings.json (Rules list)" \
  "sed -n '/^## Rules/,\$p' '$S/bootstrap/SKILL.md' | grep -q 'settings.json'"
check "/build ticks the plan's boxes and commits them; the issue helper is gone" \
  "grep -qi 'tick' '$S/build/SKILL.md' && ! grep -q 'issue.py' '$S/build/SKILL.md' && [ ! -e '$S/build/scripts/issue.py' ]"
check "README says the package adds permission rules" "grep -q 'settings.json' '$PKG/README.md'"
# the records in git
check "/spec's commit message has Size, Spec review and Plan lines" \
  "grep -q 'Spec review: <' '$S/spec/SKILL.md' && grep -q 'Plan: specs/plans/' '$S/spec/SKILL.md'"
check "/build finds the spec change as the commit that added its plan" "grep -qi 'commit that added the plan' '$S/build/SKILL.md'"
check "/build makes its record only when every box is ticked" "grep -qi 'every box' '$S/build/SKILL.md'"
check "/build's last commit deletes the plan and carries the record" \
  "grep -qi 'deletes the plan' '$S/build/SKILL.md' && grep -q 'Review: <' '$S/build/SKILL.md' && grep -q 'Findings:' '$S/build/SKILL.md'"
check "pdlc rule: the record of a change is /build's last commit" "grep -qi 'last commit' '$P' && grep -qi 'record' '$P'"
# A test that passes at once is kept, not proved by breaking the code: the
# acceptance reviewer checks that every test would fail without its behaviour.
check "idea template asks for an assumed answer per open question" \
  "grep -q 'Assumed for now' '$S/idea/assets/idea-template.md' && grep -q 'Assumed for now' '$S/idea/SKILL.md'"
# TDD and checks
check "pdlc rule: on divergence, revise the spec first" \
  "grep -qi 'revise the spec first' '$P' && ! grep -qi 'fix one of them' '$P'"
check "the coding rule carries the boundary, secrets and least-privilege rules the issue points to" \
  "grep -qi 'untrusted' '$PKG/.apm/instructions/coding.instructions.md' && grep -qi 'secrets' '$PKG/.apm/instructions/coding.instructions.md' && grep -qi 'least privilege' '$PKG/.apm/instructions/coding.instructions.md'"
check "definition of done: lint/typecheck only if configured" "grep -qi 'lint and typecheck pass, if configured' '$P'"
check "/build: lint/typecheck only if configured" "grep -qi 'lint and typecheck, if configured' '$S/build/SKILL.md'"
# decisions
check "spec template has a Decisions section" "grep -q '^## Decisions' '$T'"
check "/spec records decisions with a reason" "grep -q 'Decisions' '$S/spec/SKILL.md' && grep -qi 'reason' '$S/spec/SKILL.md'"
check "specs rule keeps Decisions current" "grep -q 'Decisions' '$PKG/.apm/instructions/specs.instructions.md'"
# long-lived capability specs
check "pdlc rule: specs describe a capability's current state, indefinitely" \
  "grep -qi 'current behaviour' '$P' && grep -qi 'capability' '$P'"
check "constitution sets spec size limits" "grep -q '^## Spec limits' '$C'"
check "/spec checks limits and proposes a split" \
  "grep -q 'Spec limits' '$S/spec/SKILL.md' && grep -qi 'propose splitting' '$S/spec/SKILL.md'"
check "/idea starts the plan and /spec turns it into the plan" "grep -q 'specs/plans/' '$S/idea/SKILL.md' && grep -qi 'idea. started' '$S/spec/SKILL.md'"
check "/idea adds to an existing capability before creating a folder" "grep -qi 'existing capability' '$S/idea/SKILL.md'"
check "/retro writes dated files under retros/" "grep -q 'retros/YYYY-MM-DD' '$S/retro/SKILL.md'"
check "/retro promotes cross-capability decisions to the constitution" "grep -qi 'promote' '$S/retro/SKILL.md'"
check "spec template states it holds current state only" "grep -qi 'current state' '$T'"
# grill-me: one interview method, used at three points in the lifecycle
GR="$PKG/.apm/instructions/grill.instructions.md"
IT="$S/idea/assets/idea-template.md"
check "grill rule exists, scoped to specs/** (not always on)" \
  "[ -f '$GR' ] && grep -q '^applyTo: \"specs/\*\*\"' '$GR'"
check "grill rule: one question at a time, each with a recommended answer" \
  "grep -qi 'one question at a time' '$GR' && grep -qi 'recommended answer' '$GR'"
check "grill rule: keeps a visible list of open branches" "grep -qi 'open branches' '$GR'"
check "grill rule: checks the repo, constitution and glossary before asking" \
  "grep -qi 'before asking' '$GR' && grep -q 'constitution.md' '$GR' && grep -q 'glossary.md' '$GR'"
check "grill rule: proposes glossary entries for new terms during the interview" \
  "grep -qi 'new term' '$GR' && grep -qi 'propose' '$GR'"
check "grill rule: stops when no branch is open, each answered or deferred by the user" \
  "grep -qi 'no branch is open' '$GR' && grep -qi 'deferred' '$GR'"
check "grill rule: deferred branches keep options and an assumed answer" \
  "grep -q 'Open questions' '$GR' && grep -q 'Assumed for now' '$GR'"
check "grill rule: headless runs settle each branch with its recommended answer" \
  "grep -qi 'headless' '$GR' && grep -q 'Assumed (headless)' '$GR'"
check "README workflow diagram shows the size decision and both reviewer subagents" \
  "sed -n '/^\\\`\\\`\\\`mermaid/,/^\\\`\\\`\\\`\$/p' '$PKG/README.md' | grep -q 'Size of the change' && sed -n '/^\\\`\\\`\\\`mermaid/,/^\\\`\\\`\\\`\$/p' '$PKG/README.md' | grep -q 'spec-reviewer' && sed -n '/^\\\`\\\`\\\`mermaid/,/^\\\`\\\`\\\`\$/p' '$PKG/README.md' | grep -q 'acceptance-reviewer'"
check "README lists the grill rule" "grep -q '\`grill\`' '$PKG/README.md'"
# grounding: /bootstrap interviews principles and glossary
check "/bootstrap runs a grounding interview with the grill rule" \
  "grep -q '.claude/rules/grill.md' '$S/bootstrap/SKILL.md' && grep -qi 'grounding interview' '$S/bootstrap/SKILL.md'"
check "/bootstrap no longer leaves project principles empty by default" \
  "! grep -qi 'Leave \*\*Project principles\*\*' '$S/bootstrap/SKILL.md'"
# domain: /idea interviews the problem space
check "/idea runs a domain interview with the grill rule" \
  "grep -q '.claude/rules/grill.md' '$S/idea/SKILL.md' && grep -qi 'domain interview' '$S/idea/SKILL.md'"
check "/idea interview covers actors, inputs, outputs, edge cases and error states" \
  "grep -qi 'actors' '$S/idea/SKILL.md' && grep -qi 'inputs' '$S/idea/SKILL.md' && grep -qi 'outputs' '$S/idea/SKILL.md' && grep -qi 'edge cases' '$S/idea/SKILL.md' && grep -qi 'error states' '$S/idea/SKILL.md'"
check "/idea has no cap on questions" "! grep -qi 'at most three questions' '$S/idea/SKILL.md'"
check "/idea still sends the user to /bootstrap when the files are missing" "grep -q '/bootstrap' '$S/idea/SKILL.md'"
check "/idea grounds first when principles or glossary entries are empty" \
  "grep -qi 'grounding interview' '$S/idea/SKILL.md'"
check "/idea writes constitution or glossary only after the user confirms" \
  "grep -A3 '^## Rules' '$S/idea/SKILL.md' | grep -q 'constitution.md' && grep -A3 '^## Rules' '$S/idea/SKILL.md' | grep -q 'glossary.md' && grep -A3 '^## Rules' '$S/idea/SKILL.md' | grep -qi 'confirm'"
check "/idea leaves build questions to /spec" \
  "grep -qi 'no solution design' '$S/idea/SKILL.md' && grep -qi 'architecture' '$S/idea/SKILL.md' && grep -qi 'for /spec' '$S/idea/SKILL.md'"
check "idea template has a Domain section with the five parts" \
  "grep -q '^### Domain' '$IT' && ( for p in Actors Inputs Outputs 'Edge cases' 'Error states'; do grep -q \"\$p\" '$IT' || exit 1; done )"
# build: /spec interviews components, architecture and testability
check "/spec runs a build interview with the grill rule" \
  "grep -q '.claude/rules/grill.md' '$S/spec/SKILL.md' && grep -qi 'build interview' '$S/spec/SKILL.md'"
check "/spec writes the spec only once no branch is open" "grep -qi 'only once no branch is open' '$S/spec/SKILL.md'"
check "/spec Validate sends unsettled choices back to the interview" \
  "sed -n '/^## Validate/,/^## File the work/p' '$S/spec/SKILL.md' | grep -qi 'back to the interview'"
check "/spec review step sends BLOCKERs on unsettled choices back to the interview" \
  "grep -i 'spec-reviewer' '$S/spec/SKILL.md' | grep -qi 'back to the interview'"
# shared components (from e2e run 3: 002 copied 001's cut instead of extracting a component)
check "/spec may edit the capability specs listed under Used by" \
  "sed -n '/^## Rules/,\$p' '$S/spec/SKILL.md' | grep -q 'Used by'"
check "spec-reviewer flags behaviour copied from another capability instead of a component" \
  "grep -qi 'another capability' '$SA' && grep -qi 'shared component' '$SA'"
check "/spec build interview covers components, architecture and testability" \
  "grep -i 'build interview' '$S/spec/SKILL.md' | grep -qi 'components' && grep -i 'build interview' '$S/spec/SKILL.md' | grep -qi 'architecture' && grep -i 'build interview' '$S/spec/SKILL.md' | grep -qi 'testab'"

# size the process to the change: one definition, a quick call, then a check on the diff
check "pdlc rule defines the sizes of a change: wording, small, full" \
  "sed -n '/^## Size of a change/,/^## [^S]/p' '$P' | grep -q '\*\*Wording' && sed -n '/^## Size of a change/,/^## [^S]/p' '$P' | grep -q '\*\*Small' && sed -n '/^## Size of a change/,/^## [^S]/p' '$P' | grep -q '\*\*Full'"
check "pdlc rule: when unsure, full; the user can always ask for full" "grep -qi 'when unsure' '$P'"
check "pdlc rule: a component spec is sized like a capability: wording only is wording, any other change is full" \
  "sed -n '/^## Size of a change/,/^## [^S]/p' '$P' | grep -qi 'component spec'"
check "pdlc rule: the size is checked on the actual diff" "grep -q 'check_specs.py --size' '$P'"
check "/spec states the size first, checks it with --size, and switches to full if it grew" \
  "grep -q 'check_specs.py --size' '$S/spec/SKILL.md' && grep -qi 'state the size' '$S/spec/SKILL.md' && grep -qi 'switch to the full' '$S/spec/SKILL.md'"
check "/spec writes no plan for a wording change" "grep -qi 'wording change.*no plan' '$S/spec/SKILL.md'"
check "/idea sends a small change straight to /spec" "grep -qi 'small' '$S/idea/SKILL.md' && grep -q '/spec NNN <change>' '$S/idea/SKILL.md'"
# The size is stated on a fixed line first, so a test can read it and stop there.
check "pdlc rule: the size is stated first, on a line of its own: Size: <size> — <why>" \
  "grep -qF '\`Size: <wording|small|full> — <why>\`' '$P' && grep -qi 'before any interview question' '$P'"
check "/spec and /idea start with the size line" "grep -qi 'size line' '$S/spec/SKILL.md' && grep -qi 'size line' '$S/idea/SKILL.md'"
check "/spec writes the size line as a message of its own before any other step, not only in its summary" \
  "grep -q 'message of its own' '$S/spec/SKILL.md' && grep -qi 'final summary' '$S/spec/SKILL.md'"
check "/spec asks for the size line in the reading step and at the start of each path" \
  "grep -q 'then write the size line' '$S/spec/SKILL.md' && [ \"\$(grep -c '^- \*\*[A-Z][a-z]*:\*\* after the size line' '$S/spec/SKILL.md')\" = 3 ]"
check "/idea states the size line for a new capability too" "grep -qF 'Size: full — new capability' '$S/idea/SKILL.md'"
check "/spec states a new size line when --size measures larger" "grep -qF 'Size: full (was small)' '$S/spec/SKILL.md'"
check "e2e: the size checks read the /spec sessions' logs, not the final message" \
  "grep -q 'e2e_timing.py\" --sizes' '$PKG/tests/e2e.sh'"
check "e2e: checks that /spec's measured size agrees, or that it switched to the larger process" \
  "grep -q '^check_size_measured()' '$PKG/tests/e2e.sh' && grep -q 'size size-measured' '$PKG/tests/e2e.sh'"
check "grill rule: the interview's depth follows the size" "grep -qi 'size' '$GR' && grep -q 'pdlc.md' '$GR'"
# one source for each rule: specs.md states it, /spec and spec-reviewer point to it
check "specs rule owns the component rule, however small" "grep -qi 'however small' '$SR' && grep -qi 'black box' '$SR'"
for f in "$S/spec/SKILL.md" "$SA"; do
  n="$(basename "$(dirname "$f")")/$(basename "$f")"
  check "$n doesn't restate the churn word list" "! grep -q 'previously' '$f'"
  check "$n doesn't restate the test-case rule" "! grep -qiE 'differ(ing)? only in an input value' '$f'"
  check "$n doesn't restate the component rule" "! grep -qi 'however small' '$f' && ! grep -qi 'black box' '$f'"
  check "$n points to .claude/rules/specs.md for the rules" "grep -q '.claude/rules/specs.md' '$f'"
done

# one branch per spec change: spec and code land together, the user merges
IT2="$S/spec/assets/plan-template.md"
E2E="$PKG/tests/e2e.sh"
check "pdlc rule: the spec on the default branch describes built behaviour" "grep -qi 'default branch describes' '$P'"
check "pdlc rule: a spec change lives on its own spec/NNN- branch until its code merges" "grep -q 'spec/NNN-' '$P'"
check "pdlc rule: the skills never merge; the user does" "grep -qi 'never merge' '$P'"
check "pdlc rule: a second change to a capability stacks on its open branch" "grep -qi 'stack' '$P'"
check "pdlc rule: branch, commit, push and pull request without asking; the constitution may require asking" \
  "grep -qi 'without asking' '$P' && grep -qi 'constitution may require' '$P'"
check "pdlc rule: /spec opens a draft pull request that /build marks ready" "grep -qi 'draft pull request' '$P' && grep -qi 'ready' '$P'"
# The branch rules are written once, in the pdlc rule; the skills point to them.
check "finding unmerged branches, a plan's name and rebasing a stack are written only in the pdlc rule" \
  "[ \"\$(grep -l -- 'git branch -r --no-merged' '$P' '$S'/*/SKILL.md | wc -l | tr -d ' ')\" = 1 ] && [ \"\$(grep -l -- '--force-with-lease' '$P' '$S'/*/SKILL.md | wc -l | tr -d ' ')\" = 1 ] && grep -q -- '--force-with-lease' '$P' && grep -q 'The plan of branch' '$P' && ! grep -q 'The plan of branch\|The plan for branch' '$S/spec/SKILL.md' '$S/build/SKILL.md'"
check "pdlc rule: stacked pull requests merge in order; squash-merge breaks a stack" \
  "grep -qi 'merge them in order' '$P' && grep -qi 'squash' '$P'"
check "constitution records the merge method" "grep -qi 'merge method' '$C'"
check "/bootstrap records the merge method" "grep -qi 'merge method' '$S/bootstrap/SKILL.md'"
check "/bootstrap checks automatic head-branch deletion and asks before turning it on" \
  "grep -q 'delete_branch_on_merge' '$S/bootstrap/SKILL.md' && grep -qi 'ask before' '$S/bootstrap/SKILL.md'"
check "/build: a stacked pull request says which one to merge first" "grep -qi 'merge after' '$S/build/SKILL.md'"
check "constitution records whether pull requests are used" "grep -q '^- \*\*Pull requests:\*\*' '$C'"
check "/bootstrap records whether pull requests are used" "grep -q 'Pull requests' '$S/bootstrap/SKILL.md'"
check "/spec branches from the default branch, or stacks on an open branch for the capability" \
  "grep -q 'spec/NNN-' '$S/spec/SKILL.md' && grep -qi 'stack' '$S/spec/SKILL.md'"
check "/spec commits the spec and pushes before filing" "grep -qi 'commit the spec' '$S/spec/SKILL.md' && grep -qi 'push' '$S/spec/SKILL.md'"
check "/spec opens the pull request for a wording change" "grep -qi 'wording change.*pull request' '$S/spec/SKILL.md'"
check "no pending Spec change line any more" "! grep -rq 'not yet committed' '$PKG/.apm'"
check "plan template has no Branch, Spec change or Spec review line" "! grep -qE '^- \*\*(Branch|Spec change|Spec review):' '$IT2'"
check "/build works on the plan's branch" "grep -qi \"plan's branch\" '$S/build/SKILL.md'"
# Host-neutral: "pull request" is whatever the constitution's Pull requests line
# names (GitHub, GitLab merge requests, ...); gh is only the GitHub example.
check "pdlc rule: pull requests are opened and marked ready with the tool the constitution names" \
  "grep -q 'Pull requests\*\* line names' '$PKG/.apm/instructions/pdlc.instructions.md' && grep -q 'merge request' '$PKG/.apm/instructions/pdlc.instructions.md'"
check "skills name gh only as the GitHub example of a pull request or tracker step" \
  "! grep -hoE '(with|run|open[a-z ]*with) \\\`gh (pr|label|issue) [a-z]+' '$S'/*/SKILL.md | grep -q . && grep -q 'on GitHub, \\\`gh pr create --draft' '$S/spec/SKILL.md'"
check "/bootstrap reads the merge settings on GitHub and asks elsewhere" "grep -q 'On another host, ask' '$S/bootstrap/SKILL.md'"
check "/build updates /spec's draft pull request with the record and marks it ready" "grep -q 'gh pr ready' '$S/build/SKILL.md'"
check "/build without pull requests tells the user which branch to merge" "grep -i 'without pull requests' '$S/build/SKILL.md' | grep -qi 'merge'"
check "/build never merges" "grep -qi 'never merge' '$S/build/SKILL.md'"
check "/retro reads merged pull requests" "grep -qi 'merged' '$S/retro/SKILL.md'"
check "README workflow diagram shows the pull request and your merge" \
  "sed -n '/^\`\`\`mermaid/,/^\`\`\`\$/p' '$PKG/README.md' | grep -qi 'pull request' && sed -n '/^\`\`\`mermaid/,/^\`\`\`\$/p' '$PKG/README.md' | grep -qi 'you merge'"
check "e2e: /bootstrap may run git; later steps get git from the shipped rules" \
  "grep -q 'Bash(git:\*)' '$E2E' && grep -q '\"commit\", \"push\"' '$S/bootstrap/scripts/permissions.py'"
check "e2e: allows timeout, for test runs that could hang" "grep -q 'Bash(timeout:\*)' '$E2E'"
check "e2e: a later start removes the package's deployed files before reinstalling a changed skill" \
  "grep -q 'deployed_files' '$E2E'"
check "e2e: after /bootstrap, git and gh come from the project's settings, not the test's allowlist" \
  "grep -q 'SETUP_TOOLS' '$E2E' && ! grep -q 'Bash(gh:\*)' '$E2E' && ! grep -q 'Bash(python3:\*)' '$E2E'"
check "e2e: checks that /bootstrap wrote the permission rules" "grep -q 'settings.json' '$E2E'"
check "e2e: allows scripts in \$TMP with a glob (a :* prefix rule needs a whole word)" "grep -qF 'Bash(python3 \$TMP/*)' '$E2E'"
check "e2e: passes the project's rules with --settings (a fresh clone isn't a trusted workspace)" \
  "grep -q -- '--settings .claude/settings.json' '$E2E'"
check "e2e: expands a possibly empty array safely (macOS bash 3.2 with set -u)" \
  "grep -qF '\${settings[@]+' '$E2E'"
check "e2e: names each step's session log and reports blocked calls and on-the-fly scripts" \
  "grep -q -- '--session-id' '$E2E' && grep -q -- 'e2e_timing.py\" --incidents' '$E2E'"
# The run is a chain of scenarios, one file each; e2e.md says what each check is
# for and how to read a run. scenarios.py check keeps the three in step.
EM="$PKG/tests/e2e.md"
SD="$PKG/tests/scenarios"
check "e2e.md lists the scenarios, the checks, the reader's questions, the gaps and a run log" \
  "[ -f '$EM' ] && grep -q '^## Scenarios' '$EM' && grep -q '^## Checks' '$EM' && grep -q '^## Reading a run' '$EM' && grep -q '^## Not covered' '$EM' && grep -q '^## Run log' '$EM'"
check "scenarios are valid, chain into one full run, and every check has a row in e2e.md" \
  "python3 '$PKG/tests/scenarios.py' check '$E2E' '$EM'"
check "e2e.md links every scenario file" \
  "! for f in '$SD'/[0-9]*.md; do grep -q \"(scenarios/\$(basename \$f))\" '$EM' || echo missing; done | grep -q missing"
check "e2e: refuses to run with invalid scenarios" "grep -q '\"\$SCN\" check' '$E2E'"
check "e2e: checks each scenario's time budget, set by type of change" \
  "grep -q -- '--budgets \"\$PKG/tests/scenarios\"' '$E2E' && grep -q 'budget:' '$SD/01-new-capability.md' && grep -q 'budget:' '$SD/03-wording.md' && grep -q 'budget:' '$SD/04-small.md' && grep -q 'budget:' '$SD/06-shared-component.md' && ! grep -q 'budget:' '$SD/05-retro-001.md'"
# The selection test: many cheap cases, each stopped once the size line appears.
SEL="$PKG/tests/selection.py"
check "selection: cases list the state they start from, the request, the expected size and why" \
  "grep -q '^| Case | Starts from | Request | Expected | Why |' '$PKG/tests/selection.md'"
check "selection: runs each case read-only and isolated, and stops at the size line" \
  "grep -q 'stream-json' '$SEL' && grep -q 'disallowedTools' '$SEL' && grep -q 'setting-sources' '$SEL' && grep -q 'strict-mcp-config' '$SEL'"
check "selection: covers each size, a redirect from /idea and an unsure request" \
  "grep -q '| wording |' '$PKG/tests/selection.md' && grep -q '| small |' '$PKG/tests/selection.md' && grep -q '| full |' '$PKG/tests/selection.md' && grep -q '| /idea' '$PKG/tests/selection.md' && grep -qi 'unsure' '$PKG/tests/selection.md'"
check "CLAUDE.md says when to run the selection test" "grep -q 'selection.py' '$PKG/../CLAUDE.md'"
check "e2e: a stacked scenario outside the full run checks the second plan stacks on the first branch" \
  "grep -q '^in full run: no' '$PKG/tests/scenarios/08-stacked.md' && grep -q 'stacks-on' '$PKG/tests/scenarios/08-stacked.md' && grep -q '^check_stacks_on()' '$E2E'"
check "e2e: checks the size /spec states in every scenario that sets one" "grep -q 'check_size' '$E2E'"
# Each run keeps its outputs and a copy of its session logs in .ai-pdlc/runs/
# (gitignored); the clones stay outside this repo so its CLAUDE.md stays out.
check "the repo ignores .ai-pdlc/" "grep -qx '.ai-pdlc/' '$PKG/../.gitignore'"
check "e2e: keeps outputs in a run folder, the clone in a temp folder, and copies each session's logs" \
  "grep -q 'runs.py\" dir e2e' '$E2E' && grep -q 'mktemp -d' '$E2E' && grep -q 'runs.py\" save' '$E2E' && grep -q 'runs.py\" forget' '$E2E'"
check "selection and reviewer tests keep their reports and session logs in a run folder" \
  "grep -q 'runs.run_dir(\"selection\")' '$PKG/tests/selection.py' && grep -q 'runs.save' '$PKG/tests/selection.py' && grep -q 'runs.run_dir(\"reviewer\")' '$PKG/tests/reviewer.py' && grep -q 'runs.save' '$PKG/tests/reviewer.py'"
# Proposals are deleted once built: nothing may point at one that is gone.
check "every docs/proposals/ file the repo names exists" \
  "! (cd '$PKG/..' && git grep -hoE 'docs/proposals/[a-z0-9-]+\\.md' -- . ':!docs/proposals' | sort -u | while read -r f; do [ -f \"\$f\" ] || echo \"\$f\"; done | grep .)"
check "README gives the lasting reasons for the trace and the findings-only tracker" \
  "grep -q 'session log is the one record' '$PKG/README.md' && grep -q 'tracker holds only' '$PKG/README.md'"
# Traces: the events, and the evidence every rule names.
EV="$S/retro/events.md"
check "retro: events.md lists the trace's events and the events each path requires" \
  "grep -q '^## Events' '$EV' && grep -q '^## Required events' '$EV' && grep -q '^| Event | Source | Fields | Written by |' '$EV'"
check "e2e.md: every check names its evidence" "grep -q '^| Check | What must hold | Why | Evidence |' '$PKG/tests/e2e.md'"
check "trace: the extractor reads events.md's Required events for every skill" \
  "python3 -c \"import importlib.util as u; s=u.spec_from_file_location('t','$S/retro/scripts/trace.py'); m=u.module_from_spec(s); s.loader.exec_module(m); r=m.required(); assert {k for _, k in r} == {'bootstrap','idea','spec','build','retro'}, r\""
B="$S/build/SKILL.md"; R="$S/retro/SKILL.md"
check "/build states each test's red and green, and each workaround, on fixed lines the trace reads" \
  "grep -q 'Red: (AC' '$B' && grep -q 'passed at once —' '$B' && grep -q 'Green: (AC' '$B' && grep -q 'Workaround: <' '$B'"
check "/build's record has a Process line" "grep -q 'Process:' '$B' && grep -q 'Process' '$S/spec/assets/plan-template.md'"
check "/retro reads the trace summary and the Process lines, and says which it used" \
  "grep -q 'trace.py summary' '$R' && grep -q 'Process' '$R' && grep -qi 'which sources' '$R' && grep -q '^## Process' '$S/retro/assets/retro-template.md'"
check "/bootstrap turns the trace on by default, says what it holds, and how to opt out" \
  "grep -q 'trace_setup.py --write' '$S/bootstrap/SKILL.md' && grep -qi 'opt out' '$S/bootstrap/SKILL.md' && grep -q 'AI_PDLC_TRACE' '$S/bootstrap/SKILL.md' && grep -q 'trace_setup.py --off' '$S/bootstrap/SKILL.md'"
check "permission rules let /retro run the trace summary" "grep -q 'retro/scripts/trace.py' '$S/bootstrap/scripts/permissions.py'"
check "README explains the trace and how to opt out" "grep -q '.ai-pdlc/trace.jsonl' '$PKG/README.md' && grep -q 'AI_PDLC_TRACE' '$PKG/README.md'"
check "e2e: keeps the run's trace and checks each scenario's against the events its path requires" \
  "grep -q 'TRACE_PY=\"\$PKG/.apm/skills/retro/scripts/trace.py\"' '$E2E' && grep -q 'TRACE_PY\" extract' '$E2E' && grep -q 'check_trace_complete' '$E2E' && grep -q 'check_trace_recorded' '$E2E' && grep -q '| \`trace-complete\`' '$PKG/tests/e2e.md' && grep -q '| \`trace-recorded\`' '$PKG/tests/e2e.md'"
check "e2e: every build scenario checks the spec and build records, and a reader compares them with the trace" \
  "grep -A6 '^check_plan_committed()' '$E2E' | grep -q 'Spec review:' && grep -q '| \`build-record\`' '$PKG/tests/e2e.md' && grep -qi 'Process line agree with' '$PKG/tests/e2e.md' && ! grep -L 'plan-committed' \$(grep -l 'build-record' '$PKG'/tests/scenarios/*.md) | grep -q ."
check "trace: skill runs and reviews carry their tokens, /retro reports them, the e2e history keeps them" \
  "grep '^| .skill.run.' '$S/retro/events.md' | grep -q 'tokens' && grep '^| .review.' '$S/retro/events.md' | grep -q 'tokens' && grep -qi 'tokens' '$S/retro/SKILL.md' && grep -A4 '^## Process' '$S/retro/assets/retro-template.md' | grep -qi 'tokens' && grep -q 'step tokens' '$PKG/tests/e2e_timing.py' && grep -qi 'tokens' '$PKG/tests/e2e.md'"
check "trace coverage has no gaps" "python3 '$PKG/tests/trace_coverage.py' --strict >/dev/null"
check "trace coverage: every rule's evidence is a known event, or says what else it reads" \
  "python3 '$PKG/tests/trace_coverage.py' >/dev/null"
check "e2e: runs isolated from the user's own plugins, skills, settings and MCP servers" \
  "grep -q -- '--setting-sources project,local' '$E2E' && grep -q -- '--strict-mcp-config' '$E2E'"
check "e2e: history records total minutes, checks passed and each step's minutes" \
  "grep -q -- '--minutes' '$E2E' && grep -q -- '--checks' '$E2E'"
check "CLAUDE.md points to e2e.md for judging a run" "grep -q 'e2e.md' '$PKG/../CLAUDE.md'"
check "e2e: appends each run to a history file" "grep -q 'e2e-history.tsv' '$E2E' && grep -q -- '--history' '$E2E'"
check "e2e: merges open pull requests after each step, as the user would" "grep -q 'gh pr merge' '$E2E'"
check "e2e: --reset closes pull requests and deletes the skills' branches" \
  "grep -q 'gh pr close' '$E2E' && grep -q 'matching-refs/heads/' '$E2E' && grep -q 'spec/ pdlc/ retro/' '$E2E'"
check "e2e: expects every plan a scenario committed to be removed by a merged build record" "grep -q '^check_plan_removed()' '$E2E'"
check "e2e: the merge loop leaves draft pull requests for /build to mark ready" "grep -q 'isDraft' '$E2E' && grep -q '^check_all_merged()' '$E2E'"
check "e2e: checks read git, not issues, closing comments or labels" \
  "! grep -q 'check_closed_by_merge\\|check_review_result\\|check_workarounds\\|check_process_lines\\|check_component_label\\|check_no_new_issue\\|check_no_open_issues\\|issue_count' '$E2E'"
check "e2e: expects main not to move during a spec step" "grep -q 'main-moved' '$E2E'"

# consistency review fixes
AR="$PKG/.apm/agents/acceptance-reviewer.agent.md"
SRM="$S/bootstrap/assets/specs-readme.md"
# every skill commits its files on a branch; nothing is left uncommitted
check "pdlc rule: nothing reaches the default branch without the user's merge" "grep -qi \"without the user's merge\" '$P'"
check "/bootstrap commits on pdlc/bootstrap and opens a pull request" \
  "grep -q 'pdlc/bootstrap' '$S/bootstrap/SKILL.md' && grep -q 'gh pr create' '$S/bootstrap/SKILL.md' && ! grep -qi 'do not commit' '$S/bootstrap/SKILL.md'"
check "/idea commits the start of the plan on a spec/NNN- branch" "grep -q 'spec/NNN-' '$S/idea/SKILL.md' && grep -qi 'commit' '$S/idea/SKILL.md' && grep -q 'specs/plans/' '$S/idea/SKILL.md'"
check "/spec continues on a branch /idea started" "grep -qi 'continue on it' '$S/spec/SKILL.md'"
check "/retro commits on retro/NNN- and opens a pull request" "grep -q 'retro/NNN-' '$S/retro/SKILL.md' && grep -q 'gh pr create' '$S/retro/SKILL.md'"
check "e2e: no step is expected to leave files uncommitted" "! grep -q 'bootstrap|\*idea' '$E2E'"
# acceptance review and definition of done around the pull request
check "acceptance-reviewer: the pull-request box isn't ticked yet; not a finding" \
  "grep -qi 'pull request' '$AR' && ! grep -qi 'closing the issue' '$AR'"
check "acceptance-reviewer: runs before the pull request, not before closing" \
  "! grep -qi 'ready to close' '$AR' && ! grep -qi 'about to be closed' '$AR' && ! grep -qi 'before the issue is closed' '$AR'"
check "/build marks the pull request ready only after the record commit" "grep -qi 'mark it ready' '$S/build/SKILL.md'"
check "pdlc rule: done needs a pull request only when pull requests are used" "grep -qi 'with pull requests' '$P'"
check "plan template: the pull-request box is skipped without pull requests" "grep -i 'pull request' '$IT2' | grep -qi 'without pull requests'"
check "pdlc rule: review before the pull request is opened" "grep -qi 'before its pull request is opened' '$P'"
# /build
check "/build skips branches without a plan (already built, or a wording change)" "grep -qi 'without a plan' '$S/build/SKILL.md'"
check "/build stops when there is no plan to build" "grep -qi 'no plan to build' '$S/build/SKILL.md'"
check "plan template has a Stacks on line" "grep -q '^- \*\*Stacks on:\*\*' '$IT2'"
check "/build rebases a stacked branch onto its base before building" "grep -qi 'rebase' '$S/build/SKILL.md' && grep -q 'Stacks on' '$S/build/SKILL.md'"
check "/build's record closes the findings the plan fixes, in the tracker's own form" "grep -q 'Closes <finding>' '$S/build/SKILL.md' && grep -q 'PROJ-12' '$S/build/SKILL.md'"
check "/build description and OK no longer say it closes issues" "! sed -n '1,5p' '$S/build/SKILL.md' | grep -qi 'closing the issue'"
check "/build commits in the no-pull-request path too" "grep -i 'without pull requests' '$S/build/SKILL.md' | grep -qi 'commit'"
# /spec
check "/spec measures a wording change with --size before committing it" "grep '^- \*\*Wording:\*\*' '$S/spec/SKILL.md' | grep -q -- '--size'"
check "pdlc rule: the size is measured before committing" "grep -qi 'before committing' '$P'"
check "pdlc rule: unmerged branches found with fetch --prune and --no-merged" "grep -q 'fetch --prune' '$P' && grep -q 'no-merged' '$P'"
check "/retro lists the findings in the retro file when there's no tracker" "grep -qi 'no tracker' '$S/retro/SKILL.md'"
check "/bootstrap warns when squash merges keep only the pull request title" "grep -qi 'squash' '$S/bootstrap/SKILL.md' && grep -qi 'title' '$S/bootstrap/SKILL.md' && grep -q 'squash_merge_commit_message' '$S/bootstrap/SKILL.md'"
check "permission rules: /build no longer edits or comments on issues; /retro may file, /build may mark ready" \
  "! grep -q '\"issue edit\"' '$S/bootstrap/scripts/permissions.py' && ! grep -q '\"issue comment\"' '$S/bootstrap/scripts/permissions.py' && grep -q '\"issue create\"' '$S/bootstrap/scripts/permissions.py' && grep -q '\"pr ready\"' '$S/bootstrap/scripts/permissions.py'"
# README and specs README
check "README no longer says /build closes the issue" "! grep -qi 'before closing the issue' '$PKG/README.md' && ! grep -qi 'closing the issue' '$PKG/README.md'"
check "specs README: /build ends with a pull request; spec edits go through /spec" \
  "grep -qi 'pull request' '$SRM' && ! grep -qi 'by hand or with' '$SRM'"
check "README: a small change has no decision changes, as in pdlc" "! grep -qi 'no new decision' '$PKG/README.md'"
check "README names no removed script or issue workflow" "! grep -q 'issue\\.py\\|issue checklist\\|idea\\.md\\|closing comment' '$PKG/README.md'"
check "README diagram: /retro files the findings" "sed -n '/^\`\`\`mermaid/,/^\`\`\`\$/p' '$PKG/README.md' | grep 'retro(' | grep -qi 'findings'"
check "README lists the test tools: unit tests, reviewer and selection tests, e2e" \
  "grep -q 'reviewer.py' '$PKG/README.md' && grep -q 'selection.py' '$PKG/README.md' && grep -q 'unittest discover' '$PKG/README.md'"
check "README requires Python 3 for the scripts" "grep -A3 '^## Requirements' '$PKG/README.md' | grep -q 'Python 3'"
check "README diagram: wording path measures --size" \
  "sed -n '/^\`\`\`mermaid/,/^\`\`\`\$/p' '$PKG/README.md' | grep -i 'wording' | grep -q -- '--size'"
# one owner per rule
check "pdlc rule leaves interview depth to the grill rule" "! grep -qi 'interview covers only' '$P'"
check "constitution template holds only spec-limit overrides" "grep -qi 'override' '$C' && ! grep -q '\*\*12\*\*' '$C'"
check "/bootstrap doesn't restate the merge-method reasoning" "! grep -qi 'retargeted' '$S/bootstrap/SKILL.md'"

# e2e script: run some scenarios from a saved state, and time each step
E2E="$PKG/tests/e2e.sh"
check "e2e: SCENARIOS chooses which scenarios run" "grep -q 'SCENARIOS' '$E2E' && ! grep -q 'FROM=' '$E2E'"
check "e2e: tags the repo after each scenario" "grep -q 'e2e-after-\$scenario' '$E2E'"
check "e2e: a later start checks out the tag of the scenario it starts from and reinstalls the package" \
  "grep -q 'e2e-after-\$START' '$E2E' && grep -qi 'reinstall' '$E2E'"
check "e2e: logs how long each step took" "grep -q 'SECONDS' '$E2E'"
check "e2e: script parses" "bash -n '$E2E'"
check "e2e: clears the test clone's Claude memory before the steps" \
  "grep -q '.claude/projects/' '$E2E' && grep -q '/memory' '$E2E'"
check "e2e: tells headless runs to work from the repo root, without cd or git -C" \
  "grep '^NOTE=' '$E2E' | grep -q 'git -C'"
check "spec-reviewer: the plan's file name matches its branch" "grep -qi 'file name' '$SA' && grep -q 'specs/plans/' '$SA'"
check "e2e: shared-component needs 001's text handling but can't call slugify as is" \
  "grep -qi 'keep.*letter case' '$PKG/tests/scenarios/06-shared-component.md' && grep -qi 'underscore' '$PKG/tests/scenarios/06-shared-component.md'"
check "e2e: the full run is the eight scenarios, a wording and a small change to 001 before its retro" \
  "[ \"\$(python3 '$PKG/tests/scenarios.py' order | tr '\n' ' ')\" = 'bootstrap new-capability full-change wording small retro-001 shared-component retro-002 ' ]"
check "e2e: new-capability fixes the empty-title error, so the small change changes one criterion only" \
  "grep -q 'raises ValueError' '$PKG/tests/scenarios/01-new-capability.md'"
check "e2e: notes main, capabilities and retros before each scenario" "grep -q 'snapshot \"\$scenario\"' '$E2E' && grep -q 'rev-parse' '$E2E'"
check "e2e: the wording change commits no plan and the small change is sized small" \
  "grep -q 'checks: no-plan' '$PKG/tests/scenarios/03-wording.md' && grep -q 'size: small' '$PKG/tests/scenarios/04-small.md'"
check "/build writes the Red line before touching production code, also when running through all tasks" \
  "grep -q 'before you change production code' '$S/build/SKILL.md' && grep -q 'also when running through all tasks' '$S/build/SKILL.md'"
check "/build: several tests of one criterion can share one red step and one Red line" "grep -q 'one \`Red:\` line for them' '$S/build/SKILL.md'"
check "/build: a task with no behaviour to test gets no Red or Green line" "grep -q 'no \`Red:\` or \`Green:\` line' '$S/build/SKILL.md'"
# Test first, counted from the plan: /build writes its Red and Green lines under each task,
# and check_specs.py --test-first gives the Process line its counts.
P="$S/spec/assets/plan-template.md"
check "/build writes each Red and Green line under its task in the plan too" \
  "grep -q 'under the task in the plan' '$S/build/SKILL.md' && grep -q '  - Red: (AC' '$P' && grep -q '  - Green: (AC' '$P'"
check "/build takes the Process line's test counts from check_specs.py --test-first" \
  "grep -q 'check_specs.py --test-first specs/plans/' '$S/build/SKILL.md' && grep -q '<the lines --test-first printed>' '$S/build/SKILL.md' && grep -q 'test-first' '$P'"
# A test that passes at once is seen failing with the code broken, under a timeout,
# and the code restored; the line says which break, so the trace and the counts know.
check "/build breaks the code to see a test that passed at once fail, under a timeout, then restores it" \
  "grep -qi 'break the code temporarily' '$B' && grep -q 'timeout 60' '$B' && grep -q 'Restore the code even if' '$B' && grep -q 'passed at once — .*; fails with' '$B' && ! grep -q \"Don't change the code to watch it fail\" '$B'"
check "acceptance-reviewer: a test that passed at once with no break that made it fail is a proof BLOCKER" \
  "grep -q 'fails with' '$PKG/.apm/agents/acceptance-reviewer.agent.md' && ! grep -q 'kept without breaking the code' '$PKG/.apm/agents/acceptance-reviewer.agent.md'"
# "From a clean start" made /build reach for python3 -B, which the test command's rule
# doesn't cover (blocked 4 times in one run).
check "/build reruns a restored test with the test command, not a clean start" "! grep -q 'clean start' '$B'"
check "events.md: the trace reads test lines from the plan, not from chat" \
  "[ \"\$(grep -cE '^\| .test\.(red|passed-at-once|green). \| plan: ' '$S/retro/events.md')\" = 3 ]"
check "events.md: test.passed-at-once records whether a break made it fail" "grep '^| .test.passed-at-once.' '$S/retro/events.md' | grep -q 'broken'"
check "e2e: each build record's test counts match --test-first on the plan it removed" \
  "grep -B3 '^check_process_counts()' '$E2E' | grep -q 'every line' && grep -q '^check_process_counts()' '$E2E' && grep -q '| \`process-counts\`' '$PKG/tests/e2e.md' && ! grep -L 'process-counts' \$(grep -l 'build-record' '$PKG'/tests/scenarios/*.md) | grep -q ."
check "/build ticks the plan's boxes with the Edit tool, not a script" \
  "grep -q 'with the Edit tool' '$S/build/SKILL.md'"
check "/retro creates the finding label before filing, if the repo has none" \
  "grep -q 'gh label create finding' '$S/retro/SKILL.md'"
# Under pipefail, "cmd | grep -q" fails whenever grep exits before cmd has written
# everything (SIGPIPE): plan-removed failed 85 of 200 times on a passing state.
check "e2e: no check pipes into grep -q, which is flaky under pipefail" "! grep -qE '\\| *grep -[a-zA-Z]*q' '$E2E'"
check "e2e: local mode clones a bare repo kept in .ai-pdlc and needs no gh" \
  "grep -q 'E2E_REMOTE' '$E2E' && grep -q 'clone -q --bare' '$E2E' && grep -q 'e2e-remote.git' '$E2E'"
check "e2e: local mode tells /bootstrap there are no pull requests and no tracker" \
  "grep -q 'no issue tracker and no pull requests' '$E2E'"
check "e2e: local mode merges a skill branch only once it has no plan, oldest first" \
  "grep -A12 '^merge_local' '$E2E' | grep -q 'specs/plans' && grep -A12 '^merge_local' '$E2E' | grep -q 'merge -q --no-ff'"
check "e2e: --jobs runs the scenarios' lanes side by side, locally only" \
  "grep -q '\"\$SCN\" lanes' '$E2E' && grep -q -- '--jobs is for local runs' '$E2E'"
# Local is the default, two lanes at once; the GitHub run, the check before a
# release, is asked for by name, and only it takes --reset.
check "e2e: runs locally with two lanes by default; --github runs on GitHub" \
  "grep -qx 'REMOTE=\"\${E2E_REMOTE:-local}\"' '$E2E' && grep -q -- '--github) REMOTE=github' '$E2E' && grep -q 'JOBS=2' '$E2E'"
check "e2e: --reset is refused on a local run, and lanes run as single-lane local runs" \
  "grep -q -- '--reset is for the GitHub run' '$E2E' && grep -A1 'E2E_REMOTE=local SCENARIOS=' '$E2E' | grep -q -- '--jobs 1'"
check "apm run e2e is the GitHub run before a release; apm run e2e-local the local one" \
  "grep -qx '  e2e: tests/e2e.sh --github --reset' '$PKG/apm.yml' && grep -qx '  e2e-local: tests/e2e.sh' '$PKG/apm.yml'"
check "selection.py starts its cases from the local store when there is one" \
  "grep -q 'E2E_STORE' '$PKG/tests/selection.py' && grep -q 'e2e-remote.git' '$PKG/tests/selection.py'"
check "CLAUDE.md, README and e2e.md say local is the default and --github is the check before a release" \
  "grep -q 'e2e.sh --github --reset' '$PKG/../CLAUDE.md' && grep -q 'e2e.sh --github --reset' '$PKG/README.md' && grep -q 'e2e.sh --github --reset' '$PKG/tests/e2e.md' && ! grep -q 'E2E_REMOTE=local' '$PKG/../CLAUDE.md' '$PKG/README.md' '$PKG/tests/e2e.md'"
check "e2e: every /bootstrap step gets the setup tools, whatever its scenario is called" \
  "grep -qF 'case \"\$*\" in /bootstrap*) tools+=(\"\${SETUP_TOOLS[@]}\")' '$E2E' && ! grep -q '\[ \"\$scenario\" = bootstrap \]' '$E2E'"
check "e2e: a scenario outside the full run declines the permission rules; /bootstrap still finishes and writes none" \
  "grep -q '^checks: permissions-declined' '$PKG/tests/scenarios/09-declined-permissions.md' && grep -q '^in full run: no' '$PKG/tests/scenarios/09-declined-permissions.md' && grep -q '^check_permissions_declined()' '$E2E' && ! grep -q 'declines the permission rules' '$PKG/tests/e2e.md'"
check "e2e: shared-component starts from full-change, so it runs alongside wording, small and retro-001" \
  "grep -q '^starts from: full-change' '$PKG/tests/scenarios/06-shared-component.md'"
check "e2e.md says how to run locally and in parallel" "grep -q 'Locally' '$PKG/tests/e2e.md' && grep -q -- '--jobs' '$PKG/tests/e2e.md'"
check "e2e: reviewers-ran reads each reviewer's review from the trace, not the step output" \
  "grep -A2 '^check_reviewers_ran' '$E2E' | grep -q 'reviewed .* spec-reviewer && reviewed .* acceptance-reviewer' && grep -A6 '^reviewed()' '$E2E' | grep -q TRACE"

echo "== install into $WORK"
rm -rf "$WORK" && mkdir -p "$WORK" && cd "$WORK" || exit 1
git init -q && apm init -y >/dev/null
apm install "$PKG" --target claude >install.log 2>&1
check "apm install succeeds" "[ \$? -eq 0 ] || grep -q 'Installed 1 APM dependency' install.log"
for s in bootstrap idea spec build retro; do
  check "deploys .claude/skills/$s/SKILL.md" "[ -f .claude/skills/$s/SKILL.md ]"
done
check "deploys skill assets" "[ -f .claude/skills/bootstrap/assets/constitution.md ]"
check "deploys the link checker" "[ -f .claude/skills/spec/scripts/check_specs.py ]"
check "deploys the trace extractor and its events with /retro" \
  "[ -f .claude/skills/retro/scripts/trace.py ] && [ -f .claude/skills/retro/events.md ] && python3 .claude/skills/retro/scripts/trace.py check --trace /nonexistent >/dev/null"
check "deploys the permission rules, and no issue helper" \
  "[ ! -e .claude/skills/build/scripts/issue.py ] && [ -f .claude/skills/bootstrap/scripts/permissions.py ]"
for a in spec-reviewer acceptance-reviewer; do
  check "deploys .claude/agents/$a.md" "[ -f .claude/agents/$a.md ]"
done
check "deploys pdlc rule as always-on (no paths)" "[ -f .claude/rules/pdlc.md ] && ! grep -q '^paths:' .claude/rules/pdlc.md"
check "deploys path-scoped rule" "grep -q 'specs/\\*\\*' .claude/rules/specs.md"
check "deploys grill rule scoped to specs/**" "grep -q 'specs/\\*\\*' .claude/rules/grill.md"
check "deploys coding rule as always-on (no paths)" "[ -f .claude/rules/coding.md ] && ! grep -q '^paths:' .claude/rules/coding.md"
check "does not write AGENTS.md" "[ ! -e AGENTS.md ]"
check "does not write CLAUDE.md" "[ ! -e CLAUDE.md ]"
check "apm audit is clean" "apm audit >audit.log 2>&1 && grep -q 'no issues found' audit.log"

echo
if [ "$fails" -eq 0 ]; then echo "all checks passed"; else echo "$fails check(s) failed"; exit 1; fi
