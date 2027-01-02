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

        # Parent folder above the repo (workspace root containing the checkout)
        parent = Path(tmp) / "MICE"
        main_repo = parent / "mice_system"
        main_repo.mkdir(parents=True)
        def pgit(where, *a):
            return subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                  capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        pgit(main_repo, "init", "-q", "-b", "main")
        pgit(main_repo, "commit", "-qm", "base", "--allow-empty")
        pgit(main_repo, "update-ref", "refs/remotes/origin/main", "HEAD")

        # Friend repo inside parent folder with unpushed commits must stay ignored
        friend = parent / "Face_Regonize"
        friend.mkdir()
        pgit(friend, "init", "-q", "-b", "main")
        pgit(friend, "commit", "-qm", "base", "--allow-empty")
        pgit(friend, "checkout", "-qb", "friend-feat")
        pgit(friend, "commit", "-qm", "friend work", "--allow-empty")
        t.eq(G.check(parent, {}), "", "main on origin and friend repo are left alone")

        # Unpushed commit in main checkout is caught from parent cwd, once per head
        pgit(main_repo, "checkout", "-qb", "parent-task")
        pgit(main_repo, "commit", "-qm", "parent work", "--allow-empty")
        t.eq(G.check(parent, {"stop_hook_active": True}), "", "parent cwd respects stop_hook_active")
        t.contains(G.check(parent, {}), "only on this PC", "parent cwd catches unpushed commit in main checkout")
        t.eq(G.check(parent, {}), "", "parent cwd asks once per head")

        # Put main checkout back on main, test .staging worktrees via transcript_path
        pgit(main_repo, "checkout", "-q", "main")
        wt_old = main_repo / ".staging" / "wt-old"
        wt_used = main_repo / ".staging" / "wt-used"
        wt_other = main_repo / ".staging" / "wt-other"
        for wt, br in ((wt_old, "old-br"), (wt_used, "used-br"), (wt_other, "other-br")):
            wt.parent.mkdir(parents=True, exist_ok=True)
            pgit(main_repo, "worktree", "add", "-q", "-b", br, str(wt), "main")
            pgit(wt, "commit", "-qm", br + " work", "--allow-empty")
        log = Path(tmp) / "transcript.jsonl"
        rows = [
            {"type": "user", "message": {"content": "old turn"}},
            {"type": "assistant", "message": {"content": r"edited mice_system\.staging\wt-old\a.py"}},
            {"type": "user", "message": {"content": "new turn"}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "assistant", "message": {"content": r"edited mice_system\.staging\wt-used\b.py"}},
        ]
        log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        got = G.check(parent, {"transcript_path": str(log)})
        t.contains(got, "used-br", "parent cwd catches .staging worktree used this turn")
        t.ok("wt-old" not in got and "old-br" not in got, "earlier turn worktree is ignored", got)
        t.ok("wt-other" not in got and "other-br" not in got, "unused worktree is ignored", got)
        t.eq(G.check(parent, {"transcript_path": str(log)}), "", "parent cwd asks once per worktree head")

        # JSON leaves these line breaks as they are inside a text: the row must still be read as one row
        for mark in ("\u2028", "\u2029", "\x85"):
            rows[2] = {"type": "user", "message": {"content": "new%sturn" % mark}}
            log.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
            text = G._turn_text(str(log))
            t.ok("wt-used" in text and "wt-old" not in text, "a %r inside the newest message does not hide that message" % mark, text)
    settings = json.loads((F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    t.ok("end_guard.py" in json.dumps(settings.get("hooks", {}).get("Stop", [])), "the repo settings run the guard at Stop")
