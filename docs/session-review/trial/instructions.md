Review the recent Claude Code sessions of this project: where did the instructions they followed get in the way, or let a session go wrong?

1. **Read every log** in `short-logs/`, in order: one file per session, and one for each agent it started. Long texts are cut in the middle; the whole log is in `session-logs/`, under the same first eight characters.
2. **Read the instructions in force:** `CLAUDE.md` with what it imports, and everything in `.claude/`.
3. **Look for** a refused command, a step skipped or done another way than the instructions say, two instructions that disagree, and a script written for a step that should have had one. Look for trouble that repeats across sessions.
4. **Check each fault before you list it.** Find the lines in the log that show it. Read the instruction it is about as it is now: leave the fault out if the text already deals with it. Leave out what you wouldn't change, faults in the project's own code and specs, and what the way of running caused, such as a note in the request that nobody can answer.
5. **Say whose fault it is.** `apm.lock.yaml` lists the files each package installed. A file in no package's list is the project's own.
6. **Leave out what is already filed:** `package-issues.json` has the open issues of the package's repo.

Change nothing and send nothing. Answer with a numbered list, most important first. For each: the problem in one line; the evidence (which logs, what happened); the package or "this project", and the file; the change you propose.
