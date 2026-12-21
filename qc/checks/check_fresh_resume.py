"""Fresh-resume check: after reset, launch fresh lean sessions, never --resume/--continue/-r.

User 2026-12-02: after a usage-limit reset, every unfinished/lost task gets a
fresh lean session (board line + task file + tools/ai_brief.txt) via
codex_dispatch.py, gemini_dispatch.py, or claude -p --model <cheap_model>.
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Fresh-resume: lean sessions on reset, no --resume/--continue/-r, skips done/live"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))

BKK = dt.timezone(dt.timedelta(hours=7))


class FakeProc:
    def __init__(self, rc=0, out="", err=""):
        self.returncode = rc
        self._out = out
        self._err = err

    def communicate(self, timeout=None):
        return self._out, self._err

    def kill(self):
        pass


class FakeClock:
    def __init__(self, start):
        self.t = start

    def __call__(self):
        return self.t


def _task_text(owner="", conv="", lease="", status="doing", updated="2026-12-02 10:00 +0700",
               branch="claude/demo", last_commit="aaaa1111"):
    return (
        "# demo - test task\n\n"
        f"Owner: {owner}\n"
        f"Conversation: {conv}\n"
        f"Lease-until: {lease}\n"
        f"Status: {status}\n"
        f"Updated: {updated}\n"
        f"Branch: {branch}\n"
        f"Last commit: {last_commit}\n\n"
        "## Next\n"
        "1. finish feature\n"
    )


def _make_git(origin_shas):
    def git(*args):
        if args[:2] == ("merge-base", "--is-ancestor"):
            return (0, "", "") if args[2] in origin_shas else (1, "", "")
        return (0, "", "")
    return git


def run(t):
    from limitwatch.agents import AgentRegistry
    from limitwatch.reset_time import ResetClock
    from limitwatch.pinger import AgentPinger
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.quota import AgentQuota, QuotaBucket

    cfg = F.agents_any_work()
    t.ok(cfg.get("fresh_resume") is True, "config/ai_agents.json must set fresh_resume: true")

    now = dt.datetime(2026, 12, 2, 12, 0, tzinfo=BKK)
    clock = FakeClock(now)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks_dir = root / "handoff" / "tasks"
        tasks_dir.mkdir(parents=True)
        (tasks_dir / "t-done.md").write_text(
            _task_text(owner="claude:1", status="done", last_commit="dddd1111"), encoding="utf-8"
        )
        (tasks_dir / "t-live.md").write_text(
            _task_text(owner="codex:2", lease="2026-12-02 12:30 +0700", last_commit="bbbb2222").replace("Status:", "Tier: simple\nStatus:"), encoding="utf-8"
        )
        (tasks_dir / "t-claude.md").write_text(
            _task_text(owner="claude:3", lease="2026-12-02 11:00 +0700", last_commit="cccc3333").replace("Status:", "Tier: hard\nStatus:"), encoding="utf-8"
        )
        (tasks_dir / "t-codex.md").write_text(
            _task_text(owner="codex:4", lease="", last_commit="eeee4444").replace("Status:", "Queue: auto\nTier: normal\nStatus:"), encoding="utf-8"
        )
        (tasks_dir / "t-gemini.md").write_text(
            _task_text(owner="gemini:5", lease="2026-12-02 10:00 +0700", last_commit="ffff5555").replace("Status:", "Tier: normal\nStatus:"), encoding="utf-8"
        )

        launched = []

        def fake_popen(argv, **kwargs):
            launched.append(list(argv))
            return FakeProc(0, "ok\n", "")

        reg = AgentRegistry(cfg)
        state = {"ping": {}, "reassigned": {}, "status_asked": {}}
        pinger = AgentPinger(reg, ResetClock({}), root, state, now=clock, popen_fn=lambda *a, **kw: FakeProc(0, "ok\n", ""))
        pinger.tick(now)

        class FullQuota:
            def read_all(self, at):
                return {aid: AgentQuota(aid, status="ok", buckets=[QuotaBucket("5h", 90)], observed_at=at) for aid in reg.agents}

        disp = LeaseDispatcher(
            reg, pinger, root, state, now=clock, quota_reader=FullQuota(),
            popen_fn=fake_popen, git_fn=_make_git({"dddd1111"}),
        )
        t.eq(disp.fresh_resume_board(now), [], "never resume an expired owner without termination evidence")
        disp.owner_stopped = lambda *args: True
        actions = disp.fresh_resume_board(now)
        names = [a[1] for a in actions]
        t.ok("t-done" not in names, f"DONE task must be skipped, got {names}")
        t.ok("t-live" not in names, f"live-lease task must be skipped, got {names}")
        t.ok(set(names) == {"t-claude", "t-codex", "t-gemini"}, f"expected 3 unfinished tasks, got {names}")
        t.ok(("fresh_resume", "t-codex", "codex") in actions,
             f"assessed normal task resumes at matching admission tier, got {actions}")
        t.ok(len(launched) == 3, f"expected 3 Popen launches, got {len(launched)}")

        for argv in launched:
            joined = " ".join(argv)
            t.ok("--continue" not in argv, f"no --continue allowed: {argv}")
            t.ok("--resume" not in argv, f"no --resume allowed: {argv}")
            t.ok("-r" not in argv, f"no -r allowed: {argv}")
            t.ok("codex resume" not in joined, f"no codex resume allowed: {argv}")
            prompt = argv[-1]
            t.ok("tools/ai_brief.txt" in prompt, f"prompt missing ai_brief.txt: {prompt}")
            t.ok("handoff/tasks/" in prompt, f"prompt missing task file: {prompt}")
            t.ok("python tools/handoff.py check" in prompt, f"prompt missing handoff check: {prompt}")

        # Verify Claude uses cheap model, Codex uses codex_dispatch.py, Gemini uses gemini_dispatch.py
        claude_argv = [a for a in launched if a[0] == "claude"][0]
        t.ok("opus" in claude_argv, f"hard Claude fresh_resume retains assessed model, got {claude_argv}")
        t.ok(any("codex_dispatch.py" in " ".join(a) for a in launched), "codex must use codex_dispatch.py")
        t.ok(any("gemini_dispatch.py" in " ".join(a) for a in launched), "gemini must use gemini_dispatch.py")

        # Verify fresh_resume: false disables fresh_resume_board
        cfg_off = dict(cfg, fresh_resume=False)
        disp_off = LeaseDispatcher(
            AgentRegistry(cfg_off), pinger, root, state, now=clock,
            popen_fn=fake_popen, git_fn=_make_git({"dddd1111"}),
        )
        t.ok(disp_off.fresh_resume_board(now) == [], "fresh_resume: false must disable fresh_resume_board")
