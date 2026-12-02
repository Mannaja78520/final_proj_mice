"""What a handed-off worker must finish: the repo, its task files, and when it is done.

The handoff contract is the repo's own (HANDOFF.md + one file per task in
handoff/tasks/), so this only has to name WHICH task files. Order of guesses:
task files the stopped session mentioned, then files owned by that AI and
touched recently, then any task file touched recently.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import time

TASK_REF = re.compile(r"handoff[/\\]+tasks[/\\]+([\w.\-]+\.md)")
DONE = re.compile(r"(?im)^(?:Status|State):\s*done\b")
TAIL = 400_000  # bytes of a transcript read for task names / last words


def repo_of(cwd, fallback):
    if cwd and os.path.isdir(cwd):
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return os.path.normpath(r.stdout.strip())
    return str(fallback)


def _tail(path):
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - TAIL))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def last_words(source):
    """The stopped AI's last real sentence, so the next one knows the context."""
    for line in reversed(_tail(source).splitlines()):
        if '"assistant"' not in line or "<synthetic>" in line:
            continue
        try:
            msg = json.loads(line).get("message") or {}
        except ValueError:
            continue
        for c in reversed(msg.get("content") or []):
            if isinstance(c, dict) and c.get("type") == "text" and c.get("text", "").strip():
                return " ".join(c["text"].split())[:600]
    return "(not found)"


def find_tasks(repo, task_glob, source, provider, scope_hours):
    files = sorted(glob.glob(os.path.join(repo, task_glob)))
    by_name = {os.path.basename(f): f for f in files}
    named = [by_name[n] for n in dict.fromkeys(TASK_REF.findall(_tail(source))) if n in by_name]
    if named:
        return named
    recent = [f for f in files if time.time() - os.path.getmtime(f) < scope_hours * 3600]
    owned = [f for f in recent if re.search(r"(?im)^Owner:.*%s" % re.escape(provider), _read(f))]
    return owned or recent


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def open_tasks(tasks):
    return [t for t in tasks if os.path.isfile(t) and not DONE.search(_read(t))]


def snapshot(repo, tasks):
    """Changes when the worker did anything: task files or the repo's HEAD."""
    h = hashlib.sha1()
    for t in tasks:
        h.update(_read(t).encode("utf-8", "replace"))
    for args in (["rev-parse", "HEAD"], ["status", "--porcelain"]):  # Codex cannot commit
        r = subprocess.run(["git", "-C", repo] + args, capture_output=True, text=True)
        h.update(r.stdout.encode())
    return h.hexdigest()


def session_task(repo, session, provider, source=""):
    """Find exactly one matching task in its checked-out branch, or fail closed.

    A desktop session may have started above the repository; do not substitute
    recently modified tasks when its transcript or worktree is ambiguous.
    """
    if not session or not provider:
        return None
    from handoff_lease import Task, vendor
    target_vendor = vendor(provider)
    try:
        proc = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"],
                              capture_output=True, text=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    roots = [line[9:] for line in proc.stdout.splitlines() if line.startswith("worktree ")]
    named = set(TASK_REF.findall(_tail(source))) if source else set()
    matches = []
    for root in roots:
        tasks = os.path.join(root, "handoff", "tasks")
        if not os.path.isdir(tasks):
            continue
        candidates = (os.path.join(tasks, name) for name in named) if named else glob.iglob(os.path.join(tasks, "*.md"))
        for path in candidates:
            contents = _read(path)
            if session not in contents:
                continue
            task = Task(os.path.basename(path)[:-3], contents)
            words = task.f.get("Conversation", "").split()
            if not (task.status == "doing" and task.owner and vendor(task.owner) == target_vendor and session in words):
                continue
            try:
                branch = subprocess.run(["git", "-C", root, "branch", "--show-current"],
                                        capture_output=True, text=True, timeout=5, check=True).stdout.strip()
            except (OSError, subprocess.SubprocessError):
                continue
            if task.branch == branch:
                matches.append((os.path.normpath(root), os.path.normpath(path)))
    return matches[0] if len(matches) == 1 else None


def resumable_cli_source(provider, path):
    """Fail closed until provider session activity can be verified reliably.

    A command-line process scan cannot identify every running Desktop or
    freshly started session. Tests can inject a verifier; production waits.
    """
    return False


def remote_head_matches(root, branch):
    """A resume must not run on stale or dirty work; failure means wait."""
    if not branch or branch.startswith("-"):
        return False
    try:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        def git(*args):
            return subprocess.run(["git", "-C", root, *args], capture_output=True,
                                  text=True, timeout=15, check=True, env=env).stdout.strip()
        if git("branch", "--show-current") != branch or git("status", "--porcelain", "--untracked-files=normal"):
            return False
        head = git("rev-parse", "HEAD")
        remote = git("ls-remote", "--exit-code", "origin", "refs/heads/" + branch)
        return remote.split()[0] == head
    except (OSError, subprocess.SubprocessError, IndexError):
        return False


def capture_source_guard(path, expected_size):
    """Capture the exact end of a transcript, or fail closed on any race."""
    if not isinstance(expected_size, int) or expected_size < 0:
        return None
    try:
        before = os.stat(path)
        if before.st_size != expected_size or not os.path.isfile(path):
            return None
        with open(path, "rb") as f:
            f.seek(max(0, expected_size - 65536))
            digest = hashlib.sha256(f.read()).hexdigest()
        after = os.stat(path)
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            return None
        return {"path": path, "size": expected_size, "mtime_ns": after.st_mtime_ns, "tail_sha256": digest}
    except (OSError, TypeError, ValueError):
        return None


def source_unchanged(guard):
    """A missing, changed, or unverified transcript cannot prove inactivity."""
    if not isinstance(guard, dict) or not guard.get("tail_sha256") or not isinstance(guard.get("mtime_ns"), int):
        return False
    current = capture_source_guard(guard.get("path", ""), guard.get("size"))
    return bool(current and current["mtime_ns"] == guard["mtime_ns"]
                and current["tail_sha256"] == guard["tail_sha256"])
