"""Git worktree helpers for one-watcher-per-repo and per-branch job execution (user 2026-12-10).

Keeps watcher pid/state/log anchored at the repository's main worktree regardless of
which worktree starts it, and resolves or creates the dedicated worktree for each
task branch while refusing to run jobs on main.
"""
from contextlib import contextmanager
import errno
import os
import re
import subprocess
from pathlib import Path

PROTECTED_BRANCHES = frozenset(("", "-", "main", "master", "origin/main", "origin/master"))


def is_git_repo(path):
    """True when `path` is a git checkout (main worktree or linked worktree)."""
    try:
        return (Path(path) / ".git").exists()
    except OSError:
        return False


def is_protected_branch(branch):
    """True when `branch` is empty or the repository's main/master branch."""
    return (branch or "").strip() in PROTECTED_BRANCHES


def _default_run(cmd, cwd):
    try:
        p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)
    return p.returncode, p.stdout, p.stderr


def list_worktrees(root, run_fn=None):
    """Return [{path, branch, head, detached}] from `git worktree list --porcelain`."""
    root_p = Path(root)
    if not is_git_repo(root_p):
        return []
    runner = run_fn or _default_run
    rc, out, _ = runner(["git", "worktree", "list", "--porcelain"], root_p)
    if rc != 0 or not out:
        return []
    entries, cur = [], None
    for raw in out.splitlines():
        line = raw.strip()
        if not line:
            if cur:
                entries.append(cur)
                cur = None
            continue
        if line.startswith("worktree "):
            if cur:
                entries.append(cur)
            cur = {"path": Path(line[len("worktree "):]), "branch": "", "head": "", "detached": False}
        elif cur is not None:
            if line.startswith("HEAD "):
                cur["head"] = line[len("HEAD "):].strip()
            elif line.startswith("branch "):
                ref = line[len("branch "):].strip()
                cur["branch"] = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref
            elif line == "detached":
                cur["detached"] = True
    if cur:
        entries.append(cur)
    return entries


def main_worktree(path, run_fn=None):
    """Return the repository's main worktree path (first porcelain entry), else `path`."""
    p = Path(path).resolve()
    entries = list_worktrees(p, run_fn=run_fn)
    return entries[0]["path"].resolve() if entries else p


@contextmanager
def dispatch_lock(out_dir):
    """Serialize local dispatch decisions until their worker state is published."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Keep the file in place so every process locks the same file. Closing releases the lock.
    with (out_dir / "dispatch.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            yield False
        else:
            yield True


def worktree_for_branch(root, branch, run_fn=None):
    """Return the existing worktree Path checked out on `branch`, or None."""
    target = (branch or "").strip()
    if not target:
        return None
    for wt in list_worktrees(root, run_fn=run_fn):
        if wt["branch"] == target:
            return wt["path"].resolve()
    return None


def _worktree_dir(main_root, branch):
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", branch.strip()).strip("-.") or "task"
    base = Path(main_root).resolve().parent / ("wt_" + slug[:48])
    if not base.exists():
        return base
    for i in range(2, 100):
        cand = Path(main_root).resolve().parent / ("wt_%s-%d" % (slug[:44], i))
        if not cand.exists():
            return cand
    return base


def branch_known(root, branch, run_fn=None):
    """True when `branch` exists here or was fetched from origin."""
    runner = run_fn or _default_run
    return any(runner(["git", "show-ref", "--verify", "--quiet", ref + branch], root)[0] == 0
               for ref in ("refs/heads/", "refs/remotes/origin/"))


def ensure_worktree(root, branch, run_fn=None, start=None):
    """Find or create a worktree for `branch` beside the main worktree. Never returns main.

    `start` (such as origin/main) makes a branch that exists nowhere yet; without it that is an error.
    """
    target = (branch or "").strip()
    if is_protected_branch(target):
        return None, "refusing to run job on main (branch=%r)" % target
    runner = run_fn or _default_run
    main_root = main_worktree(root, run_fn=runner)
    existing = worktree_for_branch(main_root, target, run_fn=runner)
    if existing is not None:
        return existing, ""

    wt_path = _worktree_dir(main_root, target)
    has_local = runner(["git", "show-ref", "--verify", "--quiet", "refs/heads/" + target], main_root)[0] == 0
    if has_local:
        rc, _, err = runner(["git", "worktree", "add", str(wt_path), target], main_root)
    else:
        has_remote = runner(["git", "show-ref", "--verify", "--quiet", "refs/remotes/origin/" + target], main_root)[0] == 0
        if not has_remote and not start:
            return None, "branch %r not found locally or on origin" % target
        base = "origin/" + target if has_remote else start
        track = [] if has_remote else ["--no-track"]      # a new branch must never push to main
        rc, _, err = runner(["git", "worktree", "add"] + track + ["-b", target, str(wt_path), base], main_root)
    if rc != 0:
        msg = (err or "").strip().splitlines()
        return None, msg[0][:160] if msg else ("git worktree add failed (rc %d)" % rc)

    created = worktree_for_branch(main_root, target, run_fn=runner) or wt_path.resolve()
    return created, ""
