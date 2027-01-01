"""Config-driven AI agent registry (config/ai_agents.json, user 2026-12-02).

One data source for agent ids, vendors, CLIs, work/cheap models, ping commands,
dispatch commands and same-conversation status queries. Adding a new AI is one
entry in config/ai_agents.json; no code edit.
"""
import json
import re
import sys
from pathlib import Path

from . import model_choice

TIERS = Path(__file__).resolve().parents[2] / "config" / "ai_model_tiers.json"
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


def managed_provider_enabled(repo, provider):
    """Direct wrappers honor the same local controls as the dispatcher."""
    from .worktrees import main_worktree
    root = Path(repo)
    registry = AgentRegistry.load(root / "config" / "ai_agents.json",
                                  main_worktree(root) / "_out" / "ai_watch" / "provider_disabled")
    return registry.enabled(provider)


class AgentRegistry:
    def __init__(self, cfg, model_tiers=None, control_dir=None, picks=None):
        self.cfg = cfg or {}
        # repo whose per-PC model picks apply; None = config ids only. Read on each use: the watcher runs for days.
        self.picks = picks
        self.control_dir = Path(control_dir) if control_dir is not None else None
        if model_tiers is None:
            model_tiers = json.loads(TIERS.read_text(encoding="utf-8"))
        self.model_tiers = model_tiers
        self.agents = {k: v for k, v in self.cfg.get("agents", {}).items() if not k.startswith("_")}
        self._limit_re = {
            aid: [re.compile(p) for p in a.get("limit_patterns", [])]
            for aid, a in self.agents.items()
        }

    @classmethod
    def load(cls, path, control_dir=None):
        path = Path(path)
        tiers = path.with_name("ai_model_tiers.json")
        return cls(json.loads(path.read_text(encoding="utf-8")),
                   json.loads(tiers.read_text(encoding="utf-8")) if tiers.is_file() else None, control_dir,
                   picks=path.resolve().parents[1])

    def enabled(self, agent_id):
        aid = self.resolve(agent_id)
        if not aid:
            return False
        if self.control_dir is None:
            return True
        if (self.control_dir / aid).exists():
            return False
        vendor = (self.agents[aid].get("vendor") or "").strip().lower()
        parent = self.resolve(vendor) if vendor else None
        if parent and parent != aid and (self.control_dir / parent).exists():
            return False
        return True

    def set_enabled(self, agent_id, enabled):
        aid = self.resolve(agent_id)
        if aid is None or self.control_dir is None:
            raise ValueError("unknown agent or missing provider control directory")
        self.control_dir.mkdir(parents=True, exist_ok=True)
        flag = self.control_dir / aid
        if enabled:
            flag.unlink(missing_ok=True)
        else:
            flag.touch()

    def ids(self):
        return list(self.agents.keys())

    def get(self, agent_id):
        return self.agents.get(agent_id)

    def resolve(self, owner_or_id):
        """Map an Owner string ('codex:123', 'gemini', 'agy') to a canonical agent id."""
        if not owner_or_id:
            return None
        head = owner_or_id.split(":", 1)[0].strip().lower()
        if head in self.agents:
            return head
        order = self.fallback_candidates()
        ordered = order + [a for a in self.agents if a not in order]
        primary = [a for a in ordered if "_" not in a] + [a for a in ordered if "_" in a]
        for aid in primary:
            if head == self.agents[aid].get("vendor", "").lower():
                return aid
        for aid in primary:
            if head == self.agents[aid].get("cli", "").lower():
                return aid
        for aid in primary:
            if head.startswith(aid + "_"):
                return aid
        return None

    def fallback_candidates(self, exclude=()):
        skip = set(exclude)
        order = self.cfg.get("fallback_order") or list(self.agents.keys())
        return [aid for aid in order if aid in self.agents and aid not in skip]

    def takes(self, agent_id, role="", written_by=""):
        """False when this agent is kept for a few roles (`auto_roles`) and the task has none of them,
        or when a reviewer task would go to the same vendor that wrote the work (`Written-by:`)."""
        role = (role or "").strip().lower()
        allowed = (self.agents.get(agent_id) or {}).get("auto_roles")
        if allowed is not None and role not in allowed:
            return False
        return not (role == "reviewer" and self.same_vendor(agent_id, written_by))

    def same_vendor(self, a, b):
        """True when two owners/ids resolve to agents of one vendor: a review by them is not independent
        (review-routing-1213: two models of one family tend to be wrong in the same way)."""
        ra, rb = self.resolve(a), self.resolve(b)
        if not ra or not rb:
            return False
        va = (self.agents[ra].get("vendor") or ra).lower()
        return va == (self.agents[rb].get("vendor") or rb).lower()

    def prefer_order(self, tier=None, exclude=()):
        """Preferred AI order for a tier (config `tier_prefer`), falling back to `fallback_order`."""
        skip = set(exclude)
        preferred = list((self.cfg.get("tier_prefer") or {}).get(tier or "", []))
        rest = self.fallback_candidates(exclude=skip)
        out = []
        for aid in preferred + rest:
            if aid in self.agents and aid not in skip and aid not in out:
                out.append(aid)
        return out

    def usage_spec(self, agent_id):
        spec = self.agents.get(agent_id) or {}
        return spec.get("usage") or {}

    @property
    def min_left_percent(self):
        return float(self.cfg.get("min_left_percent", 3))

    @property
    def reassign_max_age_hours(self):
        return float(self.cfg.get("reassign_max_age_hours", 6))

    @property
    def failover_cfg(self):
        return dict(self.cfg.get("failover") or {})

    def is_limit(self, agent_id, text):
        return any(p.search(text or "") for p in self._limit_re.get(agent_id, []))

    def prompt(self, key, **values):
        tpl = self.cfg.get("prompts", {}).get(key, "")
        return PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), m.group(0))), tpl)

    def format_argv(self, agent_id, section, **values):
        spec = self.agents[agent_id]
        models = spec.get("models", {})
        fill = {
            "python": sys.executable,
            "work_model": models.get("work", ""),
            "cheap_model": models.get("cheap", ""),
            "cli": spec.get("cli", ""),
            # the wrappers run from this code, not from the task branch: an old branch's copy broke every send
            "tools": Path(__file__).resolve().parent.parent.as_posix(),
        }
        fill.update(values)
        if "tier_model" not in fill:
            fill["tier_model"] = self.tier_model(agent_id, fill.get("tier", ""))
        if "tier_effort" not in fill:
            fill["tier_effort"] = self.tier_effort(agent_id, fill.get("tier", ""))
        raw = spec.get(section, {}).get("argv", [])
        return self._pick(agent_id, [PLACEHOLDER.sub(lambda m: str(fill.get(m.group(1), m.group(0))), part)
                                     for part in raw])

    @property
    def ping_interval(self):
        return int(self.cfg.get("ping_interval_seconds", 1800))

    @property
    def unavailable_recheck(self):
        """Longest wait between pings while a later reset is known (a limit can lift early)."""
        return int(self.cfg.get("unavailable_recheck_seconds", 21600))

    @property
    def ping_timeout(self):
        return int(self.cfg.get("ping_timeout_seconds", 30))

    @property
    def ping_log(self):
        return self.cfg.get("ping_log", ".local/ai_watch/ping.log")

    @property
    def unknown_retry_minutes(self):
        return int(self.cfg.get("unknown_reset_retry_minutes", 30))

    @property
    def auto_dispatch(self):
        return bool(self.cfg.get("auto_dispatch", True))

    @property
    def tiers(self):
        return tuple(self.cfg.get("tiers", ("simple", "hard")))

    @property
    def default_tier(self):
        return self.cfg.get("default_tier", "simple")

    def max_parallel(self, agent_id):
        spec = self.agents.get(agent_id) or {}
        return int(spec.get("max_parallel", self.cfg.get("max_parallel", 3)))

    def tier_weight(self, tier):
        """Relative estimate, not a measured token count; unknown tiers cost the most."""
        weights = self.cfg.get("quota_parallel", {}).get("tier_weights", {"simple": 1, "normal": 2, "hard": 3})
        values = [max(1, int(value)) for value in weights.values()] or [3]
        return max(1, int(weights[tier])) if tier in weights else max(values)

    def quota_parallel(self, agent_id, quota, now):
        """Conservative per-provider capacity; stale or unavailable data permits one session."""
        limit = max(0, self.max_parallel(agent_id))
        policy = self.cfg.get("quota_parallel", {})
        unknown = max(0, int(policy.get("unknown", 1)))
        if not quota or quota.status != "ok" or not quota.observed_at:
            return min(limit, unknown)
        try:
            age = (now - quota.observed_at).total_seconds()
            left = quota.min_left_percent(now)
        except (TypeError, ValueError, OverflowError):
            return min(limit, unknown)
        if age < 0 or age > float(policy.get("max_age_minutes", 30)) * 60 or left is None:
            return min(limit, unknown)
        for tier in policy.get("bands", []):
            if left < float(tier["below_percent"]):
                return min(limit, max(0, int(tier["max_parallel"])))
        return limit

    def resolve_tier(self, agent_id, tier):
        """Configured requested model and effort; wrappers share ai_model_tiers.json."""
        spec = self.agents.get(agent_id) or {}
        provider = self.model_tiers.get(agent_id) or {}
        if provider:
            model = (provider.get("tiers") or {}).get(tier) or {}
            return self._pick(agent_id, model.get("model")), model.get("effort")
        return (self._pick(agent_id, (spec.get("tier_models") or {}).get(tier)),
                (spec.get("tier_efforts") or {}).get(tier))

    def tier_model(self, agent_id, tier):
        model, _ = self.resolve_tier(agent_id, tier)
        return model or self._pick(agent_id, (self.agents.get(agent_id) or {}).get("models", {}).get("work", ""))

    def _pick(self, agent_id, node):
        return model_choice.apply(agent_id, node, self.picks) if self.picks else node

    def tier_effort(self, agent_id, tier):
        _, effort = self.resolve_tier(agent_id, tier)
        return effort or ""

    def launch_effort(self, agent_id, tier, failed_before):
        """Effort of a managed worker start (user 2027-01-01): the first implementation try uses the agent's
        `first_try_efforts`; once any try of the task failed, the tier's own effort. Planners and advisors keep it."""
        first = ((self.agents.get(agent_id) or {}).get("first_try_efforts") or {}).get(tier)
        effort = self.tier_effort(agent_id, tier)
        return first if first and effort and not failed_before else effort

    @property
    def fresh_resume(self):
        return bool(self.cfg.get("fresh_resume", True))

    @property
    def unclear_heartbeat_minutes(self):
        return int(self.cfg.get("unclear_heartbeat_minutes", 20))

    @property
    def unclear_cooldown_minutes(self):
        return int(self.cfg.get("unclear_cooldown_minutes", 15))

    @property
    def lease_minutes(self):
        return int(self.cfg.get("lease_minutes", 45))
