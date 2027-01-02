"""One gate for a worker started by hand through codex_dispatch.py / gemini_dispatch.py (user 2026-12-23).

AI Watch checks pause, lease and tier before it starts a worker. A direct start used to check
only the provider switch, so two workers could edit one worktree. `enter` applies the same
rules: it finds the task of the worktree's branch, refuses when the task is paused or held,
and takes the lease for the new worker. A start by AI Watch already holds the lease and says
so in PASS_ENV. A read-only question (--read-only) needs no lease.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import handoff_lease as L
import plan_gate

from . import owner_proof
from .agents import AgentRegistry
from .worktrees import dispatch_lock, is_protected_branch, main_worktree

PASS_ENV = "MICE_DISPATCH_TASK"
TIERS = ("simple", "normal", "hard", "architect")
LOCK_WAIT = 120                 # seconds; AI Watch holds the same lock while it starts workers
BUSY_CODE = 75                  # EX_TEMPFAIL: heavy slot taken, retry without counting a failure
BUSY_MSG = "not started: another heavy Codex job is running; start this one after it ends"


def pass_for(task, agent):
    return "%s:%s" % (task, agent)


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout.strip() if p.returncode == 0 else ""


def one_at_a_time(agent, tier):
    """Heavy Codex jobs run one after another: two together empty the 5-hour quota too fast."""
    return agent == "codex" and tier in ("hard", "architect")


def heavy_busy(agent, tier, lock_dir=None):
    """True when a heavy Codex job already holds the per-PC slot lock."""
    if not one_at_a_time(agent, tier):
        return False
    with dispatch_lock(lock_dir or Path.home() / ".codex" / "mice_heavy") as free:
        return not free


def tasks_of(cwd):
    """(worktree root, [unfinished tasks on the checked-out branch]); a held task comes first."""
    if not Path(cwd).is_dir():
        return None, []
    root, branch = _git(cwd, "rev-parse", "--show-toplevel"), _git(cwd, "branch", "--show-current")
    if not root or not branch or is_protected_branch(branch):
        return None, []
    found = []
    for path in sorted((Path(root) / "handoff" / "tasks").glob("*.md")):
        if path.stem == "TEMPLATE":
            continue
        task = L.Task(path.stem, path.read_text(encoding="utf-8", errors="replace"))
        if (task.branch or "").strip() == branch and task.status != "done":
            found.append(task)
    # Two open task files on one branch: the held one decides, so a lease is never overlooked.
    now = dt.datetime.now().astimezone()
    return Path(root), sorted(found, key=lambda t: (not t.live(now), not t.owner))


def model_tier(repo, agent, model):
    """The strongest tier the config gives this model, or "" for a model the config does not know."""
    try:
        cfg = json.loads((Path(repo) / "config" / "ai_model_tiers.json").read_text(encoding="utf-8"))
        tiers = cfg[agent]["tiers"]
    except (OSError, ValueError, KeyError):
        return ""
    return next((t for t in reversed(TIERS) if model in (tiers.get(t, {}).get("model"), tiers.get(t, {}).get("alt_model"))), "")


def refusal(task, agent, tier, now, registry, running=False, stopped=False, model_is=""):
    """Why this start must not happen, or an empty string. Pure, so QC tests every case.

    `running`: a recorded worker is alive. `stopped`: every process behind the lease is proven gone.
    `model_is`: the tier of a model named by hand.
    """
    if task.f.get("Queue", "").strip().lower() == "paused":
        return "the user paused this task"
    if task.status == "blocked" or task.f.get("Waiting-for", "").strip():
        return "the task waits for: %s" % (task.f.get("Waiting-for", "").strip() or "see Blocked")
    if task.owner and task.live(now):
        if registry.resolve(task.owner) != agent:
            return "%s holds the lease until %s" % (task.owner, task.f.get("Lease-until", ""))
        if running:
            return "a %s worker already runs on it" % agent
        if not stopped:
            return "%s holds the lease until %s and nothing proves that its worker ended" % (
                task.owner, task.f.get("Lease-until", ""))
    elif running:
        return "%s still runs although its lease ended" % (task.owner or "a worker")
    missing = plan_gate.gap(task.text)
    if missing:
        return "the task has %s: %s" % (missing, plan_gate.HOW)
    need = task.f.get("Tier", "").strip().lower()
    if need not in TIERS and tier not in TIERS:
        return "the task has no Tier: assess it, or pass --tier"
    if need in TIERS and tier in TIERS and TIERS.index(tier) < TIERS.index(need):
        return "the task needs tier %s, not %s" % (need, tier)
    if need in TIERS and model_is and TIERS.index(model_is) < TIERS.index(need):
        return "the task needs tier %s, and that model is only for tier %s" % (need, model_is)
    return ""


def _claim(root, task, agent):
    p = subprocess.run([sys.executable, str(root / "tools" / "handoff.py"), "claim", task.name, "--agent", agent,
                        "--conversation", "direct-%s" % dt.datetime.now().strftime("%Y%m%d%H%M"), "--push"],
                       cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.returncode, (p.stdout + p.stderr).strip()


def enter(repo, cwd, agent, tier=None, read_only=False, model=None, claim=_claim):
    """Return the tier to use, or stop the program with a plain reason. Takes the lease when the task is free."""
    granted = os.environ.pop(PASS_ENV, "")           # never handed on to the worker's own children
    if read_only:
        return tier
    root, tasks = tasks_of(cwd)
    if not tasks or granted in [pass_for(t.name, agent) for t in tasks]:
        return tier
    main, give_up = main_worktree(root), time.monotonic() + LOCK_WAIT
    while True:                      # check, claim and record are one step for every starter on this PC
        with dispatch_lock(main / "_out" / "ai_watch") as mine:
            if mine:
                return _take(repo, main, cwd, agent, tier, model, claim)
        if time.monotonic() > give_up:
            raise SystemExit("not started: another start is still in progress, try again")
        time.sleep(1)


def _take(repo, main, cwd, agent, tier, model, claim):
    root, tasks = tasks_of(cwd)      # read again: another start may have taken it while this one waited
    if not tasks:
        raise SystemExit("not started: the task was finished in the meantime")
    task = tasks[0]
    registry = AgentRegistry.load(Path(repo) / "config" / "ai_agents.json")
    why = refusal(task, agent, tier, dt.datetime.now().astimezone(), registry, owner_proof.running(main, task.name),
                  owner_proof.stopped(main, task.name, task.owner, task.f.get("Lease-until", ""))[0],
                  model_tier(repo, agent, model) if model else "")
    if why:
        raise SystemExit("not started: %s - %s" % (task.name, why))
    now = dt.datetime.now().astimezone()
    for other in tasks[1:]:          # one worktree, one worker, whichever task file it holds
        if owner_proof.running(main, other.name) or (other.live(now) and registry.resolve(other.owner) != agent):
            raise SystemExit("not started: %s on the same branch is held by %s" % (other.name, other.owner or "a worker"))
    # A stopped owner such as "codex:ai-watch" keeps its full name, or its live lease refuses the bare one.
    rc, out = claim(root, task, task.owner if task.live(now) else agent)
    if rc:
        raise SystemExit("not started: %s - %s" % (task.name, out[-300:]))
    held = L.Task(task.name, (root / "handoff" / "tasks" / (task.name + ".md")).read_text(encoding="utf-8"))
    # The claim ran below the caller's own AI. The holder is this worker, not the caller.
    owner_proof.clear(main, task.name)
    owner_proof.save(main, task.name, held.owner, held.f.get("Lease-until", ""), [owner_proof.me()])
    return tier or task.f.get("Tier", "").strip().lower() or None
