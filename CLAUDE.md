# ai-pdlc

APM packages for AI product development. Each package is a folder at the root with its own `apm.yml`, `.apm/`, `tests/` and README; [README.md](README.md) lists them and says how the repo is organised.

- **Before starting or changing a package,** read `.claude/rules/packages.md`: how a package is built with APM, and the rules every package here follows.
- **Before adding or changing an agent in a package,** read `.claude/rules/package-agents.md`.
- **Before changing or testing `bootstrap`,** read `.claude/rules/bootstrap.md`: which test to run after which change.
- **After every change to a package,** run its fast checks: `<package>/tests/checks.py`.
