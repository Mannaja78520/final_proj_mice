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


def _kill_tree(proc, drain=True):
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
    if drain:
        try:
            proc.communicate(timeout=5)
        except Exception:
            pass


def mark_limit(state, agent_id, until, observed_at, *, predicted=None):
    """Record the deadline and both the first and latest observations of this limit."""
    state.setdefault("limited", {})[agent_id] = _iso(until)
    observations = state.setdefault("limit_observed_at", {})
    state.setdefault("limit_started_at", {}).setdefault(agent_id, observations.get(agent_id) or _iso(observed_at))
    observations[agent_id] = _iso(observed_at)
    predictions = state.setdefault("limit_predictions", {})
    if predicted is not None:
        predictions[agent_id] = {b.window: b.left_percent for b in predicted}
    else:
        predictions.pop(agent_id, None)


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

    def has_limit(self, agent_id, now):
        until = _t(self.state["limited"].get(agent_id))
        rec = self.state["availability"].get(agent_id, {})
        unavailable = _t(rec.get("unavailable_until"))
        return bool((until and until > now) or (rec.get("status") == "unavailable"
                    and rec.get("reason") != NOT_FOUND and (unavailable is None or unavailable > now)))

    def _predicted_hold(self, agent_id, now):
        until = _t(self.state["limited"].get(agent_id))
        return bool(until and until > now and agent_id in self.state.get("limit_predictions", {}))

    def _blocked_at(self, agent_id):
        """When the block was last confirmed; None for an old state file that only kept the deadline."""
        rec = self.state["availability"].get(agent_id, {})
        pinged = _t(rec.get("last_ping"))
        if agent_id not in self.state["limited"]:
            return pinged
        marked = _t(self.state.get("limit_observed_at", {}).get(agent_id))
        # an expired mark may still be stored when a later ping found the quota empty again
        return max(marked, pinged) if marked and pinged and rec.get("status") == "unavailable" else marked

    def reconcile_quota(self, agent_id, quota, now):
        if not self.registry.enabled(agent_id) or not self.has_limit(agent_id, now):
            return False
        if not quota or quota.status != "ok" or not quota.complete or not quota.observed_at or not quota.buckets:
            return False
        age = now - quota.observed_at
        max_age = dt.timedelta(minutes=float(self.registry.cfg.get("quota_parallel", {}).get("max_age_minutes", 30)))
        if not dt.timedelta(0) <= age <= max_age:
            return False
        rec = self.state["availability"].get(agent_id, {})
        if rec.get("reason") == NOT_FOUND:
            return False
        marked = self._blocked_at(agent_id)
        if marked is None:
            # Legacy state has a deadline but no observation time. Only a new
            # live observation in this pass can prove it wrong.
            if not quota.live or quota.observed_at != now:
                return False
        elif quota.observed_at <= marked:
            return False
        previous = _t(self.state.get("last_quota_recovery", {}).get(agent_id))
        started = _t(self.state.get("limit_started_at", {}).get(agent_id)) or marked
        backoff = dt.timedelta(seconds=self.registry.unavailable_recheck)
        if previous and started and previous <= started < previous + backoff and now < started + backoff:
            return False  # the provider contradicted our last recovery, so give it time before retrying
        if any(b.is_expired(now) or b.left_percent <= self.registry.min_left_percent for b in quota.recovery_buckets):
            return False
        if self._predicted_hold(agent_id, now):
            prior = self.state["limit_predictions"][agent_id]
            remaining = {b.window: b.left_percent for b in quota.buckets}
            if not quota.live or not prior or any(remaining.get(window, 0) <= left for window, left in prior.items()):
                return False
        self._record_recovery(agent_id, {
            "status": "available", "unavailable_until": None, "last_ping": _iso(now),
            "last_ok": _iso(quota.observed_at), "reason": "quota recovered",
        })
        self.event("QUOTA BACK %s: available again" % agent_id)
        return True

    def read_quota(self, agent_id, reader, now):
        if not reader or not self.registry.enabled(agent_id):
            return None
        read = getattr(reader, "read_live", reader.read) if self.has_limit(agent_id, now) else reader.read
        quota = read(agent_id, now)
        self.reconcile_quota(agent_id, quota, now)
        return quota

    def clear_limit(self, agent_id):
        aliases = [marked for marked in self.state["limited"] if self.registry.resolve(marked) == agent_id]
        for marked in set(aliases) | {agent_id}:
            self.state["limited"].pop(marked, None)
            self.state.get("limit_observed_at", {}).pop(marked, None)
            self.state.get("limit_started_at", {}).pop(marked, None)
            self.state.get("limit_predictions", {}).pop(marked, None)

    def _deadlines(self, agent_id):
        """Every saved deadline of this limit: the mark, and a denial kept only in availability."""
        rec = self.state["availability"].get(agent_id, {})
        denied = rec.get("unavailable_until") if rec.get("status") == "unavailable" and rec.get("reason") != NOT_FOUND else None
        return [t for t in (_t(self.state["limited"].get(agent_id)), _t(denied)) if t]

    def limit_snapshot(self, agent_id):
        marked = self._blocked_at(agent_id)
        deadline = max(self._deadlines(agent_id), default=None)
        return [_iso(deadline), marked and _iso(marked), agent_id in self.state.get("limit_predictions", {})]

    def adopt_recovery(self, agent_id, proof):
        """Return whether the sender's proof still matches the watcher's limit."""
        snapshot, recovery = proof
        if self.registry.enabled(agent_id) and snapshot == self.limit_snapshot(agent_id):
            self._record_recovery(agent_id, recovery)
            return True
        return False

    def _record_recovery(self, agent_id, rec):
        self.clear_limit(agent_id)
        self.state["availability"][agent_id] = rec
        self.state.setdefault("last_quota_recovery", {})[agent_id] = rec["last_ok"]

    def due(self, agent_id, now):
        rec = self.state["availability"].get(agent_id, {})
        last = _t(rec.get("last_ping"))
        marked = _t(self.state.get("limit_observed_at", {}).get(agent_id))
        if self.has_limit(agent_id, now):
            latest = max((t for t in (last, marked) if t is not None), default=None)
            return latest is None or (now - latest).total_seconds() >= self.registry.unavailable_recheck
        if last is None:
            return True
        age = (now - last).total_seconds()
        if rec.get("status") == "unknown":
            wait = FIRST_RETRY_SECONDS * 2 ** min(int(rec.get("tries", 1)) - 1, 10)
            return age >= min(wait, self.registry.ping_interval)
        if rec.get("status") == "unavailable":
            until = _t(rec.get("unavailable_until"))
            if until and until > now:
                return age >= self.registry.unavailable_recheck  # includes a missing CLI
            if until and last < until:
                return True
        return age >= self.registry.ping_interval

    def tick(self, now=None):
        now = now or self.now()
        results = {}
        for aid in self.registry.ids():
            if not self.registry.enabled(aid):
                continue
            if self.has_limit(aid, now):
                quota = self._quota(aid, now)
                if self.reconcile_quota(aid, quota, now):
                    continue
                if (quota and quota.live and quota.observed_at == now
                        and (quota.status == "blocked" or any(b.left_percent <= self.registry.min_left_percent
                             for b in quota.recovery_buckets if not b.is_expired(now)))):
                    if self._predicted_hold(aid, now):
                        self.state["limit_observed_at"][aid] = _iso(now)
                        continue  # keep the forecast windows even if another pool is depleted
                    rec = self.state["availability"].get(aid, {})
                    deadlines = (_t(self.state["limited"].get(aid)), _t(rec.get("unavailable_until")))
                    until = max((t for t in deadlines if t and t > now),
                                default=now + dt.timedelta(minutes=self.registry.unknown_retry_minutes))
                    mark_limit(self.state, aid, until, now)  # invalidate older recovery receipts
                    continue  # live exhaustion is already confirmed, no model ping needed
                if self._predicted_hold(aid, now):
                    continue  # a cheap model ping cannot prove the forecast window refilled
            if self.due(aid, now):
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
            mark_limit(self.state, agent_id, until, now)
        elif rc == 0:
            rec = {
                "status": "available",
                "unavailable_until": None,
                "last_ping": _iso(now),
                "last_ok": _iso(now),
                "reason": "ok",
            }
            self.clear_limit(agent_id)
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

    def _quota(self, agent_id, now):
        try:
            return self.quota_fn(agent_id, now)
        except Exception as e:
            self.event("PING QUOTA %s unreadable: %s" % (agent_id, e))
            return None

    def _unclear(self, agent_id, output, now):
        """No clear answer. The real quota decides; without one the state is unknown, never "limited"."""
        reason = output.strip()[:160]
        quota = self._quota(agent_id, now)
        already_limited = self.has_limit(agent_id, now)
        retry = now + dt.timedelta(minutes=self.registry.unknown_retry_minutes)
        if quota is not None and quota.status == "ok":
            least = float(self.registry.min_left_percent)
            low = [b for b in quota.active_buckets(now) if b.left_percent < least]
            age = (now - quota.observed_at).total_seconds() if quota.observed_at else None
            limit = float(self.registry.cfg.get("quota_parallel", {}).get("max_age_minutes", 30)) * 60
            fresh = age is not None and 0 <= age <= limit
            # Keep the original reset for an initial low reading, but require live
            # evidence to strengthen an existing limit and invalidate older receipts.
            if low and (not already_limited or (quota.live and quota.observed_at == now)):
                resets = [b.reset_at for b in low if b.reset_at]
                until = max([t for t in self._deadlines(agent_id) if t > now] + [max(resets) if resets else retry])
                if self._predicted_hold(agent_id, now):
                    self.state["limit_observed_at"][agent_id] = _iso(now)  # keep the forecast windows
                else:
                    mark_limit(self.state, agent_id, until, now)  # an unclear ping must not lift this denial later
                return {"status": "unavailable", "unavailable_until": _iso(until), "last_ping": _iso(now),
                        "reason": "quota %d%% left" % round(min(b.left_percent for b in low))}
            if output == TIMED_OUT and not already_limited and quota.active_buckets(now) and fresh:
                return {"status": "available", "unavailable_until": None, "last_ping": _iso(now), "last_ok": _iso(now),
                        "reason": "slow ping, quota %d%% left" % round(quota.min_left_percent(now))}
        old = self.state["availability"].get(agent_id, {})
        marked = _t(self.state["limited"].get(agent_id))
        if already_limited and not (marked and marked > now):
            # An older state file kept this denial only in availability. Move it to the mark
            # with its own time, so "unknown" neither lifts it nor invalidates a receipt.
            mark_limit(self.state, agent_id, max([t for t in self._deadlines(agent_id) if t > now], default=retry),
                       self._blocked_at(agent_id) or now)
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
