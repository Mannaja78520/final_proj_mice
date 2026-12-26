"""Failover policy for AI workers: bounded transient retry, limit move, failure cooldown (user 2026-12-10).

Small, config-driven helper over config/ai_agents.json `failover` settings:
- Transient error -> retry the same AI up to `max_transient_retries`.
- Limit hit -> mark limited and move the task to the next available AI of the same tier.
- N failures in a row (`pause_after_failures`) -> pause that AI for `cooldown_minutes`
  so the board shows it and dispatch skips it until cooldown expires.
"""
import datetime as dt
import re

from .pinger import mark_limit

UTC = dt.timezone.utc


def _iso(t):
    return t.astimezone(UTC).isoformat() if t else None


def _t(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(str(s))
    except ValueError:
        return None


class FailoverPolicy:
    def __init__(self, registry, state, clock=None):
        self.registry = registry
        self.state = state
        self.clock = clock
        cfg = registry.failover_cfg
        self.max_transient_retries = int(cfg.get("max_transient_retries", 2))
        self.pause_after_failures = int(cfg.get("pause_after_failures", 3))
        self.cooldown_minutes = int(cfg.get("cooldown_minutes", 15))
        self._transient_re = [re.compile(p, re.I) for p in cfg.get("transient_patterns", [])]
        self._bucket()

    def _bucket(self):
        fo = self.state.setdefault("failover", {})
        fo.setdefault("agent_failures", {})
        fo.setdefault("paused_until", {})
        fo.setdefault("pause_reason", {})
        fo.setdefault("task_retries", {})
        return fo

    def pause_until(self, agent_id, now):
        fo = self._bucket()
        until = _t(fo["paused_until"].get(agent_id))
        return until if until and until > now else None

    def is_paused(self, agent_id, now):
        return self.pause_until(agent_id, now) is not None

    def pause_reason(self, agent_id):
        return self._bucket()["pause_reason"].get(agent_id, "")

    def classify(self, agent_id, rc, output):
        if self.registry.is_limit(agent_id, output):
            return "limit"
        if rc == 0 or rc is None:
            return "ok"
        if any(p.search(output or "") for p in self._transient_re):
            return "transient"
        return "error"

    def record_success(self, agent_id, task_name=None):
        fo = self._bucket()
        fo["agent_failures"][agent_id] = 0
        fo["paused_until"].pop(agent_id, None)
        fo["pause_reason"].pop(agent_id, None)
        if task_name:
            fo["task_retries"].pop(task_name, None)

    def _pick_next(self, exclude_agent, tier, now, is_available_fn=None):
        for aid in self.registry.prefer_order(tier, exclude=[exclude_agent]):
            if self.is_paused(aid, now):
                continue
            if is_available_fn and not is_available_fn(aid, now):
                continue
            return aid
        return None

    def record_outcome(self, agent_id, task_name, rc, output, now, tier=None, is_available_fn=None):
        kind = self.classify(agent_id, rc, output)
        if kind == "ok":
            self.record_success(agent_id, task_name)
            return {"action": "done", "kind": "ok", "next_agent": None, "paused": False}

        fo = self._bucket()
        if kind == "limit":
            reset = self.clock.parse(output or "", now) if self.clock else None
            until = reset or (now + dt.timedelta(minutes=self.registry.unknown_retry_minutes))
            mark_limit(self.state, agent_id, until, now)
            self.state.setdefault("availability", {})[agent_id] = {
                "status": "unavailable",
                "unavailable_until": _iso(until),
                "last_ping": _iso(now),
                "reason": (output or "usage limit").strip()[:160],
            }
            nxt = self._pick_next(agent_id, tier, now, is_available_fn)
            return {"action": "failover" if nxt else "queue", "kind": "limit",
                    "next_agent": nxt, "paused": False, "reason": "usage limit"}

        count = int(fo["agent_failures"].get(agent_id, 0)) + 1
        fo["agent_failures"][agent_id] = count
        paused = False
        if count >= self.pause_after_failures:
            until = now + dt.timedelta(minutes=self.cooldown_minutes)
            fo["paused_until"][agent_id] = _iso(until)
            fo["pause_reason"][agent_id] = "%d failures in a row" % count
            paused = True

        if kind == "transient" and not paused:
            tmap = fo["task_retries"].setdefault(task_name, {})
            tries = int(tmap.get(agent_id, 0))
            if tries < self.max_transient_retries:
                tmap[agent_id] = tries + 1
                return {"action": "retry", "kind": "transient", "next_agent": agent_id,
                        "attempt": tries + 1, "paused": False, "reason": "transient error"}

        nxt = self._pick_next(agent_id, tier, now, is_available_fn)
        return {"action": "failover" if nxt else "queue", "kind": kind,
                "next_agent": nxt, "paused": paused,
                "reason": fo["pause_reason"].get(agent_id) or kind}
