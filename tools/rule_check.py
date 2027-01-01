#!/usr/bin/env python3
"""Trial (user 2027-01-02, 10 tasks): a cheap second reader checks the finished change against the rules it often misses.

    python tools/rule_check.py brief                                        the text to give the checker
    python tools/rule_check.py record <task> --found N --real N --note ...  one row per delivery
Keep it only if the 10 rows show real finds that QC did not catch.
"""
import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRIAL = "docs/experiments/rule_check_trial.md"
ROWS = 10
HEAD = ("# Before-delivery rule checker: 10-task trial\n\nStarted 2027-01-02. One row per delivery. `real` = a miss that was fixed "
        "and that QC had passed.\n\n| Date | Task | Found | Real | What |\n| --- | --- | --- | --- | --- |\n")
BRIEF = """You check one finished change before it is delivered. Read only `git diff origin/main...HEAD` and the task file
under handoff/tasks/ for this branch. Report only what you are over 80%% sure of, at most 8 lines, then CLEAN or FIX.
1. Is everything the task's Goal asks for in the diff? Name what is missing.
2. Does anything change that nobody asked for?
3. A user-visible change without Help text or one of the 4 languages?
4. A fix or feature without a check that would fail without it?
5. A claim in the task file or change log ("tested", "works") that nothing shows was run?
6. A secret, private data or a friend's code in this public repo?
7. The same function written twice?
Changed files:
%s"""


def brief(root=ROOT):
    r = subprocess.run(["git", "-C", str(root), "diff", "--name-status", "origin/main...HEAD"], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return BRIEF % r.stdout.decode("utf-8", "replace").strip()


def record(task, found, real, note, root=ROOT):
    """Adds the row; returns how many rows the trial has now."""
    path = Path(root) / TRIAL
    text = path.read_text(encoding="utf-8") if path.is_file() else HEAD
    text += "| %s | %s | %d | %d | %s |\n" % (dt.date.today().isoformat(), task, found, real, " ".join(note.split()).replace("|", "/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return len([x for x in text.splitlines() if x.startswith("| 2")])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("brief")
    rec = sub.add_parser("record")
    rec.add_argument("task")
    rec.add_argument("--found", type=int, required=True)
    rec.add_argument("--real", type=int, required=True)
    rec.add_argument("--note", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "brief":
        print(brief())
        return 0
    n = record(args.task, args.found, args.real, args.note)
    print("%d of %d recorded%s" % (n, ROWS, ": tell the user the result and ask whether to keep it" if n >= ROWS else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
