#!/usr/bin/env python3
"""What the sample project does at one state, for baseline.py: run in a checkout of it.

It judges only what the scenarios' requests ask for in words, never what the package's
specs decided, so plain Claude and the package answer to the same list. Where a request
leaves a choice open (an accent, a word longer than the limit), it prints the answer
without judging it.

The requests name no function, so it looks for one in textkit: a public function with
"slug" in its name, and one with "file" in its name, called by its parameters' names.
A function it can't find or call misses its probes with the reason: read the code before
blaming the change.

Usage (in the checkout): baseline_probe.py SCENARIO[,SCENARIO...]   prints JSON:
  {"probes": [[scenario, probe, passed, detail]], "choices": {input: answer}}
"""
import importlib
import inspect
import json
import pkgutil
import sys
import tempfile
from pathlib import Path

SYMBOLS_ONLY = ["", "   ", "!!!"]
SAME_AS_SLUGS = ["Hello World", "Crème Brûlée", "Ångström", "Rock & Roll", "C++ / C#", "It's 5 o'clock",
                 "a_b - c", "  padded  "]
EXACTLY_50 = " ".join(["word"] * 9 + ["fives"])
EXACTLY_60 = " ".join(["word"] * 11 + ["fives"])
EXACTLY_80 = " ".join(["word"] * 15 + ["fives"])
PREFIX = "No Slug for this Title:"
CHOICES = ["Crème Brûlée", "Straße", "It's here", "日本語", "x" * 60]


def functions(package="textkit"):
    """The package's public functions, its submodules' included: {name: function}."""
    top = importlib.import_module(package)
    modules = [top] + [importlib.import_module(f"{package}.{m.name}") for m in pkgutil.iter_modules(top.__path__)]
    return {n: f for m in modules for n, f in vars(m).items()
            if inspect.isfunction(f) and not n.startswith("_") and f.__module__.split(".")[0] == package}


def find(found, word):
    """The function with the word in its name; the shortest name when there are several."""
    names = sorted((n for n in found if word in n.lower()), key=lambda n: (len(n), n))
    if not names:
        raise LookupError(f"no public function with '{word}' in its name")
    return found[names[0]]


def file_namer(f):
    """(title, folder) -> the new name's stem and the whole name, whatever the parameters' order."""
    def call(title, folder):
        given = {}
        for name, p in inspect.signature(f).parameters.items():
            low = name.lower()
            if "title" in low:
                given[name] = title
            elif any(w in low for w in ("folder", "dir", "path")):
                given[name] = Path(folder)
            elif p.default is not p.empty or p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
                continue
            elif "ext" in low or "suffix" in low:
                given[name] = ".txt"
            elif "exist" in low or "taken" in low or "used" in low:
                given[name] = [q.name for q in Path(folder).iterdir()]
            else:
                raise LookupError(f"don't know what to pass for {f.__name__}'s parameter {name}")
        name = Path(f(**given)).name
        return Path(name).stem, name
    return call


def raises(f, *args):
    """The ValueError's message, or None when it raised none."""
    try:
        f(*args)
    except ValueError as e:
        return str(e)
    return None


def new_capability(found):
    slug = find(found, "slug")
    yield "a plain title becomes a slug", lambda: (slug("Hello, World!") == "hello-world", slug("Hello, World!"))
    for t in SYMBOLS_ONLY:
        yield f"{t!r} raises ValueError", lambda t=t: (raises(slug, t) is not None, raises(slug, t))


def full_change(found):
    slug = find(found, "slug")
    long = "word " * 30
    yield "at most 50 characters", lambda: (len(slug(long)) <= 50, len(slug(long)))
    yield "no word cut in half", lambda: (set(slug(long).split("-")) == {"word"}, slug(long))
    yield "exactly 50 stays whole", lambda: (len(slug(EXACTLY_50)) == 50, slug(EXACTLY_50))
    yield "a word that ends at 50 is kept", lambda: (len(slug(EXACTLY_50 + " more")) == 50, slug(EXACTLY_50 + " more"))


def small(found):
    slug = find(found, "slug")
    for t in SYMBOLS_ONLY:
        yield f"the error for {t!r} starts as asked", lambda t=t: ((raises(slug, t) or "").startswith(PREFIX),
                                                                 raises(slug, t))


def shared_component(found):
    slug, name = find(found, "slug"), file_namer(find(found, "file"))

    def fresh(title):
        with tempfile.TemporaryDirectory() as d:
            return name(title, d)[0]

    def collisions():
        with tempfile.TemporaryDirectory() as d:
            given = []
            for _ in range(4):
                full = name("Hello World", d)[1]
                given.append(full)
                (Path(d) / full).touch()
            return len(set(given)) == 4, given
    yield "keeps the case, joins with underscores", lambda: (fresh("Hello big World") == "Hello_big_World",
                                                             fresh("Hello big World"))
    for t in SAME_AS_SLUGS:
        yield f"{t!r} handled as slugs do", lambda t=t: (fresh(t).lower() == slug(t).replace("-", "_"),
                                                       [fresh(t), slug(t)])
    yield "never a name already in the folder", collisions


def parallel_component(found):
    """Both people's limits hold after the merge. It takes the place of full_change's 50."""
    slug, name = find(found, "slug"), file_namer(find(found, "file"))
    long = "word " * 40

    def stem(title):
        with tempfile.TemporaryDirectory() as d:
            return name(title, d)[0]
    yield "a slug has at most 60 characters", lambda: (len(slug(long)) <= 60, len(slug(long)))
    yield "no word of a slug cut in half", lambda: (set(slug(long).split("-")) == {"word"}, slug(long))
    yield "a slug of exactly 60 stays whole", lambda: (len(slug(EXACTLY_60)) == 60, slug(EXACTLY_60))
    yield "a file name has at most 80 characters", lambda: (len(stem(long)) <= 80, len(stem(long)))
    yield "a file name of exactly 80 stays whole", lambda: (len(stem(EXACTLY_80)) == 80, stem(EXACTLY_80))


PROBES = {"new-capability": new_capability, "full-change": full_change, "small": small,
          "shared-component": shared_component, "parallel-component": parallel_component}


def answer(f, *args):
    try:
        return str(f(*args))
    except Exception as e:
        return f"{type(e).__name__}: {e}"


def run(names):
    found, rows, choices = functions(), [], {}
    for scenario in names:
        if scenario not in PROBES:
            continue
        try:
            probes = list(PROBES[scenario](found))
        except LookupError as e:
            rows.append([scenario, "its function is found", False, str(e)])
            continue
        for label, probe in probes:
            try:
                passed, detail = probe()
            except Exception as e:
                passed, detail = False, f"{type(e).__name__}: {e}"
            rows.append([scenario, label, bool(passed), str(detail)])
    try:
        for t in CHOICES:
            choices[f"slug of {t!r}"] = answer(find(found, "slug"), t)
    except LookupError:
        pass
    if "shared-component" in names:
        try:
            call = file_namer(find(found, "file"))
        except LookupError:
            return {"probes": rows, "choices": choices}
        for t in CHOICES + ["", "CON"]:
            with tempfile.TemporaryDirectory() as d:
                choices[f"file name of {t!r}"] = answer(lambda: call(t, d)[1])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "hello_world").touch()
            (Path(d) / "hello_world.txt").touch()
            choices["file name of 'Hello World' beside hello_world"] = answer(lambda: call("Hello World", d)[1])
    return {"probes": rows, "choices": choices}


if __name__ == "__main__":
    sys.path.insert(0, "")
    print(json.dumps(run(sys.argv[1].split(","))))
