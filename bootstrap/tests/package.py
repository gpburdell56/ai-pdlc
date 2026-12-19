"""The package's own scripts, for the test tools to share (one parser for each
fixed line). trace.py is loaded under its own name: "trace" is also a module of
the standard library."""
import importlib.util
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / ".apm" / "skills"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


trace = _load("pdlc_trace", SKILLS / "retro" / "scripts" / "trace.py")
