"""Git refuses a push to main and a code push without a change-log entry.

2026-12-03: three commits went straight to main; one broke every batch land until #343 and
one turned CI red for every open PR. tools/git_guard.py is a pre-push hook that stops that.
Played on a real throwaway repo and its bare remote with real `git push`:
 * a push to main is refused, also as HEAD:main from a detached worktree (how it happened);
 * a branch with code and no entry is refused, the same branch with an entry goes through;
 * a WIP checkpoint and a records-only branch go through; deleting a branch goes through;
 * installing twice is fine, and somebody else's hook is never replaced;
 * a push to main from a Full access turn of the desk app goes through (user order 2026-12-11).
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "git refuses a push straight to main and code without a change-log entry"
SLOW = False


def _git(cwd, *a, ok=True):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if ok and r.returncode:
        raise AssertionError("git %s: %s" % (" ".join(a), r.stderr))
    return r


def _commit(repo, title, **files):
    for name, text in files.items():
        p = repo / name.replace("__", "/").replace("_md", ".md").replace("_py", ".py")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", title)


def _in_full_job(job_name, argv, cwd=None, data=b""):
    """Run argv the way the desk app runs a Full access turn: a child waits, is put in the named job, then starts it."""
    import ctypes
    k = ctypes.WinDLL("kernel32")
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    wait = ("import subprocess,sys; d=sys.stdin.buffer.read(); "
            "r=subprocess.run(sys.argv[1:], input=d, capture_output=True); "
            "sys.stdout.buffer.write(r.stdout); sys.stderr.buffer.write(r.stderr); sys.exit(r.returncode)")
    job = k.CreateJobObjectW(None, job_name)
    try:
        child = subprocess.Popen([sys.executable, "-c", wait, *argv], cwd=cwd, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not k.AssignProcessToJobObject(job, int(child._handle)):
            raise AssertionError("could not put the child in the job")
        out, err = child.communicate(data, timeout=60)
        return child.returncode, out, err.decode("utf-8", "replace")
    finally:
        k.CloseHandle(job)


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import git_guard as G
    src = (F.QC / "checks" / "check_changelog.py").read_text(encoding="utf-8")
    exempt = re.search(r"^EXEMPT = (\(.*?\))", src, re.S | re.M).group(1)
    t.eq(G.EXEMPT, eval(exempt), "the guard and check_changelog excuse the same paths")     # noqa: S307

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        _git(tmp, "init", "-q", "--bare", "-b", "main", "origin.git")
        repo = tmp / "repo"
        _git(tmp, "clone", "-q", str(tmp / "origin.git"), str(repo))
        _git(repo, "checkout", "-q", "-B", "main")
        _commit(repo, "base", a_py="1\n")
        _git(repo, "push", "-q", "origin", "main")          # before the guard exists
        hooks = G.hooks_dir(str(repo))
        t.eq(G.install(hooks), "installed", "the guard installs")
        t.eq((G.install(hooks), G.state(hooks)), ("installed", "installed"), "installing twice is fine")

        def push(cwd, spec):
            r = _git(cwd, "push", "-q", "origin", spec, ok=False)
            return r.returncode == 0, r.stderr
        wt = tmp / "wt"
        _git(repo, "worktree", "add", "-q", "--detach", str(wt), "origin/main")
        _commit(wt, "feat: straight to main", a_py="2\n", docs__changelog__entries__x_md="e\n")
        good, err = push(wt, "HEAD:main")
        t.ok(not good and "pull request" in err, "HEAD:main from a detached worktree is refused, with what to do", err)
        t.eq(_git(repo, "ls-remote", "origin", "main").stdout.split()[0], _git(repo, "rev-parse", "main").stdout.strip(),
             "main on the remote did not move")
        if sys.platform == "win32":
            before = _git(repo, "ls-remote", "origin", "main").stdout.split()[0]
            code, _out, err = _in_full_job(G.FULL_JOB, ["git", "push", "-q", "origin", "HEAD:main"], cwd=wt)
            t.ok(code == 0 and "Full access" in err, "a Full access turn of the desk app may push main", err)
            _git(wt, "push", "-q", "--no-verify", "-f", "origin", before + ":refs/heads/main")   # put the test remote back
        good, err = push(wt, "HEAD:refs/heads/ai/with-entry")
        t.ok(good, "the same commit goes to a branch: it has its entry", err)

        _git(repo, "checkout", "-q", "-b", "ai/no-entry")
        _commit(repo, "fix: no entry", a_py="3\n")
        good, err = push(repo, "HEAD:refs/heads/ai/no-entry")
        t.ok(not good and "changelog.py new" in err, "code without an entry is refused, with the command", err)
        _git(repo, "commit", "-q", "--amend", "-m", "WIP: checkpoint")
        good, err = push(repo, "HEAD:refs/heads/ai/no-entry")
        t.ok(good, "a WIP checkpoint may go to a branch", err)
        good, err = push(repo, ":refs/heads/ai/no-entry")
        t.ok(good, "deleting a branch is not judged", err)
        _git(repo, "checkout", "-q", "-B", "ai/notes", "main")
        _commit(repo, "task notes", handoff__x_md="n\n")
        good, err = push(repo, "HEAD:refs/heads/ai/notes")
        t.ok(good, "records alone need no entry", err)

        # one rule set: the parts build every rule file, by hand is refused
        for f, text in (("tools/build_ai_rules.py", (F.CODE / "tools" / "build_ai_rules.py").read_text(encoding="utf-8")),
                        ("docs/ai_rules/a.md", "rule one\n"), ("docs/ai_rules/manifest.json", json.dumps({"targets": [
                            {"path": n, "newline": "lf", "banner": False, "parts": ["a.md"]} for n in G.RULE_FILES]}))):
            (repo / f).parent.mkdir(parents=True, exist_ok=True)
            (repo / f).write_text(text, encoding="utf-8", newline="")
        _commit(repo, "rules")
        shown = [_git(repo, "show", "HEAD:" + n, ok=False).stdout for n in G.RULE_FILES]
        t.ok(all("rule one" in x for x in shown), "a commit of a rule part carries every rule file, built", shown)
        (repo / "AGENTS.md").write_text("by hand\n")
        _git(repo, "add", "-A")
        r = _git(repo, "commit", "-qm", "by hand", ok=False)
        t.ok(r.returncode and "docs/ai_rules/" in r.stderr and (repo / "AGENTS.md").read_text() == "by hand\n",
             "a rule file edited by hand is refused, and the edit is not thrown away", r.stderr)

        other = tmp / "otherhooks"
        other.mkdir()
        (other / "pre-push").write_text("#!/bin/sh\necho theirs\n")
        G.install(other)
        t.contains((other / "pre-push").read_text(), "theirs", "somebody else's hook is left alone")
        t.ok(_git(repo, "rev-parse", "HEAD").returncode == 0 and (other / "pre-commit").is_file(), "and the free hook names are used")

        # a stale worktree behind origin/main never downgrades the installed guard
        _git(repo, "checkout", "-q", "-f", "main")
        _commit(repo, "guard v1", tools__git_guard_py="# v1-guard\n")
        _git(repo, "push", "-q", "--no-verify", "origin", "main")
        stale = tmp / "stale_wt"
        _git(repo, "worktree", "add", "-q", "--detach", str(stale), "origin/main")
        _commit(repo, "guard v2", tools__git_guard_py="# v2-guard\n")
        _git(repo, "push", "-q", "--no-verify", "origin", "main")
        stale_hooks = tmp / "stale_hooks"
        G.install(stale_hooks, repo=stale)
        t.contains((stale_hooks / "mice_git_guard.py").read_text(encoding="utf-8"), "# v2-guard",
                   "a stale worktree installs origin/main's guard instead of downgrading to its own copy")
        t.eq(G.state(stale_hooks, repo=stale), "installed", "and sees the origin/main guard as up to date")
        (stale / "tools" / "git_guard.py").write_text("# local-v3-guard\n", encoding="utf-8")
        G.install(stale_hooks, repo=stale)
        t.contains((stale_hooks / "mice_git_guard.py").read_text(encoding="utf-8"), "# local-v3-guard",
                   "while a local edit on the branch still wins when developing a newer guard")

    flow = (F.CODE / ".github" / "workflows" / "direct-push.yml").read_text(encoding="utf-8")
    t.ok("branches: [main]" in flow and "listPullRequestsAssociatedWithCommit" in flow and "pull_request" not in flow.split("permissions:")[0],
         "a commit that still reaches main without a pull request is reported on GitHub")
    ensure = (F.CODE / "tools" / "pc_assistant_ensure.py").read_text(encoding="utf-8")
    t.contains(ensure, "git_guard.install(d)", "the start-of-task command every AI runs installs the guard")
