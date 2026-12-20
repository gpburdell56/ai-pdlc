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
  check "agent $agent: report format with BLOCKER, SUGGESTION and VERDICT" "grep -q 'BLOCKER' '$A' && grep -q 'SUGGESTION' '$A' && grep -q 'VERDICT' '$A'"
  check "agent $agent: a skill calls it and falls back when it can't start" \
    "grep -rq '\`$agent\`' '$PKG/.apm/skills' && grep -rq '.claude/agents/$agent.md' '$PKG/.apm/skills'"
done
check "apm.yml declares MIT license" "grep -qx 'license: MIT' '$PKG/apm.yml'"
check "apm.yml does not restrict targets" "! grep -q '^targets:' '$PKG/apm.yml'"
# This file checks structure and the contracts between files: what one file names,
# another must have. It does not pin wording: how a skill behaves is checked by
# running it (tests/e2e.sh, tests/reviewer.py, tests/selection.py).
S="$PKG/.apm/skills"
I="$PKG/.apm/instructions"
for r in pdlc coding; do
  check "rule $r applies everywhere (no applyTo)" "[ -f '$I/$r.instructions.md' ] && ! grep -q '^applyTo:' '$I/$r.instructions.md'"
done
for r in specs grill; do
  check "rule $r is scoped to specs/**" "grep -q '^applyTo: \"specs/\*\*\"' '$I/$r.instructions.md'"
done
MR="$PKG/../.claude/rules/package-agents.md"
check "maintainer rule for agents exists, scoped to agent files" "[ -f '$MR' ] && grep -q 'bootstrap/.apm/agents/' '$MR' && grep -q '^paths:' '$MR'"

echo "== contracts between files"
# The constitution lines the skills and rules name exist in its template.
C="$S/bootstrap/assets/constitution.md"
for line in $(grep -ohE "constitution's \*\*[A-Za-z ]+\*\*" "$S"/*/SKILL.md "$I"/*.md "$PKG"/.apm/agents/*.md | sed "s/constitution's \*\*//; s/\*\*$//; s/ /_/g" | sort -u); do
  check "constitution template has the ${line//_/ } line the skills name" "grep -qF -- '- **${line//_/ }:**' '$C'"
done
# The sections check_specs.py reads are in the templates /spec fills.
for section in "User journey" "Implementation"; do
  check "spec template has the $section section the link checker reads" "grep -qx '## $section' '$S/spec/assets/spec-template.md'"
done
for section in "Implementation" "Used by"; do
  check "component template has the $section section the link checker reads" "grep -qx '## $section' '$S/spec/assets/component-template.md'"
done
check "plan template has the Tasks section --test-first counts" "grep -qx '## Tasks' '$S/spec/assets/plan-template.md'"
# Every command a skill runs from the package is allowed by the rules /bootstrap offers.
for script in $(grep -ohE 'python3 \.claude/skills/[a-z]+/scripts/[a-z_]+\.py' "$S"/*/SKILL.md | sort -u | sed 's/^python3 //'); do
  check "permission rules allow $script" "grep -qF '$script' '$S/bootstrap/scripts/permissions.py' || [ \"\$(basename '$script')\" = permissions.py ]"
done
check "every docs/proposals/ file the repo names exists" \
  "! (cd '$PKG/..' && git grep -hoE 'docs/proposals/[a-z0-9-]+\\.md' -- . ':!docs/proposals' | sort -u | while read -r f; do [ -f \"\$f\" ] || echo \"\$f\"; done | grep .)"

echo "== decisions that must not come back"
check "the package installs no hook and keeps no trace" \
  "! grep -rqi 'trace\\|SessionEnd\\|AI_PDLC' '$S' '$I' '$PKG/.apm/agents' --include='*.md' --include='*.py' && [ ! -e '$S/retro/scripts/trace.py' ] && [ ! -e '$S/bootstrap/scripts/trace_setup.py' ]"
check "skills name gh only as the GitHub example of a step" \
  "! grep -hoE '(with|run|open[a-z ]*with) \`gh (pr|label|issue) [a-z]+' '$S'/*/SKILL.md | grep -q ."
check "no issue helper: the tracker holds findings only" "[ ! -e '$S/build/scripts/issue.py' ] && ! grep -rq 'issue\\.py' '$S'"
check "the branch rules are written once, in the pdlc rule" \
  "[ \"\$(grep -l -- 'git branch -r --no-merged' '$I/pdlc.instructions.md' '$S'/*/SKILL.md | wc -l | tr -d ' ')\" = 1 ]"
check "no stacked changes: one open change per capability, and no skill rewrites a pushed branch" \
  "! grep -rqiE 'stacked|stacks? on|rebase|force-with-lease|Merge after|retarget' '$S' '$I' '$PKG/.apm/agents' && grep -q 'One open change per capability' '$I/pdlc.instructions.md'"
check "/spec captures new work: there is no /idea skill" \
  "[ ! -e '$S/idea' ] && ! grep -rq '/idea' '$S' '$I' '$PKG/.apm/agents' && grep -q 'Domain interview' '$S/spec/SKILL.md'"
check "no skill writes a Pull request: or Filed: line" \
  "! grep -rqE 'Pull request: <|Filed: <' '$S'"

echo "== scripts and the test harness"
E2E="$PKG/tests/e2e.sh"
check "unit tests pass (link checker, permissions, the test tools)" "python3 -m unittest discover -s '$PKG/tests' -p 'test_*.py' >/dev/null 2>&1"
check "e2e: script parses" "bash -n '$E2E'"
check "scenarios are valid, chain into one full run, and every check has a row in e2e.md" \
  "python3 '$PKG/tests/scenarios.py' check '$E2E' '$PKG/tests/e2e.md'"
check "e2e.md links every scenario file" \
  "! for f in '$PKG'/tests/scenarios/[0-9]*.md; do grep -q \"(scenarios/\$(basename \$f))\" '$PKG/tests/e2e.md' || echo missing; done | grep -q missing"
check "the harness's log reader has no gh patterns: it works with any tracker" "! grep -q 'gh issue\\|gh pr create' '$PKG/tests/logs.py'"

echo "== install into $WORK"
rm -rf "$WORK" && mkdir -p "$WORK" && cd "$WORK" || exit 1
git init -q && apm init -y >/dev/null
apm install "$PKG" --target claude >install.log 2>&1
check "apm install succeeds" "[ \$? -eq 0 ] || grep -q 'Installed 1 APM dependency' install.log"
for s in bootstrap spec build retro; do
  check "deploys .claude/skills/$s/SKILL.md" "[ -f .claude/skills/$s/SKILL.md ]"
done
check "deploys skill assets" "[ -f .claude/skills/bootstrap/assets/constitution.md ]"
check "deploys the link checker" "[ -f .claude/skills/spec/scripts/check_specs.py ]"
check "deploys no trace and no hook" \
  "[ ! -e .claude/skills/retro/scripts/trace.py ] && [ ! -e .claude/skills/retro/events.md ] && ! grep -q SessionEnd .claude/settings.json 2>/dev/null"
check "deploys the permission rules, and no issue helper" \
  "[ ! -e .claude/skills/build/scripts/issue.py ] && [ -f .claude/skills/bootstrap/scripts/permissions.py ]"
for a in spec-reviewer acceptance-reviewer; do
  check "deploys .claude/agents/$a.md" "[ -f .claude/agents/$a.md ]"
done
check "deploys pdlc rule as always-on (no paths)" "[ -f .claude/rules/pdlc.md ] && ! grep -q '^paths:' .claude/rules/pdlc.md"
check "deploys path-scoped rule" "grep -q 'specs/\\*\\*' .claude/rules/specs.md"
check "deploys grill rule scoped to specs/**" "grep -q 'specs/\\*\\*' .claude/rules/grill.md"
check "deploys coding rule as always-on (no paths)" "[ -f .claude/rules/coding.md ] && ! grep -q '^paths:' .claude/rules/coding.md"
for path in $(grep -ohE '\.claude/(skills|rules|agents)/[A-Za-z0-9_./-]*[A-Za-z0-9_]' .claude/skills/*/SKILL.md .claude/skills/*/assets/* .claude/rules/*.md .claude/agents/*.md | sort -u); do
  check "deploys $path, which the package names" "[ -e '$path' ]"
done
check "does not write AGENTS.md" "[ ! -e AGENTS.md ]"
check "does not write CLAUDE.md" "[ ! -e CLAUDE.md ]"
check "apm audit is clean" "apm audit >audit.log 2>&1 && grep -q 'no issues found' audit.log"

echo
if [ "$fails" -eq 0 ]; then echo "all checks passed"; else echo "$fails check(s) failed"; exit 1; fi
