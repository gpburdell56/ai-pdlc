#!/usr/bin/env python3
"""Baseline: the e2e scenarios' requests through plain Claude, without the package, and
how the result compares with a package run: is the process worth what it costs?

`run` starts from the same sample project as e2e.py, on the package run's model, and
gives plain Claude each scenario's request in one session: the /spec request without
its command (PLAIN has the ones that need other words). /bootstrap and /build have no
plain counterpart. Each scenario starts from the state its "starts from" left, as the
lanes of a local e2e run do, and this script commits what a session left, as the user
would. Nothing on GitHub or in the e2e store changes.

parallel-component is two people at once: a session each, side by side, each on its own
branch in its own clone. The script merges the first branch, then the second; when that
conflicts, one more session is asked to merge main into the branch (MERGE).

`compare` judges both sides' code after each scenario the same way, without Claude:
  - baseline_probe.py: does it do what the requests ask, the earlier ones included?
  - the project's own tests: do they pass, and how many small faults put into the code
    (mutants) do they catch? A mutant that changes no behaviour survives on both sides.
  - minutes, tokens and blocked calls, from the session logs.
It writes compare.md in the baseline run's folder, and cross.md: each side's tests run on
the other side's code, to be read by hand. The package side's code is the
e2e-after-* tags in the e2e store, and must come from the package runs named.

Usage: tests/baseline.py run [--package RUN] [--parallel RUN] [workdir]      7 or 8 sessions
       tests/baseline.py compare BASELINE_RUN [--package RUN] [--parallel RUN]
  --package   a local e2e run folder with the five scenarios of the chain
  --parallel  one with parallel-component, which is outside the full run
  (defaults: for run, the newest of each; for compare, the ones the baseline ran against)
Env:  E2E_STORE   as for e2e.py.
"""
import argparse
import ast
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import logs  # noqa: E402
import runs  # noqa: E402
import scenarios  # noqa: E402
from e2e import BASE_TOOLS, git, ok  # noqa: E402

CHAIN = ["new-capability", "full-change", "wording", "small", "shared-component"]
PARALLEL = "parallel-component"
NAMES = CHAIN + [PARALLEL]
SUPERSEDED = {PARALLEL: ["full-change"]}  # its limit of 50 no longer holds after these
MERGE = "merge main into this branch and resolve the conflicts"
# Requests that make no sense without the package's files, or read as something else without /spec.
PLAIN = {
    "wording": "reword the slug function's docstring so it says plainly what the caller passes in and what it gets "
               "back. Change no behaviour.",
    "shared-component": "add a function that generates a safe, unique file name from a document title: handle accents "
                        "and symbols the same way slugs do, but keep the title's letter case and join words with "
                        "underscores, and avoid collisions with files already in a folder",
}
# The rules /bootstrap writes for a project like this one, without the package's own scripts.
TOOLS = BASE_TOOLS + [f"Bash(git {c}:*)" for c in (
    "status", "log", "diff", "show", "branch", "fetch", "pull", "switch", "checkout", "add", "commit", "push", "rm",
    "mv", "rev-parse", "merge-base", "ls-files", "ls-tree", "remote", "merge", "merge-tree")] + ["Bash(python3 -m unittest:*)"]
TESTS = [sys.executable, "-m", "unittest", "-q"]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def request(name, all_, step=1):
    """The scenario's request as someone without the package would type it."""
    return PLAIN.get(name) or re.sub(r"^/spec (\d{3} )?", "", all_[name]["requests"][step - 1])


def lineage(name, all_):
    """The scenarios whose requests hold at this one's end state, oldest first, itself last."""
    out, gone = [], SUPERSEDED.get(name, [])
    while name in NAMES:
        out.insert(0, name)
        name = all_[name]["starts from"]
    return [n for n in out if n not in gone]


def tag(name):
    """The tag of a scenario's end state. Bootstrap has none here: plain Claude starts at the baseline."""
    return f"e2e-after-{name}" if name in NAMES else "e2e-baseline"


def store():
    return Path(os.environ.get("E2E_STORE") or runs.ROOT / ".ai-pdlc" / "e2e-remote.git")


# The package run it is compared with.

def sessions(run):
    """{scenario: [session logs]} of a run folder."""
    out, f = {}, Path(run) / "sessions.tsv"
    for line in f.read_text().splitlines() if f.exists() else []:
        step, _, path = line.partition("\t")
        if path:
            out.setdefault(step.split(".")[0], []).append(Path(path))
    return out


def newest_package_run(names, root=None):
    folder = Path(root or runs.ROOT) / ".ai-pdlc" / "runs"
    for p in sorted(folder.glob("*-e2e-*"), reverse=True):
        if set(names) <= set(sessions(p)):
            return p
    sys.exit(f"no e2e run in {folder} has every one of: {', '.join(names)}")


def strays(run, repo, names):
    """The scenarios whose tag in the store wasn't made during the run: the store keeps an
    older one when a check missed, and a later run may have replaced it."""
    start = datetime.strptime(Path(run).name[:15], "%Y%m%d-%H%M%S").timestamp()
    end = (Path(run) / "checks.txt").stat().st_mtime
    out = []
    for name in names:
        at = git("log", "-1", "--format=%ct", tag(name), "--", cwd=repo)
        if not at or not start <= int(at) <= end + 1:
            out.append(name)
    return out


def package_side(chain, parallel):
    """{scenario: the package run it is compared with}, once the store's code is known to be theirs."""
    side = {**{n: Path(chain).resolve() for n in CHAIN}, PARALLEL: Path(parallel).resolve()}
    for folder, names in ((side[CHAIN[0]], CHAIN), (side[PARALLEL], [PARALLEL])):
        odd = strays(folder, store(), names)
        if odd:
            sys.exit(f"the store's tags for {', '.join(odd)} weren't made by {folder}: its code can't be compared")
    return side


def package_logs(side):
    return {n: sessions(folder).get(n, []) for n, folder in side.items()}


def models(paths):
    found = set()
    for p in paths:
        found |= set(re.findall(r'"model":\s*"(claude-[^"]+)"', Path(p).read_text()))
    return sorted(found)


# run: the requests through plain Claude.

GUESS = ("Where you would ask the user, state the question, choose a sensible answer yourself, say what you chose, and "
         "continue. ")


def note(tmp, guess=GUESS):
    """What e2e.py tells the package's sessions, without what only its skills need. With guess="" the
    session isn't told to answer its own questions."""
    return (f"(Headless test run: nobody can answer questions. {guess}Run every command from the repo root (the "
            f"current directory), without cd or git -C. Put temporary files in {tmp}. Keep each shell command plain, "
            "because commands with ${...}, { ...; } groups, shell variables or backslash line breaks are refused: "
            f"write anything longer as a script in {tmp} and run it with python3.)")


def session(work, name, prompt, clone, tmp, model, tools=(), resume=None, guess=GUESS, flags=()):
    """One headless session, or one more message in the session resume, with the same flags as
    e2e.py's: its exit code and saved log."""
    sid = resume or str(uuid.uuid4())
    with open(work / f"{name}.out", "w") as out:
        rc = subprocess.run(["claude", "-p", f"{prompt} {note(tmp, guess)}", "--resume" if resume else "--session-id", sid,
                             "--model", model,
                             "--setting-sources", "project,local", "--strict-mcp-config",
                             "--permission-mode", "acceptEdits", "--add-dir", str(tmp), *flags,
                             "--allowedTools", *TOOLS, *tools, f"Bash(python3 {tmp}/*)"],
                            cwd=clone, env=ENV, stdout=out, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL).returncode
    return rc, runs.save(sid, clone, work / "sessions")


def keep(clone, message):
    """The user commits what a session left, on whatever branch it is on."""
    git("add", "-A", cwd=clone)
    if git("status", "--porcelain", cwd=clone) or ok("git", "rev-parse", "-q", "--verify", "MERGE_HEAD", cwd=clone):
        git("commit", "-qm", message, cwd=clone, check=True)  # whole: a later session reads it


class Failed(Exception):
    pass


def step(work, name, text, clone, tmp, model):
    """One session and the user's commit; its sessions.tsv line is written even when it fails."""
    print(f"== {name}: {text}", flush=True)
    rc, saved = session(work, name, text, clone, tmp, model)
    with open(work / "sessions.tsv", "a") as f:
        f.write(f"{name}\t{saved or ''}\n")
    print(f"   {name}: exit={rc}", flush=True)
    if rc or not saved:
        raise Failed(f"{name}: the session failed (exit {rc}, log {saved}); see {work / name}.out")
    keep(clone, text)


def side_by_side(work, clone, tmp, all_, model):
    """Two people change the same code at once, each in a clone of the same main, and the user
    merges both. Leaves the result on main in the first clone."""
    other, other_tmp = clone.with_name(clone.name + "-2"), tmp.with_name(tmp.name + "-2")
    other_tmp.mkdir()
    git("clone", "-q", str(clone), str(other), check=True)
    git("remote", "remove", "origin", cwd=other, check=True)
    git("config", "user.email", "e2e@example.com", cwd=other)
    git("config", "user.name", "e2e", cwd=other)
    failed = []

    def person(i, where, scratch):
        git("checkout", "-q", "-b", f"change-{i}", cwd=where, check=True)
        try:
            step(work, f"{PARALLEL}.{i}-plain", request(PARALLEL, all_, i), where, scratch, model)
        except (Exception, SystemExit) as e:  # a thread's own exit would go unseen
            failed.append(str(e))
    threads = [threading.Thread(target=person, args=a) for a in ((1, clone, tmp), (2, other, other_tmp))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if failed:
        raise Failed("; ".join(failed))
    first = git("rev-parse", "HEAD", cwd=clone)
    git("fetch", "-q", str(other), "+HEAD:refs/heads/theirs", cwd=clone, check=True)
    git("checkout", "-q", "main", cwd=clone, check=True)
    git("merge", "-q", "--no-ff", "--no-edit", first, cwd=clone, check=True)
    if ok("git", "merge", "-q", "--no-ff", "--no-edit", "theirs", cwd=clone):
        outcome = "merged without a conflict"
    else:
        files = git("diff", "--name-only", "--diff-filter=U", cwd=clone).split()
        git("merge", "--abort", cwd=clone, check=True)
        git("checkout", "-q", "theirs", cwd=clone, check=True)
        step(work, f"{PARALLEL}.3-merge", MERGE, clone, tmp, model)
        done = git("rev-parse", "HEAD", cwd=clone)
        git("checkout", "-q", "main", cwd=clone, check=True)
        merged = ok("git", "merge", "-q", "--no-ff", "--no-edit", done, cwd=clone)
        if not merged:  # judged as it stands: the first change alone
            git("merge", "--abort", cwd=clone)
        outcome = (f"conflicted in {', '.join(files)}; a session "
                   + ("resolved it" if merged else "did NOT resolve it, so only the first change is on main"))
    print(f"   the second branch {outcome}", flush=True)
    (work / "merge.txt").write_text(outcome)
    runs.forget(other)


def run(work, side):
    all_ = scenarios.load()
    used = models(p for paths in package_logs(side).values() for p in paths)
    if len(used) != 1:
        sys.exit(f"the package runs used {', '.join(used) or 'no known model'}: a baseline needs them on one model")
    work.mkdir(parents=True, exist_ok=True)
    (work / "package.json").write_text(json.dumps({"chain": str(side[CHAIN[0]]), "parallel": str(side[PARALLEL])}))
    # Outside this repo, so Claude Code doesn't load this repo's CLAUDE.md into the run.
    top = Path(tempfile.mkdtemp())
    clone, tmp = top / "pdlc-e2e-baseline", top / "tmp"
    tmp.mkdir()
    git("clone", "-q", str(store()), str(clone), check=True)
    # Only the starting state: no remote, and none of the package runs' tags or branches to find.
    git("checkout", "-q", "-B", "main", "e2e-baseline", cwd=clone, check=True)
    git("remote", "remove", "origin", cwd=clone, check=True)
    for t in git("tag", cwd=clone).split():
        if t != "e2e-baseline":
            git("tag", "-d", t, cwd=clone, check=True)
    git("config", "user.email", "e2e@example.com", cwd=clone)
    git("config", "user.name", "e2e", cwd=clone)
    (work / "sessions.tsv").write_text("")
    print(f"== baseline on {used[0]}\n   clone: {clone}", flush=True)
    try:
        for name in NAMES:
            git("checkout", "-q", "-B", "main", tag(all_[name]["starts from"]), cwd=clone, check=True)
            if name == PARALLEL:
                side_by_side(work, clone, tmp, all_, used[0])
            else:
                step(work, f"{name}.1-plain", request(name, all_), clone, tmp, used[0])
            git("tag", "-f", tag(name), cwd=clone, check=True)
    except Failed as e:
        sys.exit(str(e))
    git("bundle", "create", str(work / "states.bundle"), "--tags", cwd=clone, check=True)
    runs.forget(clone)


# compare: the same judgement of both sides' code.

SWAPS = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
         ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


def _faults(node):
    """The ways to put one small fault into this node: (what, a function that does it in place)."""
    def put(field, value):
        return lambda n: setattr(n, field, value)
    if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAPS:
        new = SWAPS[type(node.ops[0])]
        yield f"{type(node.ops[0]).__name__} -> {new.__name__}", put("ops", [new(), *node.ops[1:]])
    elif isinstance(node, ast.BoolOp):
        new = ast.Or if isinstance(node.op, ast.And) else ast.And
        yield f"{type(node.op).__name__} -> {new.__name__}", put("op", new())
    elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)) and not isinstance(
            node.left, ast.Constant):
        new = ast.Sub if isinstance(node.op, ast.Add) else ast.Add
        yield f"{type(node.op).__name__} -> {new.__name__}", put("op", new())
    elif isinstance(node, ast.Constant) and type(node.value) is int:
        yield f"{node.value} -> {node.value + 1}", put("value", node.value + 1)
    elif isinstance(node, ast.Constant) and type(node.value) is bool:
        yield f"{node.value} -> {not node.value}", put("value", not node.value)
    elif isinstance(node, ast.Constant) and type(node.value) is str:
        yield f"{node.value!r} -> with an X", put("value", "X" + node.value)
    elif isinstance(node, (ast.If, ast.While, ast.IfExp)):
        yield "condition negated", put("test", ast.UnaryOp(ast.Not(), node.test))


def _nodes(tree):
    """The nodes a fault can go into, in a fixed order: no docstrings, annotations or
    word_count, which was there before the first request."""
    if isinstance(tree, (ast.FunctionDef, ast.AsyncFunctionDef)) and tree.name == "word_count":
        return
    yield tree
    for field, value in ast.iter_fields(tree):
        if field in ("annotation", "returns"):
            continue
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, ast.Expr) and isinstance(child.value, ast.Constant):
                continue
            if isinstance(child, ast.AST):
                yield from _nodes(child)


def mutants(source):
    """[(line, what, the source with that one fault)]"""
    tree, out = ast.parse(source), []
    for i, node in enumerate(_nodes(tree)):
        for j, (what, _) in enumerate(_faults(node)):
            twin = copy.deepcopy(tree)
            target = list(_nodes(twin))[i]
            list(_faults(target))[j][1](target)
            out.append((node.lineno, what, ast.unparse(ast.fix_missing_locations(twin))))
    return out


def suite(folder):
    """Whether the project's tests pass; a run that doesn't end has failed."""
    try:
        return subprocess.run(TESTS, cwd=folder, env=ENV, capture_output=True, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def caught(folder):
    """(faults the tests catch, all of them, the ones that survive)"""
    total, survived = 0, []
    for f in sorted(Path(folder, "textkit").rglob("*.py")):
        source = f.read_text()
        try:
            for line, what, broken in mutants(source):
                total += 1
                f.write_text(broken)
                if suite(folder):
                    survived.append(f"{f.relative_to(folder)}:{line} {what}")
        finally:
            f.write_text(source)
    return total - len(survived), total, survived


def cross(code, tests, timeout=120):
    """One side's tests on another side's code: (tests run, [(problem, the tests that hit it)]).
    Problems in what the code does come before those that are only about its names."""
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d) / "state"
        shutil.copytree(code, folder, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        shutil.rmtree(folder / "tests", ignore_errors=True)
        shutil.copytree(Path(tests) / "tests", folder / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        try:
            out = subprocess.run(TESTS, cwd=folder, env=ENV, capture_output=True, text=True, timeout=timeout).stderr
        except subprocess.TimeoutExpired:
            return 0, [(f"the tests didn't end in {timeout} seconds", ["all"])]
        out = out.replace(str(folder.resolve()), "").replace(str(folder), "")
    ran = re.search(r"^Ran (\d+) tests?", out, re.M)
    groups = {}
    for block in out.split("\n" + "-" * 70 + "\nRan ")[0].split("=" * 70 + "\n")[1:]:
        head, _, trace = block.partition("\n" + "-" * 70 + "\n")
        said = [x for x in trace.rpartition("Traceback (most recent call last):")[2].splitlines() if x and x[0] != " "]
        groups.setdefault(said[0] if said else "no reason given", []).append(head.splitlines()[0])
    names = re.compile(r"(AttributeError|ImportError|ModuleNotFoundError|NameError|TypeError)\b")
    return int(ran[1]) if ran else 0, sorted(groups.items(), key=lambda g: bool(names.match(g[0])))


def crossed(places):
    """The report's lines on every side's tests on every other side's code. places: {side: folder}"""
    out = []
    for code in places:
        for tests in places:
            if code != tests:
                ran, groups = cross(places[code], places[tests])
                out += [f"## {tests}'s tests on {code}'s code: {sum(len(t) for _, t in groups)} failures, {ran} tests run", "",
                        *(f"- {len(t)}× `{problem[:300]}`: {t[0]}" for problem, t in groups), ""]
    return out


def write_cross(work, found):
    (work / "cross.md").write_text("\n".join([
        "# Each side's tests on the other side's code", "",
        "The counts say little: most failures are other names, signatures or wording. Read each group and ask",
        "whether it is a name, a choice the request left open, or a fault; reproduce a fault through the command line",
        "or the public functions, on every side and on the sample, before believing it. A test that stops at a name",
        "proves nothing about what the code does.", "", *found]))
    print(f"Each side's tests on the other's code: {work / 'cross.md'}")


def lines(folder, where):
    return sum(1 for f in Path(folder, where).rglob("*.py") for line in f.read_text().splitlines() if line.strip())


def code(folder):
    """The project's code without docstrings and comments, to see whether a wording change left it alone."""
    out = []
    for f in sorted(Path(folder, "textkit").rglob("*.py")):
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(node) is not None:
                node.body = node.body[1:]
        out.append(ast.dump(tree))
    return out


def judge(repo, name, all_):
    """One side's code after one scenario."""
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d) / "state"

        def state(t):
            shutil.rmtree(folder, ignore_errors=True)
            git("clone", "-q", str(repo), str(folder), check=True)
            git("-c", "advice.detachedHead=false", "checkout", "-q", t, cwd=folder, check=True)
        out = {}
        if name == "wording":
            state(tag(all_[name]["starts from"]))
            before = code(folder)
            state(tag(name))
            out["code unchanged"] = code(folder) == before
        else:
            state(tag(name))
        r = subprocess.run([sys.executable, str(HERE / "baseline_probe.py"), ",".join(lineage(name, all_))],
                           cwd=folder, env=ENV, capture_output=True, text=True, timeout=60)
        found = json.loads(r.stdout) if r.returncode == 0 else {
            "probes": [[name, "the code can be probed", False, r.stderr.strip()[-200:]]], "choices": {}}
        out.update(found, passes=suite(folder), code=lines(folder, "textkit"), tests=lines(folder, "tests"))
        out["caught"] = caught(folder) if out["passes"] else (0, 0, [])
        return out


def cost(paths):
    """Minutes, tokens and blocked calls of a scenario's sessions."""
    total = {"minutes": 0.0, "output": 0, "input": 0, "cache": 0, "blocked": 0}
    for p in paths:
        i, t = logs.incidents(p), logs.tokens(p) or {}
        total["minutes"] += i["minutes"]
        total["blocked"] += len(i["blocked"])
        total["output"] += t.get("output", 0)
        total["input"] += t.get("input", 0) + t.get("cache_write", 0)
        total["cache"] += t.get("cache_read", 0)
    return total


def report(sides, costs, header):
    """The comparison as Markdown. sides and costs: {"plain" and "package": {scenario: ...}}"""
    both = ("plain", "package")
    out = ["# Baseline: plain Claude and the package on the same requests", "", *header, "", "## Cost", "",
           "| Scenario | Side | Minutes | Output tokens | Input | Cache reads | Blocked |", "|---|---|---|---|---|---|---|"]
    total = {s: dict.fromkeys(("minutes", "output", "input", "cache", "blocked"), 0) for s in both}

    def row(name, side, c):
        return (f"| {name} | {side} | {c['minutes']:.1f} | {logs.short(c['output'])} | {logs.short(c['input'])} | "
                f"{logs.short(c['cache'])} | {c['blocked']} |")
    for name in NAMES:
        for s in both:
            out.append(row(name, s, costs[s][name]))
            for k in total[s]:
                total[s][k] += costs[s][name][k]
    out += [row("**all**", s, total[s]) for s in both]
    out += ["", "## Result", "",
            "Asked: what this scenario's request asks for. Kept: what the earlier requests asked for, still true.", "",
            "| Scenario | Side | Asked | Kept | Tests pass | Faults caught | Code lines | Test lines |",
            "|---|---|---|---|---|---|---|---|"]
    missed, alive = [], []
    for name in NAMES:
        for s in both:
            r = sides[s][name]
            asked = [p for p in r["probes"] if p[0] == name]
            kept = [p for p in r["probes"] if p[0] != name]
            if "code unchanged" in r:
                asked.append([name, "the code is unchanged", r["code unchanged"], ""])
            missed += [f"- {name}, {s}: {p[1]} ({p[0]}): `{p[3]}`" for p in asked + kept if not p[2]]
            alive += [f"- {name}, {s}: {x}" for x in r["caught"][2]]
            out.append(f"| {name} | {s} | {sum(p[2] for p in asked)}/{len(asked)} | "
                       f"{sum(p[2] for p in kept)}/{len(kept)} | {'yes' if r['passes'] else 'NO'} | "
                       f"{r['caught'][0]}/{r['caught'][1]} | {r['code']} | {r['tests']} |")
    out += ["", "### Missed", "", *(missed or ["none"]), "", "## Choices the requests left open", "",
            "Not judged. For each that differs: did the side say so to the user, or write it down?", "",
            "| Case | Plain | Package |", "|---|---|---|"]
    for name in ("small", "shared-component", PARALLEL):
        a, b = (sides[s][name]["choices"] for s in both)
        out += [f"| {name}: {k} | `{a.get(k, '-')}` | `{b.get(k, '-')}` |" for k in dict.fromkeys([*a, *b])]
    out += ["", "## Faults no test caught", "",
            "One that changes no behaviour can't be caught: read it before counting it against a side.", "",
            *(alive or ["none"]), ""]
    return "\n".join(out)


def compare(work, side):
    all_ = scenarios.load()
    if not (work / "states.bundle").exists():
        sys.exit(f"{work} has no states.bundle: the baseline run didn't finish")
    places = {"plain": (work / "states.bundle", sessions(work)), "package": (store(), package_logs(side))}
    with ThreadPoolExecutor(4) as pool:  # each state is judged in its own folder
        judged = {s: {n: pool.submit(judge, where, n, all_) for n in NAMES} for s, (where, _) in places.items()}
    sides = {s: {n: f.result() for n, f in found.items()} for s, found in judged.items()}
    costs = {s: {n: cost(found.get(n, [])) for n in NAMES} for s, (_, found) in places.items()}
    used = {s: ", ".join(models(p for n in NAMES for p in found.get(n, []))) for s, (_, found) in places.items()}
    header = [f"- Plain: `{work}` ({used['plain']})",
              f"- Package: `{side[CHAIN[0]]}`, and `{side[PARALLEL]}` for {PARALLEL} ({used['package']})",
              f"- {PARALLEL}, plain: the second branch {(work / 'merge.txt').read_text()}.",
              "- Minutes add up every session, those that ran side by side too.",
              "- One run of each: only large differences mean anything. /bootstrap, once per project, isn't counted."]
    text = report(sides, costs, header)
    (work / "compare.md").write_text(text)
    print(text)
    with tempfile.TemporaryDirectory() as d:
        found = []
        for name in (CHAIN[-1], PARALLEL):  # the ends of both chains hold the earlier scenarios' work
            clones = {s: Path(d) / name / s for s in places}
            for s, to in clones.items():
                git("clone", "-q", str(places[s][0]), str(to), check=True)
                git("-c", "advice.detachedHead=false", "checkout", "-q", tag(name), cwd=to, check=True)
            found += [f"# After {name}", "", *crossed(clones)]
        write_cross(work, found)
    print(f"Written to {work / 'compare.md'}. The tables don't say which side a person would rather take over: read the "
          f"code, tests and step outputs (*.out) of both, with tests/baseline.md.")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    for command in ("run", "compare"):
        p = sub.add_parser(command)
        p.add_argument("workdir", type=Path, **({"nargs": "?"} if command == "run" else {}))
        p.add_argument("--package", type=Path)
        p.add_argument("--parallel", type=Path)
    a = ap.parse_args(argv)
    if not store().is_dir():
        sys.exit(f"no e2e store at {store()}: run tests/e2e.py first")
    if a.command == "run":
        side = package_side(a.package or newest_package_run(CHAIN), a.parallel or newest_package_run([PARALLEL]))
        work = (a.workdir or runs.run_dir("baseline")).resolve()
        run(work, side)
    else:
        work = a.workdir.resolve()
        against = json.loads((work / "package.json").read_text())
        side = package_side(a.package or against["chain"], a.parallel or against["parallel"])
    compare(work, side)


if __name__ == "__main__":
    main(sys.argv[1:])
