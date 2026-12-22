"""Periodic cheap availability pings for each registered AI (user 2026-12-02).

Runs each agent's configured cheap-tier ping command at low priority, parses
usage-limit messages and reset times with ResetClock (reset_time.py), logs every
check to .local/ai_watch/ping.log, and maintains per-AI available /
unavailable-until state.
"""
import datetime as dt
import os
import shutil
import subprocess
from pathlib import Path

UTC = dt.timezone.utc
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


class AgentPinger:
    def __init__(self, registry, clock, repo_root, state, now=None, popen_fn=None, event_fn=None):
        self.registry = registry
        self.clock = clock
        self.repo_root = Path(repo_root)
        self.state = state
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.popen_fn = popen_fn or subprocess.Popen
        self.event = event_fn or (lambda msg: None)
        self.state.setdefault("availability", {})
        self.state.setdefault("limited", {})

    def log_path(self):
        return self.repo_root / self.registry.ping_log

    def is_available(self, agent_id, now=None):
        now = now or self.now()
        if not self.registry.enabled(agent_id):
            return False
        rec = self.state["availability"].get(agent_id)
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
        rc, output = self._run(argv)
        limited = self.registry.is_limit(agent_id, output)
        reset = self.clock.parse(output, now) if (limited or rc != 0) else None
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
        else:
            until = reset or (now + dt.timedelta(minutes=self.registry.unknown_retry_minutes))
            rec = {
                "status": "unavailable",
                "unavailable_until": _iso(until),
                "last_ping": _iso(now),
                "reason": (output.strip()[:160] or ("exit %s" % rc)),
            }
        self.state["availability"][agent_id] = rec
        self._log(now, agent_id, rec)
        return rec

    def _run(self, argv):
        if argv and self.popen_fn is subprocess.Popen:
            resolved = _resolve_exe(argv[0])
            if resolved:
                argv = [resolved] + list(argv[1:])
        kwargs = {
            "cwd": str(self.repo_root),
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
            try:
                proc.kill()
            except Exception:
                pass
            return -1, "ping timeout"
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
