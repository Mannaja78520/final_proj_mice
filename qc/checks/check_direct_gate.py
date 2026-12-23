"""A worker started by hand obeys pause, lease and tier, and a slow ping is not a usage limit (user 2026-12-23).

The gate runs in a real throwaway git repository with a real task file. The pings use a fake
CLI and a fake quota reading, so no AI is called.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Direct worker start obeys pause, lease and tier; a ping without answer is unknown, not limited"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
TZ = dt.timezone(dt.timedelta(hours=7))


def _git(root, *args):
    subprocess.run(["git", "-c", "user.name=qc", "-c", "user.email=qc@example.invalid"] + list(args), cwd=str(root),
                   check=True, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _task(root, **fields):
    head = {"Goal": "g", "Status": "active", "Branch": "claude/demo", "Tier": "hard"}
    head.update({k.replace("_", "-"): v for k, v in fields.items()})
    text = "# demo\n\n" + "".join("%s: %s\n" % kv for kv in head.items() if kv[1] is not None) + "\n## Next step\nchange demo.py step by step, then run its own check\n"
    (root / "handoff" / "tasks" / "demo.md").write_text(text, encoding="utf-8")


def _gate(t):
    from limitwatch import direct_gate as G, owner_proof as O
    soon = (dt.datetime.now(TZ) + dt.timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M %z")
    past = (dt.datetime.now(TZ) - dt.timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M %z")
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "handoff" / "tasks").mkdir(parents=True)
        _git(root, "init", "-q", "-b", "main")
        _git(root, "commit", "-q", "--allow-empty", "-m", "x")
        claims = []

        def claim(r, task, agent):
            claims.append(agent)
            _task(root, Owner=agent, Lease_until=soon)
            return 0, ""

        def start(agent="codex", tier=None, **kw):
            del claims[:]
            try:
                return G.enter(F.CODE, str(root), agent, tier, claim=claim, **kw)
            except SystemExit as e:
                return "refused: %s" % e

        _task(root)
        t.ok(start(tier="simple") == "simple" and not claims, "on main no task is touched", "")
        _git(root, "checkout", "-q", "-b", "claude/demo")
        t.ok(start() == "hard" and claims == ["codex"], "a free task is claimed and gives its tier", repr(claims))
        rec = O.read(root, "demo") or {}
        t.ok([p for p, _ in rec.get("procs", [])] == [os.getpid()], "the recorded holder is this worker", repr(rec))
        _task(root)
        got = start(tier="simple")
        t.ok("needs tier hard" in got and not claims, "a weaker tier is refused", got)
        _task(root, Tier=None)
        got = start()
        t.ok("no Tier" in got and not claims, "a task without a tier is refused", got)
        t.ok(start(tier="normal") == "normal", "a tier given by hand is enough", "")
        _task(root, Queue="paused")
        got = start()
        t.ok("paused" in got and not claims, "a paused task is refused", got)
        _task(root, Owner="claude", Lease_until=soon)
        got = start()
        t.ok("claude holds the lease" in got and not claims, "a live lease of another AI is refused", got)
        t.ok(start(read_only=True) is None and not claims, "a read-only question needs no lease", "")
        os.environ[G.PASS_ENV] = G.pass_for("demo", "codex")
        t.ok(start() is None and not claims and G.PASS_ENV not in os.environ, "AI Watch's own launch passes once", "")
        os.environ[G.PASS_ENV] = G.pass_for("other", "codex")
        t.ok("refused" in start(), "a pass for another task does not count", "")

        # A worker that is really running, with a live and with an ended lease.
        p = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(60)"],
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            import psutil
            for lease, word in ((soon, "already runs"), (past, "still runs")):
                _task(root, Owner="codex", Lease_until=lease)
                O.clear(root, "demo")
                O.save(root, "demo", "codex", lease, [(p.pid, psutil.Process(p.pid).create_time())])
                got = start()
                t.ok(word in got and not claims, "a second worker is refused: %s" % word, got)
            _task(root, Owner="codex", Lease_until=soon)
            O.save(root, "demo", "codex", soon, [(p.pid, psutil.Process(p.pid).create_time())])
        except ImportError:
            t.skip("psutil is not installed")
        finally:
            p.kill()
            p.wait(10)
        t.ok(start() == "hard" and claims == ["codex"], "after that worker ended the task can start at once", "")
        rec = O.read(root, "demo") or {}
        if rec:                                    # the same proof with a full owner name
            _task(root, Owner="codex:ai-watch", Lease_until=soon)
            O._write(root, "demo", dict(rec, owner="codex:ai-watch", lease_until=soon, procs=[[p.pid, 1.0]]))
            O._note_kids(psutil, root, "demo", [[p.pid, 1.0]])
            t.ok(start() == "hard" and claims == ["codex:ai-watch"], "a stopped owner keeps its full name in the claim", repr(claims))
        _task(root, Owner="codex", Lease_until=soon)
        O.clear(root, "demo")
        got = start()
        t.ok("nothing proves" in got and not claims, "a live lease without a process record is refused", got)

        # A model named by hand must not go below the tier; one unknown to the config is the user's choice.
        _task(root)
        tiers = json.loads((F.CODE / "config" / "ai_model_tiers.json").read_text(encoding="utf-8"))["codex"]["tiers"]
        got = start(model=tiers["simple"]["model"])
        t.ok("only for tier simple" in got and not claims, "a simple model on a hard task is refused", got)
        t.ok(start(model=tiers["hard"]["model"]) == "hard", "the hard model is fine", "")
        _task(root)
        t.ok(start(model="named-by-user") == "hard", "a model outside the config is fine", "")

        # Two open tasks on one branch: AI Watch's pass counts for either.
        _task(root, Owner="codex", Lease_until=soon)
        (root / "handoff" / "tasks" / "zeta.md").write_text(
            (root / "handoff" / "tasks" / "demo.md").read_text(encoding="utf-8"), encoding="utf-8")
        os.environ[G.PASS_ENV] = G.pass_for("zeta", "codex")
        t.ok(start() is None and not claims, "a pass for the second task on the branch counts", "")
        zeta = root / "handoff" / "tasks" / "zeta.md"
        _task(root)
        O.clear(root, "demo")
        O.save(root, "zeta", "codex", past, [O.me()])
        real, O.running = O.running, lambda main, name: name == "zeta"
        zeta.write_text((root / "handoff" / "tasks" / "demo.md").read_text(encoding="utf-8").replace("# demo", "# zeta"),
                        encoding="utf-8")
        try:
            got = start()
        finally:
            O.running = real
        t.ok("same branch" in got and not claims, "a worker on the second task of the branch blocks the first", got)
        zeta.unlink()

        # Two starts at the same moment: one waits for the other, then sees the worker.
        _task(root)
        O.clear(root, "demo")
        go, both = threading.Barrier(2), []

        def slow(r, task, agent):
            both.append("claim")
            time.sleep(0.5)
            _task(root, Owner=agent, Lease_until=soon)
            return 0, ""

        def one():
            go.wait()
            try:
                both.append(G.enter(F.CODE, str(root), "codex", None, claim=slow))
            except SystemExit as e:
                both.append(str(e))

        two = [threading.Thread(target=one) for _ in range(2)]
        [x.start() for x in two]
        [x.join(30) for x in two]
        t.ok(both.count("claim") == 1 and both.count("hard") == 1 and len(both) == 3,
             "two starts at once give one worker", repr(both))


def _pings(t):
    from handoff_live import ai_limit_reason
    from limitwatch.agents import AgentRegistry
    from limitwatch.pinger import AgentPinger
    from limitwatch.quota import AgentQuota, QuotaBucket
    from limitwatch.reset_time import ResetClock
    now = dt.datetime(2026, 12, 2, 10, 0, tzinfo=TZ)

    def quota(left, age=0, reset=5):
        return AgentQuota("codex", "ok", [QuotaBucket("week", left, now + dt.timedelta(hours=reset))],
                          observed_at=now - dt.timedelta(minutes=age))

    with tempfile.TemporaryDirectory() as d:
        def ping(answer, q=None, state=None):
            def popen(argv, **kw):
                if isinstance(answer, Exception) and not isinstance(answer, subprocess.TimeoutExpired):
                    raise answer

                class P:
                    returncode = 1

                    def communicate(self, timeout=None):
                        if isinstance(answer, Exception):
                            raise answer
                        return answer.encode(), b""

                    def kill(self):
                        pass
                return P()
            reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json", Path(d) / "off")
            state = {} if state is None else state
            p = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), d, state, now=lambda: now,
                            popen_fn=popen, quota_fn=lambda a, n: q)
            return p, p.ping("codex", now), state

        slow = subprocess.TimeoutExpired("codex", 1)
        p, rec, _ = ping(slow, quota(60))
        t.ok(rec["status"] == "available" and p.is_available("codex", now), "slow ping with fresh quota: free", repr(rec))
        p, rec, _ = ping(slow, quota(1, age=300))
        t.ok(rec["status"] == "unavailable" and rec["unavailable_until"].startswith("2026-12-02T08:00"),
             "slow ping with used quota: limited until its reset", repr(rec))
        p, rec, state = ping(slow, quota(60, age=300))
        t.ok(rec["status"] == "unknown" and not p.is_available("codex", now), "old quota: unknown, no new work", repr(rec))
        t.ok("codex" not in state["limited"], "unknown is never written as limited", repr(state["limited"]))
        text = ai_limit_reason(state, "codex", now)
        t.ok("unknown" in text and "limited" not in text, "the board says unknown", text)
        t.ok(not p.due("codex", now + dt.timedelta(minutes=4)) and p.due("codex", now + dt.timedelta(minutes=5)),
             "asked again after 5 minutes", "")
        p, rec, _ = ping(slow, None, state)
        t.ok(rec["tries"] == 2 and not p.due("codex", now + dt.timedelta(minutes=9)), "then twice as late", repr(rec))
        state["availability"]["codex"]["tries"] = 50
        t.ok(p.due("codex", now + dt.timedelta(minutes=31)), "but never later than a normal ping", "")
        for words in ("getaddrinfo ENOTFOUND api", "connect ECONNREFUSED", "HTTP 500, retry in 3h", "", OSError("busy")):
            _, rec, state = ping(words, None)
            t.ok(rec["status"] == "unknown" and "limited" not in ai_limit_reason(state, "codex", now),
                 "not a limit message, so unknown: %r" % words, repr(rec))
        _, rec, _ = ping("503 service unavailable", quota(60))
        t.ok(rec["status"] == "unknown", "a server error with quota left: unknown, not free", repr(rec))
        _, rec, state = ping(FileNotFoundError("codex"), quota(60))
        t.ok("not found" in ai_limit_reason(state, "codex", now), "a missing program is not shown as limited", "")
        t.ok(rec["status"] == "unavailable" and rec["reason"] == "program not found", "missing program is named", repr(rec))


def run(t):
    _gate(t)
    _pings(t)
