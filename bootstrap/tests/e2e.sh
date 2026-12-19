#!/usr/bin/env bash
# End-to-end test: runs headless Claude through the PDLC cycle in a throwaway
# GitHub repo, using GitHub Issues as the tracker for findings. The run is a chain of
# scenarios, one file each in tests/scenarios/ (what is asked, the size /spec must
# state, the time budget, the checks); tests/e2e.md says what each check is for
# and how to read a run.
#
# Usage: tests/e2e.sh [--reset] [workdir]
#   workdir  where the run's outputs, checks and session logs go (default: a new
#            folder in .ai-pdlc/runs/ at the repo root, see tests/runs.py). The
#            clone always goes in a temporary folder outside this repo.
#   --reset   wipe the test repo first: delete all its issues and the spec:* and
#             finding labels, and force-push main back to the e2e-baseline tag.
#             Needed whenever a previous run left issues behind.
# Env:   E2E_REPO  GitHub repo to use (default gpburdell56/pdlc-e2e-test).
#                  Its name must contain "e2e"; it must have an e2e-baseline tag
#                  pointing at a commit with only the sample project.
#        E2E_HISTORY  file the run appends one line to: date, commit, scenarios,
#                  minutes, checks passed, blocked calls, on-the-fly scripts and
#                  each step's minutes (default tests/e2e-history.tsv in the package).
#        SCENARIOS  run only these scenarios, in order, each starting from the one
#                  before it (default: every scenario with "in full run: yes").
#                  The first starts from the tag e2e-after-<its starts from> that
#                  an earlier run pushed, with the current package reinstalled
#                  over it. Issues from earlier scenarios are not restored, so a
#                  scenario that reads the tracker's history (/retro, duplicate
#                  checks) sees less than in a full run. --reset deletes unmerged
#                  spec/* branches, which a later scenario may need. Run the full
#                  chain before tagging a release.
#                  Example: SCENARIOS=shared-component tests/e2e.sh --reset
set -uo pipefail

PKG="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${E2E_REPO:-gpburdell56/pdlc-e2e-test}"
RESET=0
SCN="$PKG/tests/scenarios.py"
# shellcheck disable=SC2086 # SCENARIOS is a list of names
RUN="$(python3 "$SCN" order $(echo "${SCENARIOS:-}" | tr , ' '))" || exit 2
python3 "$SCN" check "$0" "$PKG/tests/e2e.md" || { echo "fix the scenarios above first"; exit 2; }
START="$(python3 "$SCN" get "$(echo "$RUN" | head -1)" "starts from")"
PARTIAL=0; [ "$START" = baseline ] || PARTIAL=1
if [ "${1:-}" = "--reset" ]; then RESET=1; shift; fi
WORK="${1:-$(python3 "$PKG/tests/runs.py" dir e2e)}"; mkdir -p "$WORK"
# Outside this repo, so Claude Code doesn't load this repo's CLAUDE.md into the run.
CLONE="$(mktemp -d)/$(basename "$REPO")"
LOG="$WORK/e2e.log"
HISTORY="${E2E_HISTORY:-$PKG/tests/e2e-history.tsv}"

case "$REPO" in *e2e*) ;; *) echo "refusing: E2E_REPO '$REPO' doesn't look like a test repo (name must contain 'e2e')"; exit 2;; esac
command -v claude >/dev/null && command -v gh >/dev/null && command -v apm >/dev/null \
  || { echo "needs claude, gh and apm on PATH"; exit 2; }

if [ "$RESET" -eq 1 ]; then
  echo "== resetting $REPO"
  for n in $(gh issue list -R "$REPO" --state all --limit 500 --json number --jq '.[].number'); do
    gh issue delete "$n" -R "$REPO" --yes >/dev/null
  done
  for l in $(gh label list -R "$REPO" --limit 200 --json name --jq '.[].name | select(startswith("spec:") or . == "finding")'); do
    gh label delete "$l" -R "$REPO" --yes >/dev/null
  done
  # Pull requests can't be deleted: close the open ones and remove the skills' branches.
  for pr in $(gh pr list -R "$REPO" --state open --limit 200 --json number --jq '.[].number'); do
    gh pr close "$pr" -R "$REPO" >/dev/null
  done
  for prefix in spec/ pdlc/ retro/; do
    for ref in $(gh api "repos/$REPO/git/matching-refs/heads/$prefix" --jq '.[].ref' 2>/dev/null); do
      gh api -X DELETE "repos/$REPO/git/$ref" >/dev/null
    done
  done
fi

existing=$(gh issue list -R "$REPO" --state all --limit 1 --json number --jq length)
if [ "$existing" != "0" ]; then
  echo "$REPO already has issues from an earlier run; rerun with --reset"; exit 2
fi

echo "== preparing $CLONE"
rm -rf "$CLONE" && gh repo clone "$REPO" "$CLONE" -- -q || exit 1
cd "$CLONE" || exit 1
if [ "$PARTIAL" = 1 ]; then BASE="e2e-after-$START"; else BASE=e2e-baseline; fi
git fetch -q --tags origin
git rev-parse -q --verify "refs/tags/$BASE" >/dev/null \
  || { echo "no tag $BASE in $REPO; run the scenario $START first"; exit 2; }
git -c advice.detachedHead=false checkout -q "$BASE" && git checkout -q -B main
git config user.email e2e@example.com && git config user.name e2e
# Claude's memory for this clone persists between runs (the path is the same),
# so notes from an earlier run would change how this one behaves. Clear it.
MEM="$HOME/.claude/projects/$(pwd -P | sed 's#[^A-Za-z0-9]#-#g')/memory"
case "$MEM" in *e2e*/memory) rm -rf "$MEM" ;; esac
# Each step's session log, named by the session id the step passes to claude.
SESSIONS="$WORK/sessions.tsv"; : >"$SESSIONS"
# The run's trace, extracted from the saved session logs by the package's own
# extractor (the clone's hook keeps its own copy, which trace-recorded compares).
TRACE_PY="$PKG/.apm/skills/retro/scripts/trace.py"
TRACE="$WORK/trace.jsonl"; : >"$TRACE"
[ -f apm.yml ] || apm init -y >/dev/null
# On a later start this reinstalls the current package over the old one. apm
# keeps its record of what it deployed outside git, so a fresh clone has none and
# apm refuses to overwrite a skill that changed since; remove the files the
# lockfile lists as deployed first.
if [ "$PARTIAL" = 1 ] && [ -f apm.lock.yaml ]; then
  python3 -c '
import re, shutil, os
for p in re.findall(r"^  - (\.claude/\S+)$", open("apm.lock.yaml").read(), re.M):
    shutil.rmtree(p) if os.path.isdir(p) else os.path.exists(p) and os.remove(p)
' # deployed_files
fi
apm install "$PKG" --target claude >"$WORK/install.log" 2>&1 || { cat "$WORK/install.log"; exit 1; }
cmp -s "$PKG/.apm/skills/spec/SKILL.md" .claude/skills/spec/SKILL.md \
  || { echo "installed skills don't match $PKG; see $WORK/install.log"; exit 1; }
# A later start refreshes the permission rules as a user would by running
# /bootstrap again: it only adds the rules the current package has and they lack.
if [ "$PARTIAL" = 1 ]; then
  python3 .claude/skills/bootstrap/scripts/permissions.py --github --command "python3 -m unittest" --write \
    >>"$WORK/install.log" || exit 1
fi
git add -A && git commit -qm "Install bootstrap package from $BASE" >/dev/null
git push -q --force origin main || exit 1

# Scratch files go outside the clone, so a step can't commit them by mistake.
# Every blocked tool call costs a retry and a workaround (see tests/e2e_timing.py),
# so the run gets one folder it may write to, and no Python bytecode to clean up.
TMP="$(dirname "$CLONE")/tmp"; mkdir -p "$TMP"
export PYTHONDONTWRITEBYTECODE=1
NOTE="(Headless test run: nobody can answer questions. Where the skill says to ask the user, state the question, choose a sensible answer yourself, say what you chose, and continue. Treat every confirmation as approved, including filing findings and creating the finding label in this repo. The issue tracker, for findings, is GitHub Issues for $REPO, reached with the gh CLI. Run every command from the repo root (the current directory), without cd or git -C. Put temporary files, such as commit messages, finding bodies and helper scripts, in $TMP. Keep each shell command plain, because commands with \${...}, { ...; } groups, shell variables or backslash line breaks are refused: write anything longer as a script in $TMP and run it with python3.)"
# Every step gets plain shell tools, the reviewer agents and scripts in $TMP.
# git, gh and the package's scripts come from the rules /bootstrap writes to
# .claude/settings.json, as they would for a user, so a command those rules miss
# shows up as blocked in the incident report. Only /bootstrap itself, which
# writes them, gets the commands it needs from here.
BASE_TOOLS=("Agent" "Bash(python3 $TMP/*)" "Bash(timeout:*)" "Bash(ls:*)" "Bash(find:*)" "Bash(cat:*)"
  "Bash(grep:*)" "Bash(sed:*)" "Bash(cp:*)" "Bash(mv:*)" "Bash(mkdir:*)" "Bash(echo:*)" "Bash(printf:*)"
  "Bash(head:*)" "Bash(tail:*)" "Bash(wc:*)" "Bash(sort:*)" "Bash(diff:*)")
SETUP_TOOLS=("Bash(git:*)" "Bash(gh auth:*)" "Bash(gh api:*)" "Bash(gh repo:*)" "Bash(gh issue list:*)" "Bash(gh pr create:*)"
  "Bash(gh pr list:*)" "Bash(python3 .claude/skills/bootstrap/scripts/permissions.py:*)"
  "Bash(python3 .claude/skills/bootstrap/scripts/trace_setup.py:*)" "Bash(python3 -m:*)")
: >"$LOG"
# One step: one headless session running one request of a scenario.
step() {
  local scenario="$1" n="$1.$2"; shift 2
  echo "== $n: $*" | tee -a "$LOG"
  local start=$SECONDS
  local main_before; main_before="$(git ls-remote origin refs/heads/main | cut -f1)"
  local sid; sid="$(uuidgen | tr '[:upper:]' '[:lower:]')"
  local tools=("${BASE_TOOLS[@]}") settings=()
  [ "$scenario" = bootstrap ] && tools+=("${SETUP_TOOLS[@]}")
  # Claude Code ignores a project's allow rules until someone trusts the folder,
  # as a user does the first time they open their repo. Each run's clone is new
  # and untrusted, so pass the rules /bootstrap wrote explicitly.
  [ -f .claude/settings.json ] && settings=(--settings .claude/settings.json)
  # Leave out the user's own setup (plugins, skills, settings, hooks, MCP servers
  # and connectors), so the run sees only the package and Claude Code's built-ins,
  # as it would on anyone's machine.
  claude -p "$* $NOTE" --session-id "$sid" --setting-sources project,local --strict-mcp-config \
    --permission-mode acceptEdits --add-dir "$TMP" ${settings[@]+"${settings[@]}"} \
    --allowedTools "${tools[@]}" >"$WORK/$n.out" 2>&1 </dev/null
  local rc=$?
  # Keep the session's log (and its subagents') with the run's outputs.
  local saved; saved="$(python3 "$PKG/tests/runs.py" save "$sid" "$CLONE" "$WORK/sessions")"
  printf '%s\t%s\n' "$n" "$saved" >>"$SESSIONS"
  [ -n "$saved" ] && python3 "$TRACE_PY" extract "$saved" --trace "$TRACE" >/dev/null
  echo "   exit=$rc time=$(( (SECONDS - start) / 60 ))m$(( (SECONDS - start) % 60 ))s" | tee -a "$LOG"
  # The skills never merge, so main must not move while one runs.
  [ "$(git ls-remote origin refs/heads/main | cut -f1)" = "$main_before" ] || echo "$n" >>"$WORK/main-moved"
  # Every skill commits its own files on a branch; anything left behind is noted
  # and committed on whatever branch is checked out, so the next step can run.
  if [ -n "$(git status --porcelain)" ]; then
    git status --porcelain >"$WORK/$n.leftovers"
    git add -A >/dev/null && git commit -qm "e2e: after $n" >/dev/null
    git push -q -u origin HEAD >/dev/null 2>&1
  fi
  # Play the user: merge every pull request that is ready, oldest first (stacked ones in
  # order). A draft is /spec's plan waiting for /build, which marks it ready.
  for pr in $(gh pr list -R "$REPO" --state open --json number,isDraft --jq 'map(select(.isDraft | not)) | sort_by(.number) | .[].number'); do
    gh pr merge "$pr" -R "$REPO" --merge --delete-branch >/dev/null 2>&1 \
      || echo "   could not merge pull request #$pr" | tee -a "$LOG"
  done
  git checkout -q main && git pull -q origin main
}

# Checks, by the name a scenario lists them under; tests/e2e.md has a row for each.
# Each runs right after its scenario, with the scenario's name in $1.
CHECKS_OK=0 CHECKS_ALL=0
expect() {
  local result="MISS"
  CHECKS_ALL=$((CHECKS_ALL + 1))
  if eval "$2"; then result="ok  "; CHECKS_OK=$((CHECKS_OK + 1)); fi
  echo "  $result $1" | tee -a "$WORK/checks.txt"
}
capability_count() { ls -d specs/[0-9]*/ 2>/dev/null | wc -l | tr -d ' '; }
retro_count() { ls specs/*/retros/*.md 2>/dev/null | wc -l | tr -d ' '; }
snapshot() { echo "$(git rev-parse HEAD) $(capability_count) $(retro_count)" >"$WORK/$1.before"; }
before() { cut -d' ' -f"$2" "$WORK/$1.before"; }  # field 1 main's commit, 2 capabilities, 3 retros

# The session ids of a scenario's steps.
scenario_sessions() { awk -F'\t' -v s="$1." 'index($1, s) == 1 && $2 != "" {print $2}' "$SESSIONS" | xargs -n1 basename | sed 's/\.jsonl$//'; }
# Every skill run in the scenario has the events its path requires (events.md);
# what's missing is in trace-check.txt.
check_trace_complete() {
  local s args=()
  for s in $(scenario_sessions "$1"); do args+=(--session "$s"); done
  [ ${#args[@]} -gt 0 ] || return 1
  echo "== $1" >>"$WORK/trace-check.txt"
  python3 "$TRACE_PY" check --trace "$TRACE" "${args[@]}" >>"$WORK/trace-check.txt"
}
# The clone's own SessionEnd hook, installed by /bootstrap, recorded every session.
check_trace_recorded() {
  local s
  for s in $(scenario_sessions "$1"); do grep -q "\"session\": \"$s\"" .ai-pdlc/trace.jsonl 2>/dev/null || return 1; done
}
check_main_unmoved() { ! grep -q "^$1\." "$WORK/main-moved" 2>/dev/null; }
check_no_leftovers() { ! ls "$WORK/$1".*.leftovers >/dev/null 2>&1; }
# The size /spec stated first, the size check_specs.py --size measured, and the
# size of a later size line that differs (the switch to a larger process), read
# from the logs of the scenario's /spec sessions: the step output holds only the
# final message.
sizes() {
  local logs; logs="$(awk -F'\t' -v s="$1." 'index($1, s) == 1 && $1 ~ /-spec$/ {print $2}' "$SESSIONS")"
  if [ -n "$logs" ]; then python3 "$PKG/tests/e2e_timing.py" --sizes $logs; else echo "- - -"; fi
}
rank() { case "$1" in wording) echo 1 ;; small) echo 2 ;; full) echo 3 ;; *) echo 0 ;; esac; }
check_size() { [ "$(sizes "$1" | cut -d' ' -f1)" = "$(python3 "$SCN" get "$1" size)" ]; }
check_size_measured() {
  local stated measured switched
  read -r stated measured switched <<<"$(sizes "$1")"
  [ "$measured" != - ] && { [ "$(rank "$measured")" -le "$(rank "$stated")" ] || [ "$switched" = "$measured" ]; }
}
check_permission_rules() { grep -q 'gh pr ready' .claude/settings.json 2>/dev/null && grep -q 'gh pr merge' .claude/settings.json; }
check_new_capability_folder() { [ "$(capability_count)" -gt "$(before "$1" 2)" ]; }
# The scenario's records are the messages of the commits it merged into main.
merged() { git log "$(before "$1" 1)..HEAD" "${@:2}"; }
plan_commits() { merged "$1" --format=%H --grep='^Plan: specs/plans/'; }
record_commits() { merged "$1" --format=%H --grep='^Plan: removed specs/plans/'; }
# /spec committed a plan, and its message has the Size and Spec review lines.
check_plan_committed() {
  local h n=0
  for h in $(plan_commits "$1"); do
    n=$((n + 1))
    git log -1 --format=%B "$h" | grep -q '^Size: ' && git log -1 --format=%B "$h" | grep -qE '^Spec review: *[0-9]' || return 1
  done
  [ "$n" -gt 0 ]
}
check_no_plan() { [ -z "$(plan_commits "$1")$(record_commits "$1")" ]; }
check_spec_sections() {
  local f
  for f in specs/[0-9]*/spec.md; do grep -q '^## User journey' "$f" && grep -q '^## Implementation' "$f" || return 1; done
}
# Every plan the scenario committed was removed by a build record that reached main.
check_plan_removed() {
  local p
  ls specs/plans/*.md >/dev/null 2>&1 && return 1
  for p in $(merged "$1" --format=%B | sed -n 's|^Plan: \(specs/plans/[^ ]*\.md\)$|\1|p'); do
    merged "$1" --format=%B | grep -qx "Plan: removed $p" || return 1
  done
}
# Every build record has the review result, the Process line and the workarounds
# ("none" counts): the shared record /retro reads on any machine.
check_build_record() {
  local h m n=0
  for h in $(record_commits "$1"); do
    n=$((n + 1)); m="$(git log -1 --format=%B "$h")"
    echo "$m" | grep -q '^Review: ' && echo "$m" | grep -qE '^Process: *[0-9]' && echo "$m" | grep -q '^Workarounds:' || return 1
  done
  [ "$n" -gt 0 ]
}
# Nothing is left open: a draft /build never marked ready isn't merged by the loop in step().
check_all_merged() { [ "$(gh pr list -R "$REPO" --state open --json number --jq length)" = 0 ]; }
# The newest plan (the second change) stacks on the first change's spec branch.
check_stacks_on() {
  local h p
  h="$(merged "$1" --diff-filter=A --format=%H -1 -- specs/plans/)"
  [ -n "$h" ] || return 1
  p="$(git show --diff-filter=A --name-only --format= "$h" -- specs/plans/ | head -1)"
  [ -n "$p" ] && git show "$h:$p" | grep -qE 'Stacks on:\*\* *`?spec/'
}
# A scenario's sessions have a review event from the given reviewer in the trace.
reviewed() {
  local s
  for s in $(scenario_sessions "$1"); do
    grep "\"session\": \"$s\"" "$TRACE" | grep '"event": "review"' | grep -q "\"agent\": \"$2\"" && return 0
  done
  return 1
}
check_reviewers_ran() {
  reviewed "$1" spec-reviewer && reviewed "$1" acceptance-reviewer
}
check_retro_written() { [ "$(retro_count)" -gt "$(before "$1" 3)" ]; }
check_component_shared() {
  ls specs/components/*.md >/dev/null 2>&1 \
    && grep -A10 '^## Used by' specs/components/*.md | grep -q 001 && grep -A10 '^## Used by' specs/components/*.md | grep -q 002
}
check_glossary() { [ "$(grep -c '^| [^<-]' specs/glossary.md 2>/dev/null || echo 0)" -gt 2 ]; }
check_tests_pass() { python3 -m unittest -q >/dev/null 2>&1; }

# Every scenario gets main-unmoved and no-leftovers, size and size-measured when
# it sets a size, and the checks it lists.
run_checks() {
  local c list="main-unmoved no-leftovers trace-complete"
  # The hook is installed by the bootstrap scenario itself, so it records from the next one on.
  [ "$1" != bootstrap ] && list="$list trace-recorded"
  [ -n "$(python3 "$SCN" get "$1" size)" ] && list="$list size size-measured"
  for c in $list $(python3 "$SCN" get "$1" checks); do
    expect "$1: $c" "check_$(echo "$c" | tr - _) $1"
  done
}

: >"$WORK/checks.txt"
for scenario in $RUN; do
  echo "== scenario $scenario" | tee -a "$LOG"
  snapshot "$scenario"
  while IFS=$'\t' read -r name request <&3; do
    step "$scenario" "$name" "$request"
  done 3< <(python3 "$SCN" steps "$scenario")
  # A later run can start from here (SCENARIOS=<the next one>).
  git tag -f "e2e-after-$scenario" >/dev/null && git push -q --force origin "e2e-after-$scenario" >/dev/null 2>&1
  run_checks "$scenario"
done

LABEL="$(echo $RUN | tr ' ' ,)"
echo "== result (scenarios $LABEL, total $(( SECONDS / 60 ))m)"
expect "run: tests-pass" "check_tests_pass"
echo "Checks by scenario:"; cat "$WORK/checks.txt"
TOTAL_MIN=$(( SECONDS / 60 ))
# Incidents that slow a run down, each scenario against its time budget, and one
# history line with the checks passed (the ones above and these),
# so recurring incidents and slow changes show up across runs.
pkg_rev="$(git -C "$PKG" rev-parse --short HEAD)"
[ -n "$(git -C "$PKG" status --porcelain -- .)" ] && pkg_rev="$pkg_rev+changes"
python3 "$TRACE_PY" summary --trace "$TRACE" >"$WORK/trace-summary.txt"
cp .ai-pdlc/trace.jsonl "$WORK/hook-trace.jsonl" 2>/dev/null
# The logs are copied into the run folder; drop Claude Code's own copy of this clone's folder.
python3 "$PKG/tests/runs.py" forget "$CLONE"
python3 "$PKG/tests/e2e_timing.py" --incidents "$SESSIONS" --history "$HISTORY" \
  --label "$pkg_rev $LABEL" --minutes "$TOTAL_MIN" --checks "$CHECKS_OK/$CHECKS_ALL" --budgets "$PKG/tests/scenarios" \
  | tee "$WORK/incidents.txt"
gh issue list -R "$REPO" --state all --json number,title,state,labels \
  --jq '.[] | "#\(.number) [\(.state)] \(.title) (\([.labels[].name]|join(", ")))"'
git log --format='%h %s' main | head -30
echo "These checks only report. Read the step outputs, records and findings too, with the questions in $PKG/tests/e2e.md and each scenario's file."
echo "Run folder: $WORK (step outputs, checks.txt, incidents.txt, trace.jsonl, trace-check.txt, trace-summary.txt, sessions/)   History: $HISTORY"
echo "Repo: https://github.com/$REPO"
