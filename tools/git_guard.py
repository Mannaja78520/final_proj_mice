#!/usr/bin/env python3
"""Stops the two git mistakes that cost the most: a push straight to main, and a code
change pushed without its change-log entry.

    python tools/git_guard.py install      put it into this repo's git hooks (all worktrees; safe to repeat)
    python tools/git_guard.py status       installed / old / not installed
    python tools/git_guard.py remove       take it out again

2026-12-03: three commits went straight to main with one or two checks run. One broke
every batch land until #343, one turned CI red for everybody. A rule in a text file did
not stop it; git does. The hook is a COPY in the shared .git folder, so worktrees on old
commits are guarded too. A commit whose title starts with "WIP" (or the tools' own "handoff", "claim", "batch", "Merge") may be
pushed to a branch without an entry (CI still asks for it). It only reads git, so it adds well under a second to a push.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

MARK = "# mice git guard"
MAIN = ("refs/heads/main", "refs/heads/master")
# Same list as EXEMPT in qc/checks/check_changelog.py (check_git_guard compares them).
EXEMPT = ("docs/changelog/", "docs/CHANGELOG.md", "docs/systems/", "docs/PLAN.html", "docs/BRIDGE.md",
          "handoff/", "qc/last_run.log", "promt.md", "PATCHES.md")
ENTRY = "docs/changelog/entries/"
HOOK = """#!/bin/sh
%s
d="$(dirname "$0")"
for py in python python3 py; do
  if command -v "$py" >/dev/null 2>&1; then exec "$py" "$d/mice_git_guard.py" pre-push "$@"; fi
done
exit 0
""" % MARK


def git(*args, cwd=None):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout.strip() if r.returncode == 0 else None


def judge(line):
    """None when one pre-push line "<local ref> <local sha> <remote ref> <remote sha>" is fine, else why not."""
    parts = line.split()
    if len(parts) != 4:
        return None
    _local, sha, remote, _old = parts
    if remote in MAIN:
        return ("a push straight to main is not allowed. Push your branch and open a pull request:\n"
                "    git push -u origin HEAD:refs/heads/<your-ai>/<topic>\n    gh pr create --draft\n"
                "then add the label batch-ready when its own checks are green.")
    if not sha.strip("0") or not remote.startswith("refs/heads/"):
        return None                                        # deleting a branch, or a tag
    title = git("log", "-1", "--format=%s", sha) or ""
    if re.match(r"(?i)\s*(wip|handoff|merge|claim|batch)\b", title):
        return None
    base = git("merge-base", "origin/main", sha)
    if not base:
        return None
    files = (git("diff", "--name-only", base, sha) or "").splitlines()
    if any(f.startswith(ENTRY) for f in files) or not [f for f in files if not f.startswith(EXEMPT)]:
        return None
    return ("this branch changes code but has no change-log entry. Add one:\n"
            "    python tools/changelog.py new <slug> \"<title>\" --kind new|improved|fixed --area <area>\n"
            "    python tools/changelog.py build\n"
            "or start the commit title with WIP for a checkpoint.")


def pre_push(stdin):
    why = [w for w in (judge(x) for x in stdin.read().splitlines()) if w]
    if not why:
        return 0
    print("\nSTOPPED by the mice git guard: " + "\n".join(dict.fromkeys(why)) + "\n", file=sys.stderr)
    return 1


def hooks_dir(cwd=None):
    common = git("rev-parse", "--path-format=absolute", "--git-path", "hooks", cwd=cwd)
    return Path(common) if common else None


def state(d):
    hook, body = d / "pre-push", d / "mice_git_guard.py"
    if not hook.is_file() or MARK not in hook.read_text(encoding="utf-8", errors="replace"):
        return "not installed"
    same = body.is_file() and body.read_bytes() == Path(__file__).read_bytes()
    return "installed" if same else "old"


def install(d):
    """Never replaces somebody else's pre-push hook."""
    hook = d / "pre-push"
    if hook.is_file() and MARK not in hook.read_text(encoding="utf-8", errors="replace"):
        return "another pre-push hook is already there; left alone: %s" % hook
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / ("mice_git_guard.%d.tmp" % os.getpid())       # a push may be reading it right now
    tmp.write_bytes(Path(__file__).read_bytes())
    os.replace(tmp, d / "mice_git_guard.py")
    hook.write_bytes(HOOK.encode())
    hook.chmod(0o755)
    return "installed"


def main(argv):
    what = argv[0] if argv else "status"
    if what == "pre-push":
        return pre_push(sys.stdin)
    d = hooks_dir(str(Path(__file__).resolve().parent))
    if d is None:
        print("Not a git repository; nothing to guard.")
        return 0
    if what == "install":
        print("Git guard: %s" % install(d))
    elif what == "remove":
        if state(d) != "not installed":
            (d / "pre-push").unlink()
            (d / "mice_git_guard.py").unlink(missing_ok=True)
        print("Git guard: removed")
    elif what == "status":
        print("Git guard: %s" % state(d))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
