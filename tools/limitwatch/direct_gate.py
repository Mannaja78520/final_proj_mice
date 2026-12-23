"""One gate for a worker started by hand through codex_dispatch.py / gemini_dispatch.py (user 2026-12-23).

AI Watch checks pause, lease and tier before it starts a worker. A direct start used to check
only the provider switch, so two workers could edit one worktree. `enter` applies the same
rules: it finds the task of the worktree's branch, refuses when the task is paused or held,
and takes the lease for the new worker. A start by AI Watch already holds the lease and says
so in PASS_ENV. A read-only question (--read-only) needs no lease.
"""
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

import handoff_lease as L

from . import owner_proof
from .agents import AgentRegistry
from .worktrees import is_protected_branch, main_worktree

PASS_ENV = "MICE_DISPATCH_TASK"
TIERS = ("simple", "normal", "hard", "architect")


def pass_for(task, agent):
    return "%s:%s" % (task, agent)


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout.strip() if p.returncode == 0 else ""


def task_of(cwd):
    """(worktree root, task) for the unfinished task that owns the checked-out branch, or (None, None)."""
    if not Path(cwd).is_dir():
        return None, None
    root, branch = _git(cwd, "rev-parse", "--show-toplevel"), _git(cwd, "branch", "--show-current")
    if not root or not branch or is_protected_branch(branch):
        return None, None
    found = []
    for path in sorted((Path(root) / "handoff" / "tasks").glob("*.md")):
        if path.stem == "TEMPLATE":
            continue
        task = L.Task(path.stem, path.read_text(encoding="utf-8", errors="replace"))
        if (task.branch or "").strip() == branch and task.status != "done":
            found.append(task)
    if not found:
        return None, None
    # Two open task files on one branch: the held one decides, so a lease is never overlooked.
    now = dt.datetime.now().astimezone()
    return Path(root), sorted(found, key=lambda t: (not t.live(now), not t.owner))[0]


def refusal(task, agent, tier, now, registry, running=False):
    """Why this start must not happen, or an empty string. Pure, so QC tests every case."""
    if task.f.get("Queue", "").strip().lower() == "paused":
        return "the user paused this task"
    if task.status == "blocked" or task.f.get("Waiting-for", "").strip():
        return "the task waits for: %s" % (task.f.get("Waiting-for", "").strip() or "see Blocked")
    if task.owner and task.live(now):
        if registry.resolve(task.owner) != agent:
            return "%s holds the lease until %s" % (task.owner, task.f.get("Lease-until", ""))
        if running:
            return "a %s worker already runs on it" % agent
    elif running:
        return "%s still runs although its lease ended" % (task.owner or "a worker")
    need = task.f.get("Tier", "").strip().lower()
    if need not in TIERS and tier not in TIERS:
        return "the task has no Tier: assess it, or pass --tier"
    if need in TIERS and tier in TIERS and TIERS.index(tier) < TIERS.index(need):
        return "the task needs tier %s, not %s" % (need, tier)
    return ""


def _claim(root, task, agent):
    p = subprocess.run([sys.executable, str(root / "tools" / "handoff.py"), "claim", task.name, "--agent", agent,
                        "--conversation", "direct-%s" % dt.datetime.now().strftime("%Y%m%d%H%M"), "--push"],
                       cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.returncode, (p.stdout + p.stderr).strip()


def enter(repo, cwd, agent, tier=None, read_only=False, claim=_claim):
    """Return the tier to use, or stop the program with a plain reason. Takes the lease when the task is free."""
    granted = os.environ.pop(PASS_ENV, "")           # never handed on to the worker's own children
    if read_only:
        return tier
    root, task = task_of(cwd)
    if not task or granted == pass_for(task.name, agent):
        return tier
    main = main_worktree(root)
    registry = AgentRegistry.load(Path(repo) / "config" / "ai_agents.json")
    now = dt.datetime.now().astimezone()
    why = refusal(task, agent, tier, now, registry, owner_proof.running(main, task.name))
    if why:
        raise SystemExit("not started: %s - %s" % (task.name, why))
    rc, out = claim(root, task, agent)
    if rc:
        raise SystemExit("not started: %s - %s" % (task.name, out[-300:]))
    held = L.Task(task.name, (root / "handoff" / "tasks" / (task.name + ".md")).read_text(encoding="utf-8"))
    # The claim ran below the caller's own AI. The holder is this worker, not the caller.
    owner_proof.clear(main, task.name)
    owner_proof.save(main, task.name, held.owner, held.f.get("Lease-until", ""), [owner_proof.me()])
    return tier or task.f.get("Tier", "").strip().lower() or None
