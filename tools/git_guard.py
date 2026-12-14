#!/usr/bin/env python3
"""Stops the two git mistakes that cost the most: a push straight to main, and a code
change pushed without its change-log entry. It also keeps the AI rules one set: a commit that changes
docs/ai_rules/ rebuilds every rule file, and one that edits a built rule file by hand is refused.

    python tools/git_guard.py install      put it into this repo's git hooks (all worktrees; safe to repeat)
    python tools/git_guard.py status       installed / old / not installed
    python tools/git_guard.py remove       take it out again

A push from a Full access turn of the user's desk app is not judged (full_access below).

2026-12-03: three commits went straight to main with one or two checks run. One broke
every batch land until #343, one turned CI red for everybody. A rule in a text file did
not stop it; git does. The hook is a COPY in the shared .git folder, so worktrees on old
commits are guarded too. A commit whose title starts with "WIP" (or the tools' own "handoff", "claim", "batch", "Merge") may be
pushed to a branch without an entry (CI still asks for it). It only reads git, so it adds well under a second to a push.
"""
import ctypes
import os
import re
import subprocess
import sys
from pathlib import Path

MARK = "# mice git guard"
FULL_JOB = "Local\\ai-full-access"
MAIN = ("refs/heads/main", "refs/heads/master")
# Same list as EXEMPT in qc/checks/check_changelog.py (check_git_guard compares them).
EXEMPT = ("docs/changelog/", "docs/CHANGELOG.md", "docs/systems/", "docs/PLAN.html", "docs/BRIDGE.md",
          "handoff/", "qc/last_run.log", "promt.md", "PATCHES.md")
ENTRY = "docs/changelog/entries/"
HOOKS = ("pre-push", "pre-commit", "post-merge")
HOOK = """#!/bin/sh
%s
d="$(dirname "$0")"
for py in python python3 py; do
  if command -v "$py" >/dev/null 2>&1; then exec "$py" "$d/mice_git_guard.py" %s "$@"; fi
done
exit 0
"""
RULE_PARTS = "docs/ai_rules/"
RULE_FILES = ("AI_RULES.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "tools/ai_brief.txt")


def git(*args, cwd=None):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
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


def full_access():
    """True inside a Full access turn of the desk app: it runs that turn in a named Windows job, which every process the
    turn starts is in too. The user ordered (2026-12-11) that this guard stands aside there, and only there. A variable
    or a file cannot pass for it; a program that sets out to make the same job can."""
    if os.name != "nt":
        return False
    k = ctypes.WinDLL("kernel32")
    k.OpenJobObjectW.restype = k.GetCurrentProcess.restype = ctypes.c_void_p
    k.OpenJobObjectW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
    k.IsProcessInJob.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    job = k.OpenJobObjectW(4, False, FULL_JOB)
    if not job:
        return False
    inside = ctypes.c_int()
    ok = k.IsProcessInJob(k.GetCurrentProcess(), job, ctypes.byref(inside))
    k.CloseHandle(job)
    return bool(ok and inside.value)


def pre_push(stdin):
    if full_access():
        print("mice git guard: Full access turn of the desk app, push not judged", file=sys.stderr)
        return 0
    why = [w for w in (judge(x) for x in stdin.read().splitlines()) if w]
    if not why:
        return 0
    print("\nSTOPPED by the mice git guard: " + "\n".join(dict.fromkeys(why)) + "\n", file=sys.stderr)
    return 1


def tool(*args):
    """Run one of this worktree's own tools; None when its branch does not have it."""
    top = git("rev-parse", "--show-toplevel")
    script = Path(top or ".") / "tools" / args[0]
    if not top or not script.is_file():
        return None
    return subprocess.run([sys.executable, str(script), *args[1:]], cwd=top, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode


def pre_commit():
    """One rule set: a changed part rebuilds every rule file into the same commit, and a rule file
    edited by hand is refused (the next build would throw the edit away)."""
    staged = (git("diff", "--cached", "--name-only") or "").splitlines()
    if any(f.startswith(RULE_PARTS) for f in staged):
        if tool("build_ai_rules.py") == 0:
            git("add", "--", *RULE_FILES)
        return 0
    if any(f in RULE_FILES for f in staged) and tool("build_ai_rules.py", "--check") not in (0, None):
        print("\nSTOPPED by the mice git guard: %s are generated. Change the rule in docs/ai_rules/ instead; the commit then "
              "rebuilds all of them.\n" % ", ".join(f for f in staged if f in RULE_FILES), file=sys.stderr)
        return 1
    return 0


def hooks_dir(cwd=None):
    common = git("rev-parse", "--path-format=absolute", "--git-path", "hooks", cwd=cwd)
    return Path(common) if common else None


def _ours(hook):
    return hook.is_file() and MARK in hook.read_text(encoding="utf-8", errors="replace")


def source_bytes(repo=None):
    """Bytes to install: prefer origin/main when this checkout is behind it on this file and has no local edits."""
    here = Path(__file__).resolve()
    top = Path(repo) if repo else here.parent.parent
    rel = "tools/git_guard.py"
    local_file = top / rel if repo and (top / rel).is_file() else here
    local = local_file.read_bytes()
    if not (top / ".git").exists():
        return local
    dirty = git("diff", "--name-only", "HEAD", "--", rel, cwd=top)
    ahead = git("log", "-1", "--format=%H", "origin/main..HEAD", "--", rel, cwd=top)
    behind = git("log", "-1", "--format=%H", "HEAD..origin/main", "--", rel, cwd=top)
    if behind and not dirty and not ahead:
        r = subprocess.run(["git", "-C", str(top), "show", "origin/main:" + rel], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0 and r.stdout:
            return r.stdout
    return local


def state(d, repo=None):
    got = [_ours(d / h) for h in HOOKS]
    if not any(got):
        return "not installed"
    body = d / "mice_git_guard.py"
    missing = [h for h in HOOKS if not (d / h).is_file()]
    same = body.is_file() and body.read_bytes().replace(b"\r\n", b"\n") == source_bytes(repo).replace(b"\r\n", b"\n")
    return "installed" if not missing and same else "old"


def install(d, repo=None):
    """Never replaces somebody else's hook."""
    d.mkdir(parents=True, exist_ok=True)
    theirs = [h for h in HOOKS if (d / h).is_file() and not _ours(d / h)]
    if len(theirs) == len(HOOKS):
        return "other hooks are already there; left alone: %s" % d
    tmp = d / ("mice_git_guard.%d.tmp" % os.getpid())       # a push may be reading it right now
    tmp.write_bytes(source_bytes(repo))
    os.replace(tmp, d / "mice_git_guard.py")
    for h in HOOKS:
        if h not in theirs:
            (d / h).write_bytes((HOOK % (MARK, h)).encode())
            (d / h).chmod(0o755)
    return "installed" + (" (left alone: %s)" % ", ".join(theirs) if theirs else "")


def main(argv):
    what = argv[0] if argv else "status"
    if what == "pre-commit":
        return pre_commit()
    if what in ("pre-push", "post-merge"):
        tool("gemini_guard.py", "parent")                   # the rule files above the repo follow main
        return pre_push(sys.stdin) if what == "pre-push" else 0
    d = hooks_dir(str(Path(__file__).resolve().parent))
    if d is None:
        print("Not a git repository; nothing to guard.")
        return 0
    if what == "install":
        print("Git guard: %s" % install(d))
    elif what == "remove":
        if state(d) != "not installed":
            for h in HOOKS:
                if _ours(d / h):
                    (d / h).unlink()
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
