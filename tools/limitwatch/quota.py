"""Read-only, config-driven AI quota readers (user 2026-12-10).

Reads how much quota each AI has left and when it resets from official local
sources named in config/ai_agents.json (`usage` per agent):
- agy_usage: `agy usage --output-format json` (Gemini + Antigravity 3p pool)
- codex_rollout: newest non-null `rate_limits` record, with a live app-server probe for recovery
- statusline_json: optional official Claude Code statusline JSON (unknown if absent)
- claude_usage: `claude -p /usage`, answered by Claude Code itself: no model call, no cost

Never reads, prints, or stores tokens, cookies, or credential files. Never calls
any private web API.
"""
# agy's background updater re-runs itself with no console, which opens a visible window (caught 2026-12-18).
__import__("os").environ.setdefault("AGY_CLI_DISABLE_AUTO_UPDATE", "true")
import datetime as dt
import glob as globmod
import json
import os
import re
import subprocess
import threading
from pathlib import Path

from .pinger import _kill_tree, _resolve_exe
from .reset_time import ResetClock

UTC = dt.timezone.utc
_RESET_CLOCK = None


def _reset_clock():
    global _RESET_CLOCK
    if _RESET_CLOCK is None:
        path = Path(__file__).resolve().parents[2] / "config" / "ai_watch.json"
        try:
            cfg = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        _RESET_CLOCK = ResetClock(cfg)
    return _RESET_CLOCK


def _claude_tz(name, fallback):
    if not name:
        return fallback
    tz_name = name.strip()
    if tz_name.upper() in ("ETC/UTC", "ETC/GMT", "Z"):
        tz_name = "UTC"
    m = re.fullmatch(r"(?:UTC|GMT)?([+-]\d{1,2})(?::?(\d{2}))?", tz_name, re.I)
    if m:
        tz_name = "%s:%s" % (m.group(1), m.group(2)) if m.group(2) else m.group(1)
    try:
        return _reset_clock().zone(tz_name, fallback)
    except ValueError:
        return fallback


def _codex_rate_limits(argv, timeout):
    """Read the official app-server account RPC over stdio, without starting a turn."""
    exe = _resolve_exe(argv[0])
    if not exe:
        return None
    try:
        proc = subprocess.Popen([exe, *argv[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, cwd=Path.home(), encoding="utf-8", errors="replace",
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        return None

    def send(msg):
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    timer = threading.Timer(timeout, _kill_tree, args=(proc, False))
    timer.start()
    try:
        send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "mice_ai_watch", "version": "1"}}})
        for line in proc.stdout:
            response = json.loads(line)
            if not isinstance(response, dict):
                continue
            if response.get("id") == 1:
                if "result" not in response:
                    return None
                send({"method": "initialized"})
                send({"id": 2, "method": "account/rateLimits/read"})
            elif response.get("id") == 2:
                return response.get("result")
    except (OSError, ValueError):
        return None
    finally:
        timer.cancel()
        timer.join()
        try:
            proc.stdin.close()
            proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            _kill_tree(proc)
        proc.stdout.close()
    return None


def _parse_iso(value):
    if not value:
        return None
    try:
        t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=UTC)
    except ValueError:
        return None


def _parse_epoch(value):
    if value is None or value == "":
        return None
    try:
        return dt.datetime.fromtimestamp(float(value), tz=UTC)
    except (TypeError, ValueError, OSError):
        return None


def _fmt_reset(reset_at, now):
    if not reset_at:
        return ""
    local = reset_at.astimezone()
    now_local = now.astimezone()
    if local.date() == now_local.date():
        return local.strftime("%H:%M %z")
    return local.strftime("%Y-%m-%d %H:%M %z")


def _fmt_age(observed_at, now):
    if not observed_at:
        return "age ?"
    mins = max(0, int((now - observed_at).total_seconds() // 60))
    if mins < 90:
        return "age %dm" % mins
    if mins < 48 * 60:
        return "age %dh" % (mins // 60)
    return "age %dd" % (mins // 1440)


def _window_label(raw):
    text = str(raw or "").strip().lower()
    if text in ("5h", "five_hour", "primary") or "five hour" in text:
        return "5h"
    if text in ("weekly", "week", "seven_day", "secondary") or "weekly" in text:
        return "week"
    return text or "quota"


CLAUDE_LINE = re.compile(
    r"Current (session|week(?: \([^\r\n)]+\))?):\s*([\d.]+)% used"
    r"(?:[^\r\n]*?\bresets\s+(?:([A-Z][a-z]{2}\s+\d{1,2})(?:,?\s+(\d{4}))?(?:,|\s+at)?\s*)?"
    r"(\d{1,2}(?::\d{2})?\s*[ap]m)(?:\s*\(([^)\r\n]+)\))?)?",
    re.I,
)


def _claude_reset(day, clock, now, year=None, tz_name=None):
    """"Dec 11" (+ optional year/tz) + "3:40pm"; a time without a day is the next one."""
    if not clock:
        return None
    tz = _claude_tz(tz_name, now.astimezone().tzinfo)
    base = now.astimezone(tz)
    clock_clean = re.sub(r"\s+", "", clock).lower()
    try:
        t = dt.datetime.strptime(clock_clean, "%I:%M%p" if ":" in clock_clean else "%I%p")
    except ValueError:
        return None
    if day:
        day_clean = " ".join(day.replace(",", " ").split())
        parts = day_clean.split()
        if not year and len(parts) == 3 and parts[2].isdigit() and len(parts[2]) == 4:
            day_clean, year = " ".join(parts[:2]), parts[2]
        if year:
            try:
                d = dt.datetime.strptime("%s %s" % (year, day_clean), "%Y %b %d")
            except ValueError:
                return None
            return dt.datetime(d.year, d.month, d.day, t.hour, t.minute, 0, tzinfo=tz)
        candidates = []
        for yr in (base.year - 1, base.year, base.year + 1):
            try:
                d = dt.datetime.strptime("%d %s" % (yr, day_clean), "%Y %b %d")
            except ValueError:
                continue
            candidates.append(dt.datetime(d.year, d.month, d.day, t.hour, t.minute, 0, tzinfo=tz))
        if not candidates:
            return None
        for cand in candidates:
            if -dt.timedelta(days=30) <= cand - base <= dt.timedelta(days=180):
                return cand
        return min(candidates, key=lambda c: abs(c - base))
    at = base.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    return at if at > base else at + dt.timedelta(days=1)


class QuotaBucket:
    def __init__(self, window, left_percent, reset_at=None):
        self.window = _window_label(window)
        self.left_percent = max(0.0, min(100.0, float(left_percent)))
        self.reset_at = reset_at

    def is_expired(self, now):
        return self.reset_at is not None and self.reset_at <= now

    def format(self, now):
        pct = "%d%%" % round(self.left_percent)
        if self.reset_at:
            tag = "reset %s%s" % (_fmt_reset(self.reset_at, now), " passed" if self.is_expired(now) else "")
            return "%s %s left (%s)" % (self.window, pct, tag)
        return "%s %s left" % (self.window, pct)


class AgentQuota:
    def __init__(self, agent_id, status="unknown", buckets=None, extra_pools=None,
                 observed_at=None, source="", error="", live=False, complete=True, model_buckets=None,
                 pool=""):
        self.agent_id = agent_id
        self.status = status
        self.buckets = list(buckets or [])
        self.extra_pools = dict(extra_pools or {})
        self.observed_at = observed_at
        self.source = source
        self.error = error
        self.live = live
        self.complete = complete
        self.recovery_buckets = self.buckets + list(model_buckets or [])
        self.pool = pool

    def active_buckets(self, now=None):
        if now is None:
            return list(self.buckets)
        return [b for b in self.buckets if not b.is_expired(now)]

    def min_left_percent(self, now=None):
        if self.status == "blocked":
            return 0.0
        active = self.active_buckets(now)
        if not active:
            return None
        return min(b.left_percent for b in active)

    def is_low(self, threshold, now=None):
        left = self.min_left_percent(now)
        return left is not None and left < float(threshold)

    def _observation(self, now, max_age_minutes):
        parts = [_fmt_age(self.observed_at, now)]
        if self.observed_at:
            parts.append("observed " + self.observed_at.astimezone().strftime("%Y-%m-%d %H:%M %z"))
            age = (now - self.observed_at).total_seconds()
            if age < 0 or age > max_age_minutes * 60:
                parts.append("[STALE]")
        else:
            parts.append("[STALE]")
        parts.append("source " + (self.source or "unknown"))
        return parts

    def format_summary(self, now, min_left=3, max_age_minutes=30):
        if self.status == "blocked":
            return "provider denied usage, " + ", ".join(self._observation(now, max_age_minutes))
        if self.status != "ok" or not self.buckets:
            return "quota unknown, source " + (self.source or "unknown")
        parts = [b.format(now) for b in self.buckets]
        parts.extend(self._observation(now, max_age_minutes))
        text = ", ".join(parts)
        if self.is_low(min_left, now):
            text += " [LOW <%d%%]" % int(min_left)
        return text

    def format_extra_pools(self, now, max_age_minutes=30):
        lines = []
        for name, buckets in self.extra_pools.items():
            if not buckets:
                continue
            parts = [b.format(now) for b in buckets] + self._observation(now, max_age_minutes)
            lines.append("agy:%s | pool | %s" % (name, ", ".join(parts)))
        return lines


def expand_home(path_str, home):
    """Expand a leading '~' against an explicit home directory."""
    if not path_str:
        return ""
    if path_str.startswith("~"):
        return home + path_str[1:]
    return path_str


class QuotaReader:
    def __init__(self, registry, run_fn=None, home=None, now=None, rpc_fn=None, *, watch_state=None):
        self.registry = registry
        self.run_fn = run_fn or self._default_run
        self.home = str(home) if home is not None else os.path.expanduser("~")
        self.now = now or (lambda: dt.datetime.now(UTC))
        self._cache = {}                    # a CLI reading costs seconds: reuse it inside one pass
        self._agy_cache = {}                # agy usage returns every pool at once: cache raw output per argv
        self._rpc_fn = rpc_fn or _codex_rate_limits
        self._codex_live = {}
        self._watch_state = watch_state if watch_state is not None else {}

    def _default_run(self, argv, timeout):
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                               encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, "", str(e)

    def _expand(self, path_str):
        return expand_home(path_str, self.home)

    def read_all(self, now=None):
        now = now or self.now()
        return {aid: self.read(aid, now) for aid in self.registry.ids()}

    def read(self, agent_id, now=None):
        now = now or self.now()
        spec = self.registry.usage_spec(agent_id)
        if not spec:
            return AgentQuota(agent_id, status="unknown")
        kind = spec.get("kind", "")
        if kind == "claude_usage":
            return self._read_claude(agent_id, spec, now)
        if kind == "agy_usage":
            return self._read_agy(agent_id, spec, now)
        if kind == "codex_rollout":
            return self._read_codex_quota(agent_id, spec, now)
        if kind == "statusline_json":
            return self._read_statusline(agent_id, spec, now)
        return AgentQuota(agent_id, status="unknown")

    def _cached_codex_live(self, agent_id, spec, now):
        hit = self._codex_live.get(agent_id)
        if hit and dt.timedelta(0) <= now - hit.observed_at < dt.timedelta(seconds=spec.get("cache_seconds", 45)):
            return hit
        return None

    def read_live(self, agent_id, now=None):
        now = now or self.now()
        spec = self.registry.usage_spec(agent_id) or {}
        if spec.get("kind") == "codex_rollout":
            return self._read_codex_quota(agent_id, spec, now, force_live=True)
        return self.read(agent_id, now)

    def _read_codex_quota(self, agent_id, spec, now, *, force_live=False):
        can_probe = spec.get("live_argv") and self.registry.enabled(agent_id)
        live = self._cached_codex_live(agent_id, spec, now) if can_probe else None
        if can_probe and force_live and live is None:
            live = self._probe_codex(agent_id, spec, now)
        if live and live.status != "unknown":
            return live

        rollout = self._read_codex(agent_id, spec, now)
        observed = rollout.observed_at
        last_recovery = _parse_iso(self._watch_state.get("last_quota_recovery", {}).get(agent_id))
        last_ok = _parse_iso(self._watch_state.get("availability", {}).get(agent_id, {}).get("last_ok"))
        superseded = observed is not None and any(at and observed < at for at in (last_recovery, last_ok))
        max_age = float(self.registry.cfg.get("quota_parallel", {}).get("max_age_minutes", 30)) * 60
        stale = observed is None or not 0 <= (now - observed).total_seconds() <= max_age
        if can_probe and live is None and (superseded or stale or rollout.min_left_percent(now) is None
                                          or rollout.is_low(self.registry.min_left_percent, now)):
            live = self._probe_codex(agent_id, spec, now)
            if live.status != "unknown":
                return live
        # An older rollout cannot overrule a later successful observation, even during an RPC outage.
        return AgentQuota(agent_id, source=rollout.source) if superseded else rollout

    def _probe_codex(self, agent_id, spec, now):
        result = self._rpc_fn(spec["live_argv"], int(spec.get("live_timeout_seconds", 10)))
        status, buckets = "unknown", []
        if isinstance(result, dict):
            if result.get("ordinaryUsageAllowed") is False:
                status = "blocked"
            elif isinstance(result.get("rateLimits"), dict):
                limits = result["rateLimits"]
                for key, label in (("primary", "5h"), ("secondary", "week")):
                    part = limits.get(key)
                    if isinstance(part, dict) and isinstance(part.get("usedPercent"), (int, float)):
                        used = part["usedPercent"]
                        if 0 <= used <= 100:
                            buckets.append(QuotaBucket(label, 100 - used, _parse_epoch(part.get("resetsAt"))))
                if len(buckets) == 2:
                    status = "ok"
        quota = AgentQuota(agent_id, status, buckets, observed_at=now, source="codex app-server", live=True)
        self._codex_live[agent_id] = quota
        return quota

    def _read_claude(self, agent_id, spec, now):
        hit = self._cache.get(agent_id)
        if hit and dt.timedelta(0) <= now - hit.observed_at < dt.timedelta(seconds=spec.get("cache_seconds", 45)):
            return hit
        argv = list(spec.get("argv") or ["claude", "-p", "/usage", "--settings", '{"disableAllHooks": true}'])
        argv[0] = _resolve_exe(argv[0]) or argv[0]
        rc, out, err = self.run_fn(argv, int(spec.get("timeout_seconds", 30)))
        buckets, model_buckets = [], []
        for kind, used, day, year, clock, tz_name in CLAUDE_LINE.findall(out or ""):
            left, reset = 100.0 - float(used), _claude_reset(day, clock, now, year=year, tz_name=tz_name)
            kind_low = kind.lower()
            if kind_low in ("session", "week", "week (all models)"):
                buckets.append(QuotaBucket("5h" if kind_low == "session" else "week", left, reset))
            else:
                model_buckets.append(QuotaBucket(kind, left, reset))
        if rc != 0 or not buckets:
            return AgentQuota(agent_id, status="unknown", source="claude /usage", error=(err or "")[:120])
        self._cache[agent_id] = AgentQuota(agent_id, status="ok", buckets=buckets, observed_at=now,
                                           source="claude /usage", live=True,
                                           complete={b.window for b in buckets} == {"5h", "week"},
                                           model_buckets=model_buckets)
        return self._cache[agent_id]

    def _read_agy(self, agent_id, spec, now):
        argv = list(spec.get("argv") or ["agy", "usage", "--output-format", "json"])
        timeout = int(spec.get("timeout_seconds", 15))
        ttl = dt.timedelta(seconds=spec.get("cache_seconds", 45))
        key = tuple(argv)
        hit = self._agy_cache.get(key)
        if hit and (hit[1] == 0 or hit[0] == now) and dt.timedelta(0) <= now - hit[0] < ttl:
            observed_at, rc, out, err = hit
        else:
            rc, out, err = self.run_fn(argv, timeout)
            observed_at = now
            self._agy_cache[key] = (observed_at, rc, out, err)
        if rc != 0 or not (out or "").strip():
            return AgentQuota(agent_id, status="unknown", source="agy usage", error=(err or "")[:120])
        target_group = spec.get("group", "Gemini Models")
        extra_wanted = set(spec.get("extra_groups") or [])
        buckets, extra = self._parse_agy_json(out, target_group, extra_wanted)
        if not buckets:
            buckets, extra = self._parse_agy_tsv(out, target_group, extra_wanted)
        if not buckets and not extra:
            return AgentQuota(agent_id, status="unknown", source="agy usage")
        return AgentQuota(agent_id, status="ok", buckets=buckets, extra_pools=extra,
                          observed_at=observed_at, source="agy usage", live=True,
                          complete={b.window for b in buckets} == {"5h", "week"},
                          pool=target_group)

    def _parse_agy_json(self, text, target_group, extra_wanted):
        try:
            data = json.loads(text)
        except ValueError:
            return [], {}
        groups = ((data.get("command") or {}).get("data") or {}).get("groups") or data.get("groups") or []
        buckets, extra = [], {}
        for grp in groups:
            name = grp.get("name", "")
            parsed = []
            for b in grp.get("buckets") or []:
                frac = b.get("remaining_fraction")
                if frac is None:
                    continue
                parsed.append(QuotaBucket(
                    b.get("window") or b.get("name"),
                    float(frac) * 100.0,
                    _parse_iso(b.get("reset_time")),
                ))
            if name == target_group:
                buckets = parsed
            elif name in extra_wanted:
                extra[name] = parsed
        return buckets, extra

    def _parse_agy_tsv(self, text, target_group, extra_wanted):
        buckets, extra = [], {}
        for line in text.splitlines():
            parts = [p.strip() for p in line.split("\t")]
            if len(parts) < 3 or not parts[2].endswith("%"):
                continue
            try:
                pct = float(parts[2].rstrip("%"))
            except ValueError:
                continue
            reset = _parse_iso(parts[3]) if len(parts) > 3 and parts[3] else None
            b = QuotaBucket(parts[1], pct, reset)
            if parts[0] == target_group:
                buckets.append(b)
            elif parts[0] in extra_wanted:
                extra.setdefault(parts[0], []).append(b)
        return buckets, extra

    def _read_codex(self, agent_id, spec, now):
        pattern = self._expand(spec.get("glob", "~/.codex/sessions/**/*.jsonl"))
        max_files = int(spec.get("max_files", 20))
        paths = globmod.glob(pattern, recursive=True)
        files = []
        for p in paths:
            try:
                files.append((os.path.getmtime(p), p))
            except OSError:
                continue
        files.sort(reverse=True)
        newest = None
        for mtime, path in files[:max_files]:
            try:
                lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for line in reversed(lines):
                if "rate_limits" not in line:
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else obj
                rl = payload.get("rate_limits") if isinstance(payload, dict) else None
                if not isinstance(rl, dict):
                    continue
                buckets = self._codex_buckets(rl)
                if not buckets:
                    continue
                stamp = _parse_iso(obj.get("timestamp"))
                obs = stamp or dt.datetime.fromtimestamp(mtime, tz=UTC)
                if newest is None or obs > newest.observed_at:
                    newest = AgentQuota(agent_id, status="ok", buckets=buckets, observed_at=obs, source="codex rollout",
                                        complete=stamp is not None and len(buckets) == 2
                                        and rl.get("limit_id") in (None, "codex"))
                break
        return newest or AgentQuota(agent_id, status="unknown", source="codex rollout")

    def _codex_buckets(self, rl):
        buckets = []
        for key, label in (("primary", "5h"), ("secondary", "week")):
            part = rl.get(key)
            if not isinstance(part, dict) or part.get("used_percent") is None:
                continue
            left = 100.0 - float(part["used_percent"])
            buckets.append(QuotaBucket(label, left, _parse_epoch(part.get("resets_at"))))
        return buckets

    def _read_statusline(self, agent_id, spec, now):
        path_str = self._expand(spec.get("path", "~/.claude/statusline.json"))
        path = Path(path_str) if path_str else None
        if not path or not path.is_file():
            return AgentQuota(agent_id, status="unknown", source="statusline")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            mtime = dt.datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        except (OSError, ValueError):
            return AgentQuota(agent_id, status="unknown", source="statusline")
        rl = data.get("rate_limits") if isinstance(data, dict) else None
        if not isinstance(rl, dict):
            return AgentQuota(agent_id, status="unknown", source="statusline")
        buckets = []
        for key, label in (("five_hour", "5h"), ("seven_day", "week")):
            part = rl.get(key)
            if not isinstance(part, dict):
                continue
            if part.get("remaining_percentage") is not None:
                left = float(part["remaining_percentage"])
            elif part.get("used_percentage") is not None:
                left = 100.0 - float(part["used_percentage"])
            else:
                continue
            reset = _parse_epoch(part.get("resets_at")) or _parse_iso(part.get("resets_at"))
            buckets.append(QuotaBucket(label, left, reset))
        if not buckets:
            return AgentQuota(agent_id, status="unknown", source="statusline")
        stamp = _parse_iso(data.get("timestamp"))
        return AgentQuota(agent_id, status="ok", buckets=buckets, observed_at=stamp or mtime, source="statusline",
                          complete=stamp is not None and {b.window for b in buckets} == {"5h", "week"})
