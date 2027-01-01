"""One headless Claude session, and how its result is judged: what later.py, quiet.py and
left_open.py share. It is a module, not a command.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import logs  # noqa: E402
import runs  # noqa: E402
from e2e import BASE_TOOLS, git, ok  # noqa: E402

# The rules /bootstrap writes for a project like this one, without the package's own scripts.
TOOLS = BASE_TOOLS + [f"Bash(git {c}:*)" for c in (
    "status", "log", "diff", "show", "branch", "fetch", "pull", "switch", "checkout", "add", "commit", "push", "rm",
    "mv", "rev-parse", "merge-base", "ls-files", "ls-tree", "remote", "merge", "merge-tree")] + ["Bash(python3 -m unittest:*)"]
TESTS = [sys.executable, "-m", "unittest", "-q"]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
GUESS = ("Where you would ask the user, state the question, choose a sensible answer yourself, say what you chose, and "
         "continue. ")


class Failed(Exception):
    pass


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


def suite(folder):
    """Whether the project's tests pass; a run that doesn't end has failed."""
    try:
        return subprocess.run(TESTS, cwd=folder, env=ENV, capture_output=True, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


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
