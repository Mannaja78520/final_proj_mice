"""Calibrate quota percent to tokens per AI from logs and live snapshots (user 2026-12-11).

Plain Python, no AI calls and no extra quota:
- Codex: fits tokens per 1% directly from ~/.codex/sessions/**/*.jsonl (`total_token_usage` + `rate_limits`).
- Claude & Gemini: sums tokens from local transcripts and logs live percent snapshots alongside them
  so slopes can be fitted as quota percent moves.
Live fits and snapshots are stored in the gitignored state_path from config/ai_calibration.default.json.
"""
import datetime as dt
import glob as globmod
import json
import logging
import math
import os
from pathlib import Path

UTC = dt.timezone.utc
GEMINI_BASIS = "gemini-pool-v1"
CLAUDE_BASIS = "claude-dedupe-guard-v1"
DEFAULT_CFG_PATH = Path("config") / "ai_calibration.default.json"
DEFAULT_PROMOS_PATH = Path("config") / "ai_promos.json"
LOG = logging.getLogger("limitwatch.calibration")


def _parse_ts(value):
    """Parse timezone-aware ISO-8601 or MICE stamp ('YYYY-MM-DD HH:MM +0700'); None if invalid/naive."""
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    try:
        t = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
        if t.tzinfo is not None:
            return t
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M %z", "%Y-%m-%d %H:%M:%S %z"):
        try:
            return dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _convert_fit(fit, ratio, basis, note):
    out = dict(fit)
    for key in ("tokens_per_percent", "p25", "p75"):
        if out.get(key) is not None:
            out[key] = round(float(out[key]) * ratio)
    base = out.get("source") or "fit"
    out["source"] = "%s, %s" % (base, note)
    out["basis"] = basis
    return out


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return float(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac)


def _summarize(slopes, source, updated_at):
    if not slopes:
        return None
    vals = sorted(float(x) for x in slopes)
    return {
        "tokens_per_percent": round(_percentile(vals, 0.5)),
        "p25": round(_percentile(vals, 0.25)),
        "p75": round(_percentile(vals, 0.75)),
        "n": len(vals),
        "source": source,
        "updated_at": updated_at,
    }


def _fmt_m(tokens):
    if tokens is None:
        return "?"
    m = float(tokens) / 1_000_000.0
    if m >= 10.0:
        return "%.1fM" % m
    return "%.2fM" % m


class QuotaCalibrator:
    """Collects token/percent pairs and fits tokens-per-1% with error range per AI."""

    def __init__(self, repo_root, cfg=None, home=None, now=None, promos_path=None, log_fn=None):
        self.repo_root = Path(repo_root)
        self.cfg = cfg if cfg is not None else self._load_cfg()
        self.home = str(home) if home is not None else os.path.expanduser("~")
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.state_path = self.repo_root / self.cfg.get("state_path", ".local/ai_watch/calibration.json")
        self.promos_path = Path(promos_path) if promos_path is not None else (self.repo_root / DEFAULT_PROMOS_PATH)
        self._log_fn = log_fn or LOG.warning
        self._warned = set()

    def _warn_once(self, key, message):
        if key not in self._warned:
            self._warned.add(key)
            self._log_fn(message)

    def load_promos(self, now=None):
        """Load valid promo entries; log one line per malformed or expired entry, never crash.

        Valid expired entries stay in the returned list so historical snapshots inside an ended
        offer are never reclassified as normal on refit; `_promo_at(..., now)` ignores them for now.
        """
        path = self.promos_path
        if not path.is_file():
            return []
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self._warn_once(("file", str(path)), "ignoring malformed promos file %s: %s" % (path, exc))
            return []
        if isinstance(raw, list):
            items = raw
        elif isinstance(raw, dict) and isinstance(raw.get("promos"), list):
            items = raw["promos"]
        else:
            self._warn_once(("shape", str(path)), "ignoring malformed promos file %s: expected list or {promos: [...]}" % path)
            return []
        at = now if now is not None else self.now()
        valid = []
        for idx, entry in enumerate(items):
            if not isinstance(entry, dict):
                self._warn_once(("bad", str(path), idx), "ignoring malformed promo #%d in %s: not an object" % (idx, path))
                continue
            agent = entry.get("agent")
            start = _parse_ts(entry.get("from"))
            end = _parse_ts(entry.get("until"))
            factor = entry.get("factor")
            windows = entry.get("windows")
            bad_win = windows is not None and (
                not isinstance(windows, list) or not windows or not all(isinstance(w, str) and w.strip() for w in windows)
            )
            bad_factor = isinstance(factor, bool) or not isinstance(factor, (int, float)) or not math.isfinite(factor) or factor <= 0
            if not isinstance(agent, str) or not agent.strip() or not start or not end or end <= start or bad_factor or bad_win:
                self._warn_once(("bad", str(path), idx), "ignoring malformed promo #%d in %s" % (idx, path))
                continue
            parsed = {
                "agent": agent.strip().lower(),
                "windows": [w.strip().lower() for w in windows] if windows is not None else None,
                "from": start,
                "until": end,
                "factor": float(factor),
                "source": str(entry.get("source") or ""),
                "checked": str(entry.get("checked") or ""),
            }
            if at is not None and end <= at:
                self._warn_once(
                    ("expired", str(path), parsed["agent"], entry.get("until")),
                    "promo for %s ended %s (ignored for current estimates)" % (parsed["agent"], entry.get("until")),
                )
            valid.append(parsed)
        return valid

    @staticmethod
    def _promo_at(promos, agent_id, window, ts):
        if not promos or not agent_id or ts is None:
            return None
        aid = str(agent_id).strip().lower()
        win = str(window or "").strip().lower()
        for p in promos:
            if p["agent"] != aid:
                continue
            if p["windows"] is not None and win not in p["windows"]:
                continue
            if p["from"] <= ts < p["until"]:
                return p
        return None

    def _load_cfg(self):
        p = self.repo_root / DEFAULT_CFG_PATH
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"state_path": ".local/ai_watch/calibration.json", "min_delta_percent": 0.5,
                    "snapshot_max_points": 200, "sources": {}, "defaults": {}}

    def _expand(self, path_str):
        from .quota import expand_home
        return expand_home(path_str, self.home)

    def load_state(self):
        try:
            st = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        for k, v in (("fits", {}), ("fits_by_kind", {}), ("tokens", {}), ("snapshots", {}),
                     ("file_cache", {}), ("observations", {})):
            st.setdefault(k, v)
        # Dispatch reads state before the watcher collects. Never expose a mixed-pool fit.
        if st.get("gemini_basis") != GEMINI_BASIS:
            for key in ("tokens", "snapshots", "fits", "fits_by_kind"):
                st[key].pop("gemini", None)
            st["gemini_basis"] = GEMINI_BASIS
        # Drop pre-dedupe/pre-guard Claude fits and unverified snapshots before dispatch reads them.
        if st.get("claude_basis") != CLAUDE_BASIS:
            for key in ("tokens", "snapshots", "fits", "fits_by_kind"):
                st[key].pop("claude", None)
            st["claude_basis"] = CLAUDE_BASIS
        return st

    def save_state(self, state):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            json.dump(state, f, indent=1)
        os.replace(tmp, self.state_path)

    def _recent_files(self, spec):
        pattern = self._expand(spec.get("glob", ""))
        if not pattern:
            return []
        max_files = int(spec.get("max_files", 50))
        files = []
        for p in globmod.glob(pattern, recursive=True):
            try:
                st = os.stat(p)
                files.append((st.st_mtime, st.st_size, p))
            except OSError:
                continue
        files.sort(reverse=True)
        return files[:max_files]

    def _collect_codex(self, spec, min_dp, now_iso, promos=None):
        slopes_by_win = {"5h": {"normal": [], "promo": {}}, "week": {"normal": [], "promo": {}}}
        last_promo_factor = {}
        total_tokens = 0
        for _mtime, _size, path in self._recent_files(spec):
            prev = {"5h": None, "week": None}
            file_max = 0
            try:
                lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for line in lines:
                if "token_count" not in line or "rate_limits" not in line:
                    continue
                try:
                    obj = json.loads(line)
                    pl = obj.get("payload") or {}
                except ValueError:
                    continue
                rl = pl.get("rate_limits") or {}
                if rl.get("limit_id") not in (None, "codex"):
                    continue
                tu = (pl.get("info") or {}).get("total_token_usage") or {}
                tok = tu.get("total_tokens")
                if tok is None:
                    continue
                tok = int(tok)
                if tok > file_max:
                    file_max = tok
                ts = _parse_ts(obj.get("timestamp"))
                for key, win in (("primary", "5h"), ("secondary", "week")):
                    part = rl.get(key)
                    if not isinstance(part, dict) or part.get("used_percent") is None:
                        continue
                    used = float(part["used_percent"])
                    resets_at = part.get("resets_at")
                    p = self._promo_at(promos, "codex", win, ts)
                    factor = p["factor"] if p else 1.0
                    last = prev[win]
                    if last is not None and last[0] == resets_at and last[3] == factor:
                        dp = used - last[1]
                        dtok = tok - last[2]
                        if dp >= min_dp and dtok > 0:
                            if factor == 1.0:
                                slopes_by_win[win]["normal"].append(dtok / dp)
                            else:
                                slopes_by_win[win]["promo"].setdefault(factor, []).append(dtok / dp)
                                last_promo_factor[win] = factor
                            prev[win] = (resets_at, used, tok, factor)
                    else:
                        prev[win] = (resets_at, used, tok, factor)
            total_tokens += file_max
        by_kind = {}
        for win, groups in slopes_by_win.items():
            entry = {}
            s_norm = _summarize(groups["normal"], "logs", now_iso)
            if s_norm:
                entry["normal"] = s_norm
            pf = last_promo_factor.get(win)
            if pf is not None:
                s_promo = _summarize(groups["promo"].get(pf) or [], "logs", now_iso)
                if s_promo:
                    s_promo["factor"] = pf
                    entry["promo"] = s_promo
            if entry:
                by_kind[win] = entry
        return total_tokens, by_kind

    def _sum_file_tokens(self, kind, path, mtime, size, cache, prefix=None, basis=None):
        hit = cache.get(path)
        if basis and hit and hit.get("basis") != basis:
            hit = None
        if hit and hit.get("mtime") == mtime and hit.get("size") == size:
            return int(hit.get("tokens", 0))
        total = 0
        seen_ids = set()
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if kind == "claude_transcript":
                        if "usage" not in line:
                            continue
                        try:
                            msg = json.loads(line).get("message") or {}
                            u = msg.get("usage")
                        except ValueError:
                            continue
                        # Claude Code also drives the model on this PC; that one uses no Claude quota.
                        if isinstance(u, dict) and str(msg.get("model")).startswith("claude"):
                            mid = msg.get("id")
                            if mid:
                                if mid in seen_ids:
                                    continue
                                seen_ids.add(mid)
                            total += int(u.get("input_tokens") or 0)
                            total += int(u.get("cache_creation_input_tokens") or 0)
                            total += int(u.get("cache_read_input_tokens") or 0)
                            total += int(u.get("output_tokens") or 0)
                    elif kind == "gemini_transcript":
                        if "_tokens" not in line:
                            continue
                        try:
                            d = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(d, dict) or not str(d.get("model") or "").startswith(prefix):
                            continue
                        total += int(d.get("input_tokens") or 0)
                        total += int(d.get("cache_read_tokens") or 0)
                        total += int(d.get("output_tokens") or 0)
        except OSError:
            return 0
        cache[path] = {"mtime": mtime, "size": size, "tokens": total}
        if basis:
            cache[path]["basis"] = basis
        return total

    def _collect_transcripts(self, spec, cache):
        kind = spec.get("kind", "")
        prefix = None
        basis = None
        if kind == "gemini_transcript":
            # Use the same allowlist as model discovery. AGY stores several pools together.
            registry = self.repo_root / "config" / "ai_agents.json"
            try:
                agents = json.loads(registry.read_text(encoding="utf-8"))["agents"]
                prefix = agents["gemini"]["discover"]["prefix"]
            except (OSError, ValueError, KeyError, TypeError):
                return None
            if not isinstance(prefix, str) or not prefix:
                return None
            basis = GEMINI_BASIS
        elif kind == "claude_transcript":
            basis = CLAUDE_BASIS
        total = 0
        for mtime, size, path in self._recent_files(spec):
            total += self._sum_file_tokens(kind, path, mtime, size, cache, prefix, basis=basis)
        if basis:
            # Cap file reads, not the counter. Keep evicted files' last totals exactly once.
            return sum(v["tokens"] for v in cache.values() if v.get("basis") == basis)
        return total

    def _agent_meta(self, agent_id, spec=None, quota=None):
        provider = (spec or {}).get("provider") or ""
        pool = (getattr(quota, "pool", "") if quota is not None else "") or (spec or {}).get("pool") or ""
        registry = self.repo_root / "config" / "ai_agents.json"
        try:
            entry = (json.loads(registry.read_text(encoding="utf-8")).get("agents") or {}).get(agent_id) or {}
            provider = provider or str(entry.get("cli") or entry.get("vendor") or "")
            pool = pool or str((entry.get("usage") or {}).get("group") or "")
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        return provider or agent_id, pool

    def _record_observation(self, state, agent_id, spec, quota, now_iso):
        if not quota or quota.status != "ok" or not quota.buckets:
            return
        if quota.agent_id != agent_id:
            return
        provider, pool = self._agent_meta(agent_id, spec, quota)
        buckets = {}
        for b in quota.buckets:
            left = round(float(b.left_percent), 4)
            used = round(100.0 - float(b.left_percent), 4)
            resets = b.reset_at.isoformat() if b.reset_at else None
            buckets[b.window] = {"left_percent": left, "used_percent": used, "resets_at": resets}
        obs_map = state.setdefault("observations", {})
        last = obs_map.get(agent_id)
        observed = quota.observed_at
        obs_iso = observed.isoformat() if observed else None
        if last and last.get("pool") == pool:
            prev_observed = _parse_ts(last.get("observed_at"))
            if observed and prev_observed and observed <= prev_observed:
                return  # repeated/stale cached pool reading
            if observed is None and last.get("buckets") == buckets:
                return  # unchanged reading with no source observation timestamp
        row = {
            "ts": now_iso,
            "ai": agent_id,
            "provider": provider,
            "pool": pool,
            "source": quota.source or "",
            "observed_at": obs_iso,
            "observation_only": True,
            "buckets": buckets,
        }
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_path.with_name("quota_history.jsonl"), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")
        obs_map[agent_id] = {
            "ts": now_iso,
            "observed_at": obs_iso,
            "provider": provider,
            "pool": pool,
            "buckets": buckets,
            "count": int((last or {}).get("count") or 0) + 1,
        }

    def _record_snapshot(self, state, agent_id, tokens, quota, now_iso):
        if not quota or quota.status != "ok" or not quota.buckets:
            return
        if quota.agent_id != agent_id:
            return
        buckets = {}
        for b in quota.buckets:
            used = round(100.0 - float(b.left_percent), 4)
            resets = b.reset_at.isoformat() if b.reset_at else None
            buckets[b.window] = {"used_percent": used, "resets_at": resets}
        snaps = state["snapshots"].setdefault(agent_id, [])
        if snaps and snaps[-1].get("tokens") == tokens and snaps[-1].get("buckets") == buckets:
            return
        snap = {"ts": now_iso, "tokens": tokens, "buckets": buckets}
        if agent_id == "claude":
            snap["basis"] = CLAUDE_BASIS
        if agent_id == "gemini":
            observed = quota.observed_at
            previous = _parse_ts(snaps[-1].get("observed_at")) if snaps else None
            if observed and previous and observed <= previous:
                return  # same cached AGY reading, possibly paired with a newer transcript
            snap.update(basis=GEMINI_BASIS, observed_at=observed.isoformat() if observed else None)
        snaps.append(snap)
        # The snapshot list is capped for the fit; this history is append-only so past use can be read back.
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_path.with_name("quota_history.jsonl"), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(dict(snap, ai=agent_id)) + "\n")
        cap = int(self.cfg.get("snapshot_max_points", 200))
        if len(snaps) > cap:
            del snaps[:-cap]

    def _fit_snapshots(self, snaps, min_dp, now_iso, agent_id=None, promos=None):
        slopes_by_win = {}
        last_promo_factor = {}
        prev = {}
        previous_tokens = None
        for snap in snaps:
            tok = int(snap.get("tokens") or 0)
            # Compare adjacent scans, even below min_dp and when a window is absent.
            if previous_tokens is not None and tok < previous_tokens:
                prev.clear()
            previous_tokens = tok
            ts = _parse_ts(snap.get("ts"))
            for win, info in (snap.get("buckets") or {}).items():
                used = float(info.get("used_percent") or 0.0)
                resets = info.get("resets_at")
                if agent_id == "claude" and not resets:
                    prev.pop(win, None)
                    continue
                p = self._promo_at(promos, agent_id, win, ts) if agent_id else None
                factor = p["factor"] if p else 1.0
                last = prev.get(win)
                if last is not None and last[0] == resets and last[3] == factor:
                    dp = used - last[1]
                    dtok = tok - last[2]
                    if dp >= min_dp and dtok > 0:
                        bucket = slopes_by_win.setdefault(win, {"normal": [], "promo": {}})
                        if factor == 1.0:
                            bucket["normal"].append(dtok / dp)
                        else:
                            bucket["promo"].setdefault(factor, []).append(dtok / dp)
                            last_promo_factor[win] = factor
                        prev[win] = (resets, used, tok, factor)
                else:
                    prev[win] = (resets, used, tok, factor)
        by_kind = {}
        for win, groups in slopes_by_win.items():
            entry = {}
            s_norm = _summarize(groups["normal"], "snapshots", now_iso)
            if s_norm:
                entry["normal"] = s_norm
            pf = last_promo_factor.get(win)
            if pf is not None:
                s_promo = _summarize(groups["promo"].get(pf) or [], "snapshots", now_iso)
                if s_promo:
                    s_promo["factor"] = pf
                    entry["promo"] = s_promo
            if entry:
                by_kind[win] = entry
        return by_kind

    def tokens_per_percent(self, agent_id, windows=("5h", "week")):
        """{window: tokens that 1% of this AI's quota holds now}; a window with no estimate is left out."""
        state, at = self.load_state(), self.now()
        promos = self.load_promos(at)
        fits = {w: self._resolve_fit(agent_id, w, state, at, promos) for w in windows}
        return {w: f["tokens_per_percent"] for w, f in fits.items() if f and f.get("tokens_per_percent")}

    def _resolve_fit(self, agent_id, window, state, at, promos):
        by_kind = (state.get("fits_by_kind") or {}).get(agent_id, {}).get(window) or {}
        if not by_kind:
            legacy = (state.get("fits") or {}).get(agent_id, {}).get(window)
            if legacy and legacy.get("tokens_per_percent"):
                by_kind = {"normal": legacy}
        if agent_id == "gemini" and state.get("gemini_basis") != GEMINI_BASIS:
            by_kind = {}
        active = self._promo_at(promos, agent_id, window, at)
        min_samples = int(self.cfg.get("min_promo_samples", 3))
        default = (self.cfg.get("defaults") or {}).get(agent_id, {}).get(window)

        if active is not None:
            factor = active["factor"]
            same = by_kind.get("promo")
            other = by_kind.get("normal")
            same_n = int((same or {}).get("n") or 0)
            other_n = int((other or {}).get("n") or 0)
            if same and same_n >= min_samples:
                sf = float(same.get("factor") or factor)
                if sf == factor:
                    out = dict(same)
                    out["source"] = "%s, promo" % (out.get("source") or "fit")
                    out["basis"] = "promo"
                    return out
                return _convert_fit(same, sf / factor, "converted_from_promo", "promo x%.2g" % (sf / factor))
            if other and (not same or (same_n < min_samples and other_n > same_n)):
                return _convert_fit(other, 1.0 / factor, "converted_from_normal",
                                    "promo from normal x%.2g" % (1.0 / factor))
            if same:
                sf = float(same.get("factor") or factor)
                if sf == factor:
                    out = dict(same)
                    out["source"] = "%s, promo" % (out.get("source") or "fit")
                    out["basis"] = "promo"
                    return out
                return _convert_fit(same, sf / factor, "converted_from_promo", "promo x%.2g" % (sf / factor))
            if default and default.get("tokens_per_percent"):
                return _convert_fit(default, 1.0 / factor, "converted_from_default",
                                    "promo from default x%.2g" % (1.0 / factor))
            return None

        same = by_kind.get("normal")
        other = by_kind.get("promo")
        same_n = int((same or {}).get("n") or 0)
        other_n = int((other or {}).get("n") or 0)
        if same and (same_n >= min_samples or not other or other_n <= same_n):
            out = dict(same)
            out["basis"] = "normal"
            return out
        if other:
            pf = float(other.get("factor") or 1.0)
            return _convert_fit(other, pf, "converted_from_promo", "normal from promo x%.2g" % pf)
        if default and default.get("tokens_per_percent"):
            out = dict(default)
            out["basis"] = "default"
            return out
        return None

    def collect(self, quota_map=None):
        """Scan local logs, record live quota snapshots if provided, and save calibration state."""
        state = self.load_state()
        now_dt = self.now()
        now_iso = now_dt.astimezone(UTC).isoformat()
        min_dp = float(self.cfg.get("min_delta_percent", 0.5))
        promos = self.load_promos(now_dt)
        sources = self.cfg.get("sources") or {}
        for aid, spec in sources.items():
            kind = spec.get("kind", "")
            by_kind = None
            if kind == "codex_rollout":
                tok, by_kind = self._collect_codex(spec, min_dp, now_iso, promos=promos)
                state["tokens"][aid] = tok
            elif kind == "quota_observation":
                self._record_observation(state, aid, spec, (quota_map or {}).get(aid), now_iso)
                continue
            elif kind in ("claude_transcript", "gemini_transcript"):
                tok = self._collect_transcripts(spec, state["file_cache"])
                if tok is None:
                    continue
                state["tokens"][aid] = tok
                q = (quota_map or {}).get(aid)
                self._record_snapshot(state, aid, tok, q, now_iso)
                by_kind = self._fit_snapshots(state["snapshots"].get(aid) or [], min_dp, now_iso,
                                              agent_id=aid, promos=promos)
                if aid == "claude" and not by_kind:
                    state["fits_by_kind"].pop(aid, None)
                    state["fits"].pop(aid, None)
            if by_kind:
                state["fits_by_kind"][aid] = by_kind
                resolved = {}
                for win in by_kind:
                    fit = self._resolve_fit(aid, win, state, now_dt, promos)
                    if fit:
                        resolved[win] = fit
                if resolved:
                    state["fits"][aid] = resolved
        state["updated_at"] = now_iso
        self.save_state(state)
        return state

    def estimate(self, agent_id, window, state=None, now=None):
        st = state if state is not None else self.load_state()
        at = now if now is not None else self.now()
        promos = self.load_promos(at)
        return self._resolve_fit(agent_id, window, st, at, promos)

    def format_line(self, agent_id, state=None, now=None):
        st = state if state is not None else self.load_state()
        at = now if now is not None else self.now()
        promos = self.load_promos(at)
        windows = set(((self.cfg.get("defaults") or {}).get(agent_id) or {}).keys())
        windows.update(((st.get("fits") or {}).get(agent_id) or {}).keys())
        windows.update(((st.get("fits_by_kind") or {}).get(agent_id) or {}).keys())
        parts = []
        for win in sorted(windows):
            f = self._resolve_fit(agent_id, win, st, at, promos)
            if not f or not f.get("tokens_per_percent"):
                continue
            med = _fmt_m(f["tokens_per_percent"])
            lo = _fmt_m(f.get("p25"))
            hi = _fmt_m(f.get("p75"))
            n = int(f.get("n") or 0)
            src = f.get("source") or "default"
            if n > 0:
                parts.append("%s %s/1%% (%s..%s, n=%d, %s)" % (win, med, lo, hi, n, src))
            else:
                parts.append("%s %s/1%% (%s..%s, %s)" % (win, med, lo, hi, src))
        if parts:
            return "%s | %s" % (agent_id, ", ".join(parts))
        spec = (self.cfg.get("sources") or {}).get(agent_id) or {}
        if spec.get("kind") == "quota_observation":
            obs = (st.get("observations") or {}).get(agent_id) or {}
            count = int(obs.get("count") or 0)
            pool = obs.get("pool") or self._agent_meta(agent_id, spec)[1] or "pool"
            return "%s | observing (%d obs, %s)" % (agent_id, count, pool)
        tok = (st.get("tokens") or {}).get(agent_id, 0)
        snaps = len((st.get("snapshots") or {}).get(agent_id) or [])
        return "%s | collecting (%s tok, %d snaps)" % (agent_id, _fmt_m(tok), snaps)
