#!/usr/bin/env bash
# End-to-end test: runs headless Claude through the whole PDLC cycle
# (/bootstrap → /idea → /spec → /build → second /idea → /spec → /build → a wording
#  and a small /spec → /build → /retro,
#  then a second capability that should share a component with the first)
# in a throwaway GitHub repo, using GitHub Issues as the tracker.
#
# Usage: tests/e2e.sh [--reset] [workdir]
#   --reset   wipe the test repo first: delete all its issues and the spec:* and
#             finding labels, and force-push main back to the e2e-baseline tag.
#             Needed whenever a previous run left issues behind.
# Env:   E2E_REPO  GitHub repo to use (default gpburdell56/pdlc-e2e-test).
#                  Its name must contain "e2e"; it must have an e2e-baseline tag
#                  pointing at a commit with only the sample project.
#        E2E_HISTORY  file the run appends one line to: date, commit, steps,
#                  blocked calls and on-the-fly scripts (default
#                  tests/e2e-history.tsv in the package).
#        FROM, TO  run only steps FROM..TO (default 1..12). FROM > 1 starts from
#                  the tag e2e-after-<FROM-1> that an earlier run pushed, with
#                  the current package reinstalled over it. Issues from steps
#                  before FROM are not restored, so steps that read the tracker
#                  history (/retro, duplicate checks) see less than in a full
#                  run. Start at an /idea step (or a /spec step for a small
#                  or wording change): --reset deletes unmerged spec/*
#                  branches, which later /spec and /build steps need.
#                  Run the full cycle before tagging a release.
#                  Example: FROM=12 TO=14 tests/e2e.sh --reset
set -uo pipefail

PKG="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${E2E_REPO:-gpburdell56/pdlc-e2e-test}"
RESET=0
FROM="${FROM:-1}"
TO="${TO:-15}"
if [ "${1:-}" = "--reset" ]; then RESET=1; shift; fi
WORK="${1:-$(mktemp -d)}"
CLONE="$WORK/$(basename "$REPO")"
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
if [ "$FROM" -gt 1 ]; then BASE="e2e-after-$((FROM - 1))"; else BASE=e2e-baseline; fi
git fetch -q --tags origin
git rev-parse -q --verify "refs/tags/$BASE" >/dev/null \
  || { echo "no tag $BASE in $REPO; run the steps before $FROM first"; exit 2; }
git -c advice.detachedHead=false checkout -q "$BASE" && git checkout -q -B main
git config user.email e2e@example.com && git config user.name e2e
# Claude's memory for this clone persists between runs (the path is the same),
# so notes from an earlier run would change how this one behaves. Clear it.
MEM="$HOME/.claude/projects/$(pwd -P | sed 's#[^A-Za-z0-9]#-#g')/memory"
case "$MEM" in *e2e*/memory) rm -rf "$MEM" ;; esac
# Each step's session log, named by the session id the step passes to claude.
SESSIONS="$WORK/sessions.tsv"; : >"$SESSIONS"
[ -f apm.yml ] || apm init -y >/dev/null
# On a later start this reinstalls the current package over the old one. apm
# keeps its record of what it deployed outside git, so a fresh clone has none and
# apm refuses to overwrite a skill that changed since; remove the files the
# lockfile lists as deployed first.
if [ "$FROM" -gt 1 ] && [ -f apm.lock.yaml ]; then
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
if [ "$FROM" -gt 1 ]; then
  python3 .claude/skills/bootstrap/scripts/permissions.py --github --command "python3 -m unittest" --write \
    >>"$WORK/install.log" || exit 1
fi
git add -A && git commit -qm "Install bootstrap package from $BASE" >/dev/null
git push -q --force origin main || exit 1

# Scratch files go outside the clone, so a step can't commit them by mistake.
# Every blocked tool call costs a retry and a workaround (see tests/e2e_timing.py),
# so the run gets one folder it may write to, and no Python bytecode to clean up.
TMP="$WORK/tmp"; mkdir -p "$TMP"
export PYTHONDONTWRITEBYTECODE=1
NOTE="(Headless test run: nobody can answer questions. Where the skill says to ask the user, state the question, choose a sensible answer yourself, say what you chose, and continue. Treat every confirmation as approved, including filing, editing and closing issues and creating labels in this repo. The issue tracker is GitHub Issues for $REPO, reached with the gh CLI. Run every command from the repo root (the current directory), without cd or git -C. Put temporary files, such as issue bodies and helper scripts, in $TMP. Keep each shell command plain, because commands with \${...}, { ...; } groups, shell variables or backslash line breaks are refused: write anything longer as a script in $TMP and run it with python3.)"
# Every step gets plain shell tools, the reviewer agents and scripts in $TMP.
# git, gh and the package's scripts come from the rules /bootstrap writes to
# .claude/settings.json, as they would for a user, so a command those rules miss
# shows up as blocked in the incident report. Only /bootstrap itself, which
# writes them, gets the commands it needs from here.
BASE_TOOLS=("Agent" "Bash(python3 $TMP/*)" "Bash(timeout:*)" "Bash(ls:*)" "Bash(find:*)" "Bash(cat:*)"
  "Bash(grep:*)" "Bash(sed:*)" "Bash(cp:*)" "Bash(mv:*)" "Bash(mkdir:*)" "Bash(echo:*)" "Bash(printf:*)"
  "Bash(head:*)" "Bash(tail:*)" "Bash(wc:*)" "Bash(sort:*)" "Bash(diff:*)")
SETUP_TOOLS=("Bash(git:*)" "Bash(gh auth:*)" "Bash(gh api:*)" "Bash(gh repo:*)" "Bash(gh issue list:*)" "Bash(gh pr create:*)"
  "Bash(gh pr list:*)" "Bash(python3 .claude/skills/bootstrap/scripts/permissions.py:*)" "Bash(python3 -m:*)")
: >"$LOG"
step() {
  local n="$1"; shift
  local num="${n%%-*}"
  if [ "$num" -lt "$FROM" ] || [ "$num" -gt "$TO" ]; then return; fi
  echo "== $n: $*" | tee -a "$LOG"
  local start=$SECONDS
  local main_before; main_before="$(git ls-remote origin refs/heads/main | cut -f1)"
  local sid; sid="$(uuidgen | tr '[:upper:]' '[:lower:]')"
  printf '%s\t%s\n' "$n" "$(dirname "$MEM")/$sid.jsonl" >>"$SESSIONS"
  local tools=("${BASE_TOOLS[@]}") settings=()
  [ "$num" -eq 1 ] && tools+=("${SETUP_TOOLS[@]}")
  # Claude Code ignores a project's allow rules until someone trusts the folder,
  # as a user does the first time they open their repo. Each run's clone is new
  # and untrusted, so pass the rules /bootstrap wrote explicitly.
  [ -f .claude/settings.json ] && settings=(--settings .claude/settings.json)
  claude -p "$* $NOTE" --session-id "$sid" --permission-mode acceptEdits --add-dir "$TMP" ${settings[@]+"${settings[@]}"} \
    --allowedTools "${tools[@]}" >"$WORK/$n.out" 2>&1
  local rc=$?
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
  # Play the user: merge every open pull request, oldest first (stacked ones in order).
  for pr in $(gh pr list -R "$REPO" --state open --json number --jq 'sort_by(.number) | .[].number'); do
    gh pr merge "$pr" -R "$REPO" --merge --delete-branch >/dev/null 2>&1 \
      || echo "   could not merge pull request #$pr" | tee -a "$LOG"
  done
  git checkout -q main && git pull -q origin main
  gh issue list -R "$REPO" --state all --limit 500 --json number --jq length >"$WORK/$n.issues" 2>/dev/null
  git tag -f "e2e-after-$num" >/dev/null && git push -q --force origin "e2e-after-$num" >/dev/null 2>&1
}
step 1-bootstrap "/bootstrap"
# The empty-title behaviour is fixed here so that step 9 is a one-criterion change.
step 2-idea "/idea add a function that turns a title into a URL slug. A title with no letters or digits raises ValueError."
step 3-spec "/spec 001"
step 4-build "/build 001 — run through all tasks without stopping between them."
step 5-idea "/idea slugs must be truncated to at most 50 characters without cutting a word in half"
step 6-spec "/spec 001"
step 7-build "/build 001 — run through all tasks without stopping between them."
# Two changes sized below full (see "Size of a change" in the pdlc rule): a
# wording change, which files no issue, and a small change of one criterion,
# which goes straight to /spec with a short interview and is built as usual.
step 8-spec-wording "/spec 001 reword the first step of the user journey so it says plainly what the Caller passes in and what it gets back. Change no criterion, decision or Implementation."
step 9-spec-small "/spec 001 when slugify raises an error because a Title has no letters or digits, the error message must include the Title as given."
step 10-build "/build 001 — run through all tasks without stopping between them."
step 11-retro "/retro 001 — what went well: the length change was easy to absorb. What was painful: deciding unicode handling."
# A second capability that needs the same title normalisation as 001 (accents,
# symbols) but can't call slugify as a black box (it keeps letter case and uses
# underscores), so /spec should extract a shared component (without being told
# to), grow the glossary, and keep both capabilities in the component's Used by list.
step 12-idea "/idea generate a safe, unique file name from a document title: handle accents and symbols the same way slugs do, but keep the title's letter case and join words with underscores, and avoid collisions with files already in a folder"
step 13-spec "/spec 002"
step 14-build "/build 002 — run through all tasks without stopping between them."
step 15-retro "/retro 002 — what went well: reusing the existing title handling. What was painful: naming the shared part."

echo "== result (steps $FROM..$TO, total $(( SECONDS / 60 ))m)"
python3 -m unittest 2>&1 | tail -1
expect() { if eval "$2"; then echo "  ok   $1"; else echo "  MISS $1"; fi; }
# The size paths: only checked when this run included the steps.
if [ -f "$WORK/8-spec-wording.issues" ] && [ -f "$WORK/7-build.issues" ]; then
  expect "the wording step filed no issue" "[ \"\$(cat '$WORK/8-spec-wording.issues')\" = \"\$(cat '$WORK/7-build.issues')\" ]"
fi
if [ -f "$WORK/9-spec-small.out" ]; then
  expect "the small step measured its change as SIZE small" "grep -qi 'size.\{0,4\}small' '$WORK/9-spec-small.out'"
fi
# Incidents that slow a run down; the history shows which ones recur.
pkg_rev="$(git -C "$PKG" rev-parse --short HEAD)"
[ -n "$(git -C "$PKG" status --porcelain -- .)" ] && pkg_rev="$pkg_rev+changes"
python3 "$PKG/tests/e2e_timing.py" --incidents "$SESSIONS" --history "$HISTORY" \
  --label "$pkg_rev steps $FROM..$TO" | tee "$WORK/incidents.txt"
expect "/bootstrap wrote the permission rules to .claude/settings.json" \
  "grep -q 'gh issue edit' .claude/settings.json 2>/dev/null && grep -q 'gh pr merge' .claude/settings.json"
expect "main didn't move while a skill ran (no main-moved)" "[ ! -s '$WORK/main-moved' ]"
expect "no step left uncommitted changes" "! ls '$WORK'/*.leftovers >/dev/null 2>&1"
closed_by_merge() {
  local closed merged n
  closed="$(gh issue list -R "$REPO" --state closed --limit 200 --json number,labels \
    --jq '.[] | select([.labels[].name] | index("finding") | not) | .number')"
  merged="$(gh pr list -R "$REPO" --state merged --limit 200 --json body --jq '.[].body' \
    | grep -oiE '(close[sd]?|fix(e[sd])?|resolve[sd]?) #[0-9]+' | grep -oE '[0-9]+')"
  for n in $closed; do echo "$merged" | grep -qx "$n" || return 1; done
}
expect "every closed issue was closed by a merged pull request" closed_by_merge
expect "glossary has entries" "[ \$(grep -c '^| [^<-]' specs/glossary.md 2>/dev/null || echo 0) -gt 2 ]"
expect "a second capability folder exists" "ls -d specs/002-* >/dev/null 2>&1"
expect "a shared component spec exists" "ls specs/components/*.md >/dev/null 2>&1"
expect "the component lists both capabilities under Used by" \
  "grep -A10 '^## Used by' specs/components/*.md 2>/dev/null | grep -q 001 && grep -A10 '^## Used by' specs/components/*.md | grep -q 002"
expect "capability specs have a User journey and Implementation" \
  "grep -q '^## User journey' specs/001-*/spec.md && grep -q '^## Implementation' specs/002-*/spec.md"
expect "an issue is labelled component:*" \
  "gh issue list -R '$REPO' --state all --json labels --jq '[.[].labels[].name] | map(select(startswith(\"component:\"))) | length' | grep -qv '^0$'"
expect "no issue left open except findings" \
  "[ \$(gh issue list -R '$REPO' --state open --json labels --jq '[.[] | select([.labels[].name] | index(\"finding\") | not)] | length') = 0 ]"
expect "every closed issue's comments include a review result" \
  "[ \$(gh issue list -R '$REPO' --state closed --json labels,comments --jq '[.[] | select([.labels[].name] | index(\"finding\") | not) | select([.comments[].body | test(\"review\"; \"i\")] | any | not)] | length') = 0 ]"
expect "the spec and build steps mention their reviewer agents" \
  "grep -qiE 'spec[- ]reviewer|independent review' '$WORK'/*-spec.out && grep -qiE 'acceptance[- ]reviewer|independent review' '$WORK'/*-build.out"
gh issue list -R "$REPO" --state all --json number,title,state,labels \
  --jq '.[] | "#\(.number) [\(.state)] \(.title) (\([.labels[].name]|join(", ")))"'
echo "These checks only report; read the step outputs and issues too."
echo "Step outputs: $WORK/*.out   Incidents: $WORK/incidents.txt   History: $HISTORY"
echo "Repo: https://github.com/$REPO"
