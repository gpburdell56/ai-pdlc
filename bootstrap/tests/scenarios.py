#!/usr/bin/env python3
"""Read the e2e scenarios in tests/scenarios/*.md, for e2e.py and logs.py.

A scenario file is named NN-name.md. Its front matter holds what the run reads:

    starts from: baseline | <scenario>   the state it starts in
    in full run: yes | no                 part of the default run
    checks: plan-committed, plan-removed  check functions in e2e.py (optional)
    remote: github                        runs only in a GitHub run (optional)
    held merges: 2                        steps after which the script doesn't play the
                                          user's merge, so a built branch stays unmerged
                                          into the next step (optional)
    changes nothing: 3                    steps whose request must leave specs, tests and code as
                                          they were, such as one against a recorded reason; only
                                          specs/findings.md may change (optional)
    nobody answers: 1                     steps with a command whose session isn't told to choose
                                          an answer itself and take every confirmation as given,
                                          as a change in plain words never is (optional)
    side by side: 1+2, 3+4                steps that run at the same time, each in its own
                                          clone, as two people would work; the script plays
                                          the user's merges once all of them end (optional)
    empties: glossary                     what the script puts back to the package's empty
                                          template on main before the first step (optional)
    no remote: yes                        the clone has no remote while a session runs, and the
                                          constitution says so; local runs only (optional)

and its body has ## Why, ## Requests (a numbered list, one request per step: a command,
or a change asked for in plain words) and
## What to look for (questions for the person reading the run). A GitHub scenario
may have ## Issues, a numbered list of issues e2e.py files in the test repo before
its first step, each `N. **<title>** (<label>) <body>` (the label is optional); a
request names one as `{issue N}`, which becomes its number. A request may also name
`{branch N}`, the branch step N left its clone on, and `{unmerged}`, a built branch the
script couldn't merge; a step whose branch doesn't exist is skipped.

A scenario runs on the state the one it starts from leaves, or on any later state
of the same run: in one clone, the full run goes through the scenarios in file order.
With --jobs, e2e.py runs them in lanes instead: a scenario continues the lane that
ends with the one it starts from, or forks a new lane from that one's tag.

Usage: tests/scenarios.py [--dir DIR] order [NAME...]   scenarios to run, in order
       tests/scenarios.py [--dir DIR] lanes [NAME...]   "<starts from>\t<name,name,...>" per lane
       tests/scenarios.py [--dir DIR] get NAME FIELD     one field (checks: one per line)
       tests/scenarios.py [--dir DIR] steps NAME         "<n>-<skill, or change>\\t<request>" per step
       tests/scenarios.py [--dir DIR] check E2E_PY E2E_MD  problems, exit 1 if any
"""
import argparse
import re
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent / "scenarios"
EMPTIES = ("glossary",)
STEP_LISTS = ("held merges", "changes nothing", "nobody answers")  # fields that list step numbers
PLAIN = "change"
SECTIONS = ("## Why", "## Requests", "## What to look for")
ISSUE = re.compile(r"^(\d+)\.\s+\*\*(.+?)\*\*\s*(?:\((\w[\w-]*)\)\s*)?(.*)$", re.M)
ISSUE_REF = re.compile(r"\{issue (\d+)\}")
BRANCH_REF = re.compile(r"\{branch (\d+)\}")
REF = re.compile(r"\{(issue \d+|branch \d+|unmerged)\}")


def parse(path):
    text = path.read_text()
    s = {"name": re.sub(r"^\d+-", "", path.stem), "file": path.name, "checks": [], "requests": []}
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    for line in (m.group(1).splitlines() if m else []):
        key, _, value = line.split("#", 1)[0].partition(":")
        if key.strip():
            s[key.strip()] = value.strip()
    for field in STEP_LISTS:
        raw = s.get(field, "")
        s[field] = [int(x) for x in re.split(r"[,\s]+", raw) if x.isdigit()]
        s[f"{field} raw"] = raw
    if isinstance(s.get("checks"), str):
        s["checks"] = [c.strip() for c in s["checks"].split(",") if c.strip()]
    s["sections"] = [h for h in SECTIONS if re.search("^" + re.escape(h) + "$", text, re.M)]
    req = re.search(r"^## Requests\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if req:
        s["requests"] = re.findall(r"^\d+\.\s+(.+)$", req.group(1), re.M)
    iss = re.search(r"^## Issues\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    s["issues"] = [{"title": m.group(2).strip(), "label": m.group(3), "body": m.group(4).strip()}
                   for m in ISSUE.finditer(iss.group(1))] if iss else []
    return s


def request(text, values):
    """The request with each {issue N}, {branch N} and {unmerged} replaced by its value, or
    None when one has none, such as {unmerged} when every branch merged."""
    if not all(values.get(name) for name in REF.findall(text)):
        return None
    return REF.sub(lambda m: values[m.group(1)], text)


def load(folder=DIR):
    return {s["name"]: s for s in (parse(p) for p in sorted(Path(folder).glob("[0-9]*.md")))}


def held(s, step):
    """Whether the script holds back the user's merge after this step (e.g. 2-build)."""
    return int(step.split("-", 1)[0]) in s.get("held merges", [])


def steps(s):
    """Step names: the request's number and its skill, e.g. 2-spec, or 2-change when it is in plain words."""
    return [f"{i}-{r.split()[0][1:] if r.startswith('/') else PLAIN}" for i, r in enumerate(s["requests"], 1)]


def plain(step):
    """Whether a step's request is a change asked for in plain words, with no command."""
    return step.endswith(f"-{PLAIN}")


def side_by_side(s):
    """The step numbers of each side-by-side group, or None if the field isn't valid."""
    out, last = [], 0
    for part in filter(None, (p.strip() for p in s.get("side by side", "").split(","))):
        if not re.fullmatch(r"\d+(\+\d+)+", part):
            return None
        numbers = [int(x) for x in part.split("+")]
        if numbers != list(range(numbers[0], numbers[0] + len(numbers))) or numbers[0] <= last \
                or numbers[-1] > len(s["requests"]):
            return None
        out.append(numbers)
        last = numbers[-1]
    return out


def groups(s):
    """The step names in the order they run: a list per group, one step unless side by side."""
    names, together = steps(s), {g[0]: g for g in side_by_side(s) or []}
    out, i = [], 1
    while i <= len(names):
        g = together.get(i, [i])
        out.append([names[n - 1] for n in g])
        i += len(g)
    return out


def order(folder=DIR, names=None, remote="local"):
    all_ = load(folder)
    if not names:
        names = [n for n, s in all_.items() if s.get("in full run") == "yes"
                 and s.get("remote", remote) == remote]
    for n in names:
        if n not in all_:
            raise ValueError(f"no scenario named {n}")
        if all_[n].get("remote", remote) != remote:
            raise ValueError(f"{n} runs only with --{all_[n]['remote']}")
    for i, n in enumerate(names[1:], 1):
        if all_[n].get("starts from") not in names[:i]:
            raise ValueError(f"{n} starts from {all_[n].get('starts from')}, which isn't before it")
    return names


def lanes(folder=DIR, names=None):
    """[(starts from, [scenarios])]: chains that can run side by side, each in its own clone."""
    all_, out = load(folder), []
    for n in order(folder, names):
        start = all_[n].get("starts from")
        lane = next((l for _, l in out if l[-1] == start), None)
        if lane is not None:
            lane.append(n)
        else:
            out.append((start, [n]))
    return out


def problems(folder, e2e_py, e2e_md):
    all_, out = load(folder), []
    defined = [n.replace("_", "-") for n in re.findall(r"^(?:def )?check_(\w+)\(", e2e_py, re.M)]
    for n, s in all_.items():
        for h in SECTIONS:
            if h not in s["sections"]:
                out.append(f"{n}: no {h}")
        if not s["requests"]:
            out.append(f"{n}: no requests")
        if s.get("in full run") not in ("yes", "no"):
            out.append(f"{n}: in full run {s.get('in full run')}, not yes or no")
        start = s.get("starts from")
        if start != "baseline" and start not in all_:
            out.append(f"{n}: starts from {start}, which isn't baseline or a scenario")
        if "empties" in s and s["empties"] not in EMPTIES:
            out.append(f"{n}: empties {s['empties']}, not {' or '.join(EMPTIES)}")
        if s.get("no remote", "yes") != "yes":
            out.append(f"{n}: no remote {s['no remote']}, not yes")
        if "no remote" in s and (s.get("side by side") or s.get("remote")):
            out.append(f"{n}: no remote goes with neither side by side nor remote: each needs one")
        for field in STEP_LISTS:
            raw = s.get(f"{field} raw", "")
            numbers = [x for x in re.split(r"[,\s]+", raw) if x]
            if any(not x.isdigit() or not 1 <= int(x) <= len(s["requests"]) for x in numbers):
                out.append(f"{n}: {field} {raw}: each must be a step number")
        if side_by_side(s) is None:
            out.append(f"{n}: side by side {s['side by side']}: each must be steps that follow each other, "
                       "such as 1+2")
        together = {i: g[0] for g in side_by_side(s) or [] for i in g}
        for i, r in enumerate(s["requests"], 1):
            for b in BRANCH_REF.findall(r):
                if not 1 <= int(b) < together.get(i, i):
                    out.append(f"{n}: step {i} names {{branch {b}}}, which isn't done before it")
        for c in s["checks"]:
            if c not in defined:
                out.append(f"{n}: no check named {c} in e2e.py")
        if s.get("remote", "github") != "github":
            out.append(f"{n}: remote {s['remote']}, not github")
        for r in s["requests"]:
            for i in ISSUE_REF.findall(r):
                if s.get("remote") != "github" or int(i) > len(s["issues"]):
                    out.append(f"{n}: names {{issue {i}}}, but it isn't a GitHub scenario with that issue")
    full = [n for n, s in all_.items() if s.get("in full run") == "yes"]
    for i, n in enumerate(full):
        start = all_[n].get("starts from")
        ok = start in full[:i] or (i == 0 and start == "baseline")
        if not ok and not any(p.startswith(f"{n}: starts from {start}, which") for p in out):
            out.append(f"{n}: starts from {start}, which isn't before it in the full run")
    for c in defined:
        if f"`{c}`" not in e2e_md:
            out.append(f"e2e.md has no row for check {c}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("command", choices=["order", "lanes", "get", "steps", "check"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args(argv)
    try:
        if a.command == "order":
            print("\n".join(order(a.dir, a.args)))
        elif a.command == "lanes":
            print("\n".join(f"{start}\t{','.join(names)}" for start, names in lanes(a.dir, a.args)))
        elif a.command == "get":
            name, field = a.args
            value = load(a.dir)[name].get(field, "")
            print("\n".join(value) if isinstance(value, list) else value)
        elif a.command == "steps":
            s = load(a.dir)[a.args[0]]
            for step, request in zip(steps(s), s["requests"]):
                print(f"{step}\t{request}")
        else:
            found = problems(a.dir, Path(a.args[0]).read_text(), Path(a.args[1]).read_text())
            for p in found:
                print(p)
            return 1 if found else 0
    except (ValueError, KeyError) as e:
        print(f"scenarios.py: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
