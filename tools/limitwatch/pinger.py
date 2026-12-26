"""Periodic cheap availability pings for each registered AI (user 2026-12-02).

Runs each agent's configured cheap-tier ping command at low priority, parses
usage-limit messages and reset times with ResetClock (reset_time.py), logs every
check to .local/ai_watch/ping.log, and maintains per-AI available /
unavailable-until state. A ping that gets no answer proves nothing about the limit
(user 2026-12-23): the real quota decides, and without one the AI is "unknown", gets no
new work and is asked again soon.
"""
import datetime as dt
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

UTC = dt.timezone.utc
TIMED_OUT, NOT_FOUND = "ping timeout", "program not found"
FIRST_RETRY_SECONDS = 300            # an unclear ping is asked again after this, then twice as late each time
LOW_PRIORITY_FLAGS = 0x08000000 | 0x00000200 | 0x00000040  # NO_WINDOW | NEW_GROUP | IDLE_PRIORITY


def _iso(t):
    return t.astimezone(UTC).isoformat() if t else None


def _t(s):
    return dt.datetime.fromisoformat(s) if s else None


def _text(chunk):
    if chunk is None:
        return ""
    if isinstance(chunk, bytes):
        return chunk.decode("utf-8", errors="replace")
    return str(chunk)


def _resolve_exe(cmd, home=None):
    """Resolve CLI executable, including Windows .cmd shims and ~/.local/bin/<cmd>.exe."""
    if not cmd:
        return cmd
    found = shutil.which(cmd)
    if found:
        return found
    if os.name == "nt":
        base = Path(home) if home else Path.home()
        for ext in (".exe", ".cmd", ".bat"):
            cand = base / ".local" / "bin" / (cmd + ext)
            if cand.is_file():
                return str(cand)
    return None


def _kill_tree(proc):
    """Stop our own ping with its children: killing a .cmd shim alone leaves the real CLI running."""
    try:
        import psutil
        kids = psutil.Process(proc.pid).children(recursive=True)
    except Exception:                       # psutil is missing, or the process is already gone
        kids = []
    for p in [proc] + kids:
        try:
            p.kill()
        except Exception:
            pass
    try:
        proc.communicate(timeout=5)
    except Exception:
        pass


class AgentPinger:
    def __init__(self, registry, clock, repo_root, state, now=None, popen_fn=None, event_fn=None, quota_fn=None):
        self.registry = registry
        self.clock = clock
        self.repo_root = Path(repo_root)
        self.state = state
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.popen_fn = popen_fn or subprocess.Popen
        self.event = event_fn or (lambda msg: None)
        self.quota_fn = quota_fn or (lambda agent_id, now: None)
        self.state.setdefault("availability", {})
        self.state.setdefault("limited", {})

    def log_path(self):
        return self.repo_root / self.registry.ping_log

    def is_available(self, agent_id, now=None):
        now = now or self.now()
        if not self.registry.enabled(agent_id):
            return False
        rec = self.state["availability"].get(agent_id)
        if rec and rec.get("status") == "unknown":
            return False
        if rec and rec.get("status") == "unavailable":
            until = _t(rec.get("unavailable_until"))
            if until is None or until > now:
                return False
        lim = _t(self.state["limited"].get(agent_id))
        if lim and lim > now:
            return False
        return agent_id in self.registry.agents

    def due(self, agent_id, now):
        rec = self.state["availability"].get(agent_id)
        if not rec or not rec.get("last_ping"):
            return True
        last = _t(rec["last_ping"])
        age = (now - last).total_seconds()
        if rec.get("status") == "unknown":
            wait = FIRST_RETRY_SECONDS * 2 ** min(int(rec.get("tries", 1)) - 1, 10)
            return age >= min(wait, self.registry.ping_interval)
        if rec.get("status") == "unavailable":
            until = _t(rec.get("unavailable_until"))
            if until and until > now:      # the reset is known: wait for it, with a rare backstop
                return age >= self.registry.unavailable_recheck
            if until and last < until:
                return True
        return age >= self.registry.ping_interval

    def tick(self, now=None):
        now = now or self.now()
        results = {}
        for aid in self.registry.ids():
            if self.registry.enabled(aid) and self.due(aid, now):
                results[aid] = self.ping(aid, now)
        return results

    def ping(self, agent_id, now=None):
        now = now or self.now()
        if not self.registry.enabled(agent_id):
            return None
        argv = self.registry.format_argv(agent_id, "ping", prompt=self.registry.prompt("ping"))
        try:
            if self.registry.get(agent_id).get("ping", {}).get("isolated_cwd"):
                with tempfile.TemporaryDirectory(prefix="ai-ping-", ignore_cleanup_errors=True) as cwd:
                    rc, output = self._run(argv, cwd)
            else:
                rc, output = self._run(argv)
        except OSError as e:
            rc, output = -1, str(e)
        limited = self.registry.is_limit(agent_id, output)
        reset = self.clock.parse(output, now) if limited else None
        prev = self.state["availability"].get(agent_id, {}).get("status")
        if limited:
            until = reset or (now + dt.timedelta(minutes=self.registry.unknown_retry_minutes))
            rec = {
                "status": "unavailable",
                "unavailable_until": _iso(until),
                "last_ping": _iso(now),
                "reason": output.strip()[:160] or "usage limit",
            }
            self.state["limited"][agent_id] = _iso(until)
        elif rc == 0:
            rec = {
                "status": "available",
                "unavailable_until": None,
                "last_ping": _iso(now),
                "last_ok": _iso(now),
                "reason": "ok",
            }
            self.state["limited"].pop(agent_id, None)
            if prev == "unavailable":
                self.event("PING BACK %s: available again" % agent_id)
        elif output != NOT_FOUND:            # any other failure says nothing about the limit
            rec = self._unclear(agent_id, output or "exit %s" % rc, now)
        else:
            rec = {
                "status": "unavailable",
                "unavailable_until": _iso(now + dt.timedelta(minutes=self.registry.unknown_retry_minutes)),
                "last_ping": _iso(now),
                "reason": NOT_FOUND,
            }
        self.state["availability"][agent_id] = rec
        self._log(now, agent_id, rec)
        return rec

    def _unclear(self, agent_id, output, now):
        """No clear answer. The real quota decides; without one the state is unknown, never "limited"."""
        reason = output.strip()[:160]
        try:
            quota = self.quota_fn(agent_id, now)
        except Exception as e:
            self.event("PING QUOTA %s unreadable: %s" % (agent_id, e))
            quota = None
        if quota is not None and quota.status == "ok":
            least = float(self.registry.min_left_percent)
            low = [b for b in quota.active_buckets(now) if b.left_percent < least]
            if low:                         # used quota does not come back before its reset, so age is no matter
                resets = [b.reset_at for b in low if b.reset_at]
                until = max(resets) if resets else now + dt.timedelta(minutes=self.registry.unknown_retry_minutes)
                return {"status": "unavailable", "unavailable_until": _iso(until), "last_ping": _iso(now),
                        "reason": "quota %d%% left" % round(min(b.left_percent for b in low))}
            age = (now - quota.observed_at).total_seconds() if quota.observed_at else None
            limit = float(self.registry.cfg.get("quota_parallel", {}).get("max_age_minutes", 30)) * 60
            if output == TIMED_OUT and quota.active_buckets(now) and age is not None and 0 <= age <= limit:
                self.state["limited"].pop(agent_id, None)
                return {"status": "available", "unavailable_until": None, "last_ping": _iso(now), "last_ok": _iso(now),
                        "reason": "slow ping, quota %d%% left" % round(quota.min_left_percent(now))}
        old = self.state["availability"].get(agent_id, {})
        tries = int(old.get("tries", 0)) + 1 if old.get("status") == "unknown" else 1
        return {"status": "unknown", "unavailable_until": None, "last_ping": _iso(now), "tries": tries, "reason": reason}

    def _run(self, argv, cwd=None):
        if argv and self.popen_fn is subprocess.Popen:
            resolved = _resolve_exe(argv[0])
            if not resolved:
                return -1, NOT_FOUND
            argv = [resolved] + list(argv[1:])
        kwargs = {
            "cwd": str(cwd or self.repo_root),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
        }
        if os.name == "nt":
            kwargs["creationflags"] = LOW_PRIORITY_FLAGS
        try:
            proc = self.popen_fn(argv, **kwargs)
            out, err = proc.communicate(timeout=self.registry.ping_timeout)
            return proc.returncode, (_text(out) + "\n" + _text(err)).strip()
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            return -1, TIMED_OUT
        except FileNotFoundError:
            return -1, NOT_FOUND
        except OSError as e:
            return -1, str(e)

    def _log(self, now, agent_id, rec):
        path = self.log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        line = "%s %s status=%s until=%s reason=%s\n" % (
            now.astimezone().strftime("%Y-%m-%d %H:%M:%S"),
            agent_id,
            rec["status"],
            rec.get("unavailable_until") or "-",
            (rec.get("reason") or "").replace("\n", " ")[:120],
        )
        with open(path, "a", encoding="utf-8", newline="") as f:
            f.write(line)
