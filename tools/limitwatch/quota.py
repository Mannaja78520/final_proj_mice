"""Read-only, config-driven AI quota readers (user 2026-12-10).

Reads how much quota each AI has left and when it resets from official local
sources named in config/ai_agents.json (`usage` per agent):
- agy_usage: `agy usage --output-format json` (Gemini + Antigravity 3p pool)
- codex_rollout: newest non-null `rate_limits` record in ~/.codex/sessions/**/*.jsonl
- statusline_json: optional official Claude Code statusline JSON (unknown if absent)
- claude_usage: `claude -p /usage` (official CLI, no model call), else the statusline JSON

Never reads, prints, or stores tokens, cookies, or credential files. Never calls
any private web API.
"""
import datetime as dt
import glob as globmod
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .reset_time import ResetClock

UTC = dt.timezone.utc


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
        return local.strftime("%H:%M")
    return local.strftime("%m-%d %H:%M")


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
            tag = "reset passed" if self.is_expired(now) else ("reset %s" % _fmt_reset(self.reset_at, now))
            return "%s %s (%s)" % (self.window, pct, tag)
        return "%s %s" % (self.window, pct)


class AgentQuota:
    def __init__(self, agent_id, status="unknown", buckets=None, extra_pools=None,
                 observed_at=None, source="", error=""):
        self.agent_id = agent_id
        self.status = status
        self.buckets = list(buckets or [])
        self.extra_pools = dict(extra_pools or {})
        self.observed_at = observed_at
        self.source = source
        self.error = error

    def active_buckets(self, now=None):
        if now is None:
            return list(self.buckets)
        return [b for b in self.buckets if not b.is_expired(now)]

    def min_left_percent(self, now=None):
        active = self.active_buckets(now)
        if not active:
            return None
        return min(b.left_percent for b in active)

    def is_low(self, threshold, now=None):
        left = self.min_left_percent(now)
        return left is not None and left < float(threshold)

    def format_summary(self, now, min_left=3):
        if self.status != "ok" or not self.buckets:
            return "quota unknown"
        parts = [b.format(now) for b in self.buckets]
        parts.append(_fmt_age(self.observed_at, now))
        text = ", ".join(parts)
        if self.is_low(min_left, now):
            text += " [LOW <%d%%]" % int(min_left)
        return text

    def format_extra_pools(self, now):
        lines = []
        for name, buckets in self.extra_pools.items():
            if not buckets:
                continue
            parts = [b.format(now) for b in buckets] + [_fmt_age(self.observed_at, now)]
            lines.append("agy:%s | pool | %s" % (name, ", ".join(parts)))
        return lines


class QuotaReader:
    def __init__(self, registry, run_fn=None, home=None, now=None):
        self.registry = registry
        self.run_fn = run_fn or self._default_run
        self.home = str(home) if home is not None else os.path.expanduser("~")
        self.now = now or (lambda: dt.datetime.now(UTC))

    def _default_run(self, argv, timeout):
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, "", str(e)

    def _expand(self, path_str):
        if not path_str:
            return ""
        if path_str.startswith("~"):
            return self.home + path_str[1:]
        return path_str

    def read_all(self, now=None):
        now = now or self.now()
        return {aid: self.read(aid, now) for aid in self.registry.ids()}

    def read(self, agent_id, now=None):
        now = now or self.now()
        spec = self.registry.usage_spec(agent_id)
        if not spec:
            return AgentQuota(agent_id, status="unknown")
        kind = spec.get("kind", "")
        if kind == "agy_usage":
            return self._read_agy(agent_id, spec, now)
        if kind == "codex_rollout":
            return self._read_codex(agent_id, spec, now)
        if kind == "statusline_json":
            return self._read_statusline(agent_id, spec, now)
        if kind == "claude_usage":
            return self._read_claude_usage(agent_id, spec, now)
        return AgentQuota(agent_id, status="unknown")

    def _read_agy(self, agent_id, spec, now):
        argv = list(spec.get("argv") or ["agy", "usage", "--output-format", "json"])
        timeout = int(spec.get("timeout_seconds", 15))
        rc, out, err = self.run_fn(argv, timeout)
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
                          observed_at=now, source="agy usage")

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
                obs = _parse_iso(obj.get("timestamp")) or dt.datetime.fromtimestamp(mtime, tz=UTC)
                return AgentQuota(agent_id, status="ok", buckets=buckets, observed_at=obs, source="codex rollout")
        return AgentQuota(agent_id, status="unknown", source="codex rollout")

    def _codex_buckets(self, rl):
        buckets = []
        for key, label in (("primary", "5h"), ("secondary", "week")):
            part = rl.get(key)
            if not isinstance(part, dict) or part.get("used_percent") is None:
                continue
            left = 100.0 - float(part["used_percent"])
            buckets.append(QuotaBucket(label, left, _parse_epoch(part.get("resets_at"))))
        return buckets

    def _read_claude_usage(self, agent_id, spec, now):
        argv = [self._expand(a) for a in spec.get("argv") or []]
        if argv:
            # The watcher can start without ~/.local/bin on PATH, so a fallback path is configured.
            argv[0] = shutil.which(argv[0]) or self._expand(spec.get("fallback_exe", argv[0]))
            rc, out, _err = self.run_fn(argv, int(spec.get("timeout_seconds", 30)))
            buckets = self._parse_claude_usage(out, now) if rc == 0 else []
            if buckets:
                return AgentQuota(agent_id, status="ok", buckets=buckets, observed_at=now, source="claude /usage")
        return self._read_statusline(agent_id, spec, now)

    def _parse_claude_usage(self, text, now):
        try:
            text = json.loads(text)["result"]
        except (ValueError, KeyError, TypeError):
            return []
        cfg = Path(__file__).resolve().parents[2] / "config" / "ai_watch.json"
        try:
            clock = ResetClock(json.loads(cfg.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            clock = None
        buckets = []
        for head, label in (("Current session", "5h"), (r"Current week \(all models\)", "week")):
            m = re.search(head + r":\s*(\d+(?:\.\d+)?)% used([^\n]*)", str(text))
            if m:
                reset = clock.parse(m.group(2), now) if clock else None
                buckets.append(QuotaBucket(label, 100.0 - float(m.group(1)), reset))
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
        obs = _parse_iso(data.get("timestamp")) or mtime
        return AgentQuota(agent_id, status="ok", buckets=buckets, observed_at=obs, source="statusline")
