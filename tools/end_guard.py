"""Claude Stop hook: do not end with commits that exist only on this PC (user 2026-12-11).

Asks once per branch head, so a turn is never held in a loop. The main branch and detached heads are left alone."""
import json
import os
import subprocess
import sys
from pathlib import Path


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else ""


def check(cwd, data):
    """The reason to keep working, or "" to let the turn end."""
    if data.get("stop_hook_active") or os.environ.get("MICE_ADVISOR"):   # a read-only advisor cannot push
        return ""
    branch = git(cwd, "symbolic-ref", "--short", "-q", "HEAD")
    if branch in ("", "main", "master"):
        return ""
    count = git(cwd, "rev-list", "--count", "HEAD", "--not", "--remotes")
    if count in ("", "0"):
        return ""
    head = git(cwd, "rev-parse", "HEAD")
    gitdir = git(cwd, "rev-parse", "--absolute-git-dir")
    seen = Path(gitdir) / "end_guard_asked"
    if seen.is_file() and seen.read_text(encoding="utf-8") == head:
        return ""
    seen.write_text(head, encoding="utf-8")
    return ("%s commit(s) on %s exist only on this PC. Push them, and if the work is finished release your lease "
            "(python tools/handoff.py release <task> --agent <you>). Do not force or reset." % (count, branch))


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        why = check(data.get("cwd") or ".", data)
    except Exception as e:                                   # noqa: BLE001 - a broken guard must not stop the AI
        print("end guard: %s" % e, file=sys.stderr)
        return
    if why:
        print(json.dumps({"decision": "block", "reason": why}))


if __name__ == "__main__":
    main()
