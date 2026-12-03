"""Test the current three-AI fallback policy with inert provider callbacks."""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI fallback: honor limits, task leases and exact conversations"

sys.path.insert(0, str(F.CODE / "tools"))


def run(t):
    from handoff_lease import Task, stamp
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.reset_time import ResetClock
    from limitwatch.sources import LimitHit
    from limitwatch.watcher import Watcher
    from unittest.mock import patch

    now = dt.datetime(2026, 12, 3, 3, tzinfo=dt.timezone.utc)
    config = F.CODE / "config"
    cfg = json.loads((config / "ai_watch.json").read_text(encoding="utf-8"))
    for spec in cfg["providers"].values():
        if isinstance(spec, dict):
            spec["sources"] = []
    registry = AgentRegistry.load(config / "ai_agents.json")
    tiers = json.loads((config / "ai_model_tiers.json").read_text(encoding="utf-8"))
    t.ok(registry.fallback_candidates() == ["claude", "codex", "gemini"],
         "the current board policy has three AIs", repr(registry.fallback_candidates()))
    for aid in ("codex", "gemini"):
        t.ok(registry.get(aid)["models"]["work"] == tiers[aid]["tiers"]["hard"]["model"],
             f"{aid} uses the configured hard-work model", repr(registry.get(aid)["models"]))

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        task_name = "demo"
        task_path = root / "handoff" / "tasks" / f"{task_name}.md"
        task_path.parent.mkdir(parents=True)

        def reset_task(owner, lease):
            task_path.write_text(
                f"# Demo\nOwner: {owner}:original\nConversation: {owner} old-id\n"
                f"Lease-until: {stamp(lease)}\nBranch: task/demo\nStatus: doing\n"
                "\n## Doing now\nContinue the demo.\n",
                encoding="utf-8",
            )
            return Task(task_name, task_path.read_text(encoding="utf-8"))

        def route(owner, limited, expected, lease=None):
            state = {"limited": dict.fromkeys(limited, stamp(now + dt.timedelta(hours=2)))}
            pinger = AgentPinger(registry, ResetClock(cfg), root, state, now=lambda: now)
            launches, claims = [], []
            dispatcher = LeaseDispatcher(
                registry, pinger, root, state,
                git_fn=lambda *args: (claims.append(args) or (0, "", "")),
                reserve_conversation_fn=lambda aid, task: f"{aid} reserved-id",
                launch_reserved_fn=lambda aid, task, cid, prompt, cwd, kind:
                    launches.append((aid, task, cid, cwd, kind)),
                status_probe_fn=lambda *args: "idle",
                branch_verified_fn=lambda *args: True,
            )
            task = reset_task(owner, lease or now - dt.timedelta(seconds=1))
            dispatched = dispatcher._try_reassign(task_path, task, owner, now)
            wanted = [(expected, task_name, f"{expected} reserved-id", str(root), "reassign")] if expected else []
            t.ok(launches == wanted and dispatched == bool(expected) and bool(claims) == bool(expected),
                 f"{owner} with limits {limited} routes to {expected or 'wait'}",
                 repr((launches, claims)))
            t.ok(all(aid in state["limited"] for aid in limited), "fallback retains provider reset times", repr(state))

        route("claude", ["claude"], "codex")
        route("claude", ["claude", "codex"], "gemini")
        route("codex", ["claude", "codex"], "gemini")
        route("claude", ["claude", "codex", "gemini"], None)
        route("codex", ["claude", "codex"], None, lease=now + dt.timedelta(minutes=20))

        out = root / "out"
        out.mkdir()
        w = Watcher(cfg, out, root, now=lambda: now, agents_cfg=registry.cfg)
        reset = now + dt.timedelta(hours=2)
        w.state["limited"]["codex"] = reset.isoformat()
        hit = LimitHit(provider="codex", source="fake", session="old-id", cwd=str(root),
                       text="usage limit", written_at=now, size_after=0)
        with patch.object(w.clock, "parse", return_value=now - dt.timedelta(minutes=1)):
            w.on_hit(hit, now)
        t.ok(w.state["limited"]["codex"] == reset.isoformat() and not w.state["jobs"],
             "old limit event preserves the current deadline and does not enqueue a resume", repr(w.state))
        source = root / "recorded-limit.jsonl"
        source.write_bytes(b"limit")
        from limitwatch.brief import capture_source_guard
        job = {"status": "pending", "kind": "resume", "provider": "codex",
               "task_file": str(task_path), "due": now.isoformat(), "id": "deferred",
               "guard": capture_source_guard(str(source), 5)}
        w.state["jobs"] = [job]
        w._fire_due(now)
        expected_due = reset + dt.timedelta(seconds=cfg["resume_delay_seconds"])
        t.ok(job["status"] == "pending" and job["due"] == expected_due.isoformat(),
             "queued resume moves to a later confirmed reset", repr(job))
        with patch.object(w.pinger, "_run", return_value=(0, "ok")):
            w.pinger.ping("codex", now)
        t.ok(not w.pinger.is_available("codex", now) and w.pinger.is_available("codex", reset),
             "cheap ping success does not clear a live work-model limit", repr(w.state["limited"]))

        reset_task("codex", now - dt.timedelta(seconds=1))
        weekly = LimitHit(provider="codex", source=str(source), session="old-id", cwd=str(root),
                          text="usage limit", written_at=now, size_after=5)
        w.state["jobs"] = []
        with patch.object(w.clock, "parse", return_value=reset), \
             patch.object(w.matcher, "is_long", return_value=True), \
             patch("limitwatch.brief.session_task", return_value=(str(root), str(task_path))):
            w.on_hit(weekly, now)
        queued = w.state["jobs"]
        t.ok(len(queued) == 1 and queued[0].get("handoff_key")
             and queued[0]["session"] == "old-id" and queued[0]["due"] == expected_due.isoformat(),
             "long limit can resume the original conversation after reset if no handoff happened", repr(queued))
        if queued and queued[0].get("handoff_key"):
            item = w.state["pending_handoffs"][queued[0]["handoff_key"]]
            item["dispatcher_state"]["reassigned"] = {"demo": {"current_agent": "gemini"}}
            w._fire_due(expected_due)
            t.ok(queued[0]["status"] == "skipped",
                 "a handoff supersedes the original queued resume", repr(queued[0]))
