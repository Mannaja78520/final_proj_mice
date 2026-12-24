"""handoff.py split_cmd and limitwatch.planner branch from the parent task branch, not stale main.

Incident 2026-12-13: sub-task branches got stuck because planner branched from
origin/main when the parent task file only existed on the parent task branch.
Uses a temporary git repo with a bare origin and a fake planner; no AI is called.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "handoff split_cmd branches each part from the parent task branch with the parent task file"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))

NO_WIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True,
                       creationflags=NO_WIN)
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout.strip()


def _init_repo(tmp_path):
    bare = tmp_path / "origin.git"
    repo = tmp_path / "repo"
    _git(tmp_path, "init", "--bare", "-b", "main", str(bare))
    _git(tmp_path, "clone", "-q", str(bare), str(repo))
    _git(repo, "config", "user.name", "QC Test")
    _git(repo, "config", "user.email", "qc@example.invalid")

    cfg_dir = repo / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "tiers": ["simple", "normal", "hard"],
        "tier_prefer": {"hard": ["claude"], "normal": ["claude"], "simple": ["claude"]},
        "prompts": {"split": "Split {task_file} into at most {max_parts} parts."},
        "split": {"max_parts": 8, "timeout_seconds": 60},
        "agents": {
            "claude": {
                "id": "claude",
                "plan": {"argv": ["echo", "{prompt}"]},
                "models": {"hard": "opus", "normal": "sonnet", "simple": "haiku"},
            }
        },
    }
    (cfg_dir / "ai_agents.json").write_text(json.dumps(cfg), encoding="utf-8")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "init main")
    _git(repo, "push", "-q", "-u", "origin", "main")
    return bare, repo


def run(t):
    import handoff
    import handoff_fields as HF

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        _, repo = _init_repo(tmp_path)

        parent = "big-task"
        parent_branch = "claude/" + parent
        parent_wt = repo / ".staging" / parent
        _git(repo, "branch", "--no-track", parent_branch, "origin/main")
        _git(repo, "worktree", "add", "-q", str(parent_wt), parent_branch)

        parent_task = parent_wt / "handoff" / "tasks" / f"{parent}.md"
        parent_task.parent.mkdir(parents=True, exist_ok=True)
        parent_task.write_text(
            f"# {parent}\n\n"
            "Owner: claude\n"
            "Conversation: conv-1\n"
            "Lease-until: 2099-01-01 00:00 +0000\n"
            "Status: doing\n"
            "Queue: auto\n"
            "Updated: 2026-12-14 00:00 +0000\n"
            f"Branch: {parent_branch}\n"
            "Last commit: -\n\n"
            "## Goal\nSplit a three-part task.\n",
            encoding="utf-8",
        )
        _git(parent_wt, "add", str(parent_task))
        _git(parent_wt, "commit", "-qm", "add parent task")
        _git(parent_wt, "push", "-q", "-u", "origin", parent_branch)
        parent_sha = _git(repo, "rev-parse", "origin/" + parent_branch)

        plan_json = json.dumps([
            {"slug": "parse", "goal": "parse input", "done": "parser unit test passes",
             "tier": "simple", "files": ["a.py"]},
            {"slug": "wire", "goal": "wire handler", "done": "api test passes",
             "tier": "normal", "files": ["b.py"], "after": ["parse"]},
            {"slug": "ui", "goal": "render view", "done": "ui check passes",
             "tier": "simple", "files": ["c.js"], "after": ["wire"]},
        ])
        asked = []

        def fake_run(argv, cwd):
            asked.append((argv, cwd))
            return 0, plan_json

        old_root, old_tasks, old_watcher = handoff.ROOT, handoff.TASKS, handoff._ensure_watcher
        try:
            handoff.ROOT = parent_wt
            handoff.TASKS = parent_wt / "handoff" / "tasks"
            handoff._ensure_watcher = lambda _root: False

            handoff.split_cmd([parent, "--dry-run"], run_fn=fake_run)
            t.ok(not _git(repo, "branch", "--list", f"claude/{parent}-parse"),
                 "dry-run does not create part branches", "")

            handoff.split_cmd([parent], run_fn=fake_run)

            # the parent written in the main folder says Branch: main, where no AI may work (2026-12-24)
            handoff.ROOT, handoff.TASKS = repo, repo / "handoff" / "tasks"
            handoff.TASKS.mkdir(parents=True, exist_ok=True)
            body = parent_task.read_text(encoding="utf-8")
            body = body.replace("Branch: " + parent_branch, "Branch: main").replace("Owner: claude\n", "Owner: \n")
            on_main = handoff.TASKS / "main-task.md"
            on_main.write_text(body.replace("Last commit: -", "Last commit: aaaa1111"), encoding="utf-8")
            try:
                handoff.split_cmd(["main-task"], run_fn=fake_run)
                refused = ""
            except SystemExit as exc:
                refused = str(exc)
            t.eq(len(asked), 2, "a refused split asks no AI for a plan")
            t.ok("work has started" in refused and not _git(repo, "branch", "--list", "claude/main-task-*"),
                 "a refused split makes no part", refused)
            on_main.write_text(body, encoding="utf-8")
            handoff.split_cmd(["main-task"], run_fn=fake_run)
            t.ok("Branch: claude/main-task\n" in on_main.read_text(encoding="utf-8"),
                 "a split parent from the main folder gets a branch of its own", "")
            t.ok("Updated: 2026-12-14 00:00" not in on_main.read_text(encoding="utf-8"),
                 "the split parent is newer than its copy on origin/main", "")
            asked[2:] = []
        finally:
            handoff.ROOT = old_root
            handoff.TASKS = old_tasks
            handoff._ensure_watcher = old_watcher

        t.ok(len(asked) == 2, "fake planner was called for dry-run and real split", str(len(asked)))

        _git(repo, "fetch", "-q", "origin")
        main_has_parent = subprocess.run(
            ["git", "cat-file", "-e", f"origin/main:handoff/tasks/{parent}.md"],
            cwd=str(repo), capture_output=True, creationflags=NO_WIN,
        ).returncode == 0
        t.ok(not main_has_parent, "origin/main does not have the parent task file", "")

        expected_after = {"parse": None, "wire": "big-task-parse", "ui": "big-task-wire"}
        for slug, dep in expected_after.items():
            name = f"{parent}-{slug}"
            remote_branch = f"origin/claude/{name}"
            mb = _git(repo, "merge-base", "origin/" + parent_branch, remote_branch)
            t.eq(mb, _git(repo, "rev-parse", "origin/main"), f"{name} branches from fetched origin/main without parent changes")

            has_parent = subprocess.run(
                ["git", "cat-file", "-e", f"{remote_branch}:handoff/tasks/{parent}.md"],
                cwd=str(repo), capture_output=True, creationflags=NO_WIN,
            ).returncode == 0
            t.ok(not has_parent, f"{name} branch does not leak parent task changes", remote_branch)

            body = _git(repo, "show", f"{remote_branch}:handoff/tasks/{name}.md")
            probs = HF.problems(body)
            t.ok(not probs and f"Part of `{parent}`" in body and "Queue: auto" in body,
                 f"{name} task file is valid, queued, and references parent", repr(probs))
            if dep:
                t.ok(f"After: {dep}" in body, f"{name} waits for {dep}", body[:200])

        updated_parent = parent_task.read_text(encoding="utf-8")
        t.ok("Queue: auto" in updated_parent and "After: big-task-parse, big-task-wire, big-task-ui" in updated_parent,
             "parent remains queued for integration after every child merges", updated_parent[:400])
