"""A session may not end quietly with commits only on this PC, and a stalled task says so (user 2026-12-11).

2026-12-11: the board showed seven branches whose commits existed only on the PC."""
import importlib.util
import json
import os
import subprocess
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "unpushed commits hold the end of a turn once; idle renewals are counted"


def load(name):
    spec = importlib.util.spec_from_file_location(name + "_under_test", str(F.CODE / "tools" / (name + ".py")))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(t):
    G, L = load("end_guard"), load("handoff_lease")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "r"
        repo.mkdir()
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))   # noqa: E731
        git("init", "-q", "-b", "main")
        git("commit", "-qm", "base", "--allow-empty")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        t.eq(G.check(repo, {}), "", "main is left alone")
        git("checkout", "-qb", "task")
        t.eq(G.check(repo, {}), "", "a branch with nothing of its own may end")
        git("commit", "-qm", "work", "--allow-empty")
        t.eq(G.check(repo, {"stop_hook_active": True}), "", "never held in a loop")
        t.contains(G.check(repo, {}), "only on this PC", "a local-only commit holds the turn")
        t.eq(G.check(repo, {}), "", "asked once per head")
        git("commit", "-qm", "more", "--allow-empty")
        t.contains(G.check(repo, {}), "2 commit(s)", "a new commit asks again")
        git("commit", "-qm", "again", "--allow-empty")
        os.environ["MICE_ADVISOR"] = "1"
        try:
            t.eq(G.check(repo, {}), "", "a read-only advisor cannot push: its answer is not replaced by this question")
        finally:
            del os.environ["MICE_ADVISOR"]
        t.contains(G.check(repo, {}), "only on this PC", "and the real session is still asked")
        t.eq(load("ai_advisor").child_env({"A": "1"}), {"A": "1", "MICE_ADVISOR": "1"}, "the advisor marks its child process")
        state = Path(tmp) / "stall" / "task"
        t.eq([L.idle_renews(state, h) for h in ("a", "a", "a", "b")], [0, 1, 2, 0], "two renewals with no commit count as 2, a commit resets")
    settings = json.loads((F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    t.ok("end_guard.py" in json.dumps(settings.get("hooks", {}).get("Stop", [])), "the repo settings run the guard at Stop")
