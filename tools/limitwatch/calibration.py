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
import os
from pathlib import Path

UTC = dt.timezone.utc
DEFAULT_CFG_PATH = Path("config") / "ai_calibration.default.json"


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

    def __init__(self, repo_root, cfg=None, home=None, now=None):
        self.repo_root = Path(repo_root)
        self.cfg = cfg if cfg is not None else self._load_cfg()
        self.home = str(home) if home is not None else os.path.expanduser("~")
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.state_path = self.repo_root / self.cfg.get("state_path", ".local/ai_watch/calibration.json")

    def _load_cfg(self):
        p = self.repo_root / DEFAULT_CFG_PATH
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"state_path": ".local/ai_watch/calibration.json", "min_delta_percent": 0.5,
                    "snapshot_max_points": 200, "sources": {}, "defaults": {}}

    def _expand(self, path_str):
        if not path_str:
            return ""
        if path_str.startswith("~"):
            return self.home + path_str[1:]
        return path_str

    def load_state(self):
        try:
            st = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        for k, v in (("fits", {}), ("tokens", {}), ("snapshots", {}), ("file_cache", {})):
            st.setdefault(k, v)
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

    def _collect_codex(self, spec, min_dp, now_iso):
        slopes_by_win = {"5h": [], "week": []}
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
                    pl = json.loads(line).get("payload") or {}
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
                for key, win in (("primary", "5h"), ("secondary", "week")):
                    part = rl.get(key)
                    if not isinstance(part, dict) or part.get("used_percent") is None:
                        continue
                    used = float(part["used_percent"])
                    resets_at = part.get("resets_at")
                    last = prev[win]
                    if last is not None and last[0] == resets_at:
                        dp = used - last[1]
                        dtok = tok - last[2]
                        if dp >= min_dp and dtok > 0:
                            slopes_by_win[win].append(dtok / dp)
                            prev[win] = (resets_at, used, tok)
                    else:
                        prev[win] = (resets_at, used, tok)
            total_tokens += file_max
        fits = {}
        for win, slopes in slopes_by_win.items():
            s = _summarize(slopes, "logs", now_iso)
            if s:
                fits[win] = s
        return total_tokens, fits

    def _sum_file_tokens(self, kind, path, mtime, size, cache):
        hit = cache.get(path)
        if hit and hit.get("mtime") == mtime and hit.get("size") == size:
            return int(hit.get("tokens", 0))
        total = 0
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if kind == "claude_transcript":
                        if "usage" not in line:
                            continue
                        try:
                            u = (json.loads(line).get("message") or {}).get("usage")
                        except ValueError:
                            continue
                        if isinstance(u, dict):
                            total += int(u.get("input_tokens") or 0)
                            total += int(u.get("cache_creation_input_tokens") or 0)
                            total += int(u.get("cache_read_input_tokens") or 0)
                            total += int(u.get("output_tokens") or 0)
                    elif kind == "gemini_transcript":
                        if "input_tokens" not in line and "output_tokens" not in line:
                            continue
                        try:
                            d = json.loads(line)
                        except ValueError:
                            continue
                        total += int(d.get("input_tokens") or 0)
                        total += int(d.get("cache_read_tokens") or 0)
                        total += int(d.get("output_tokens") or 0)
        except OSError:
            return 0
        cache[path] = {"mtime": mtime, "size": size, "tokens": total}
        return total

    def _collect_transcripts(self, spec, cache):
        kind = spec.get("kind", "")
        total = 0
        for mtime, size, path in self._recent_files(spec):
            total += self._sum_file_tokens(kind, path, mtime, size, cache)
        return total

    def _record_snapshot(self, state, agent_id, tokens, quota, now_iso):
        if not quota or quota.status != "ok" or not quota.buckets:
            return
        buckets = {}
        for b in quota.buckets:
            used = round(100.0 - float(b.left_percent), 4)
            resets = b.reset_at.isoformat() if b.reset_at else None
            buckets[b.window] = {"used_percent": used, "resets_at": resets}
        snaps = state["snapshots"].setdefault(agent_id, [])
        if snaps and snaps[-1].get("tokens") == tokens and snaps[-1].get("buckets") == buckets:
            return
        snaps.append({"ts": now_iso, "tokens": tokens, "buckets": buckets})
        # The snapshot list is capped for the fit; this history is append-only so past use can be read back.
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_path.with_name("quota_history.jsonl"), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"ts": now_iso, "ai": agent_id, "tokens": tokens, "buckets": buckets}) + "\n")
        cap = int(self.cfg.get("snapshot_max_points", 200))
        if len(snaps) > cap:
            del snaps[:-cap]

    def _fit_snapshots(self, snaps, min_dp, now_iso):
        slopes_by_win = {}
        prev = {}
        for snap in snaps:
            tok = int(snap.get("tokens") or 0)
            for win, info in (snap.get("buckets") or {}).items():
                used = float(info.get("used_percent") or 0.0)
                resets = info.get("resets_at")
                last = prev.get(win)
                if last is not None and last[0] == resets:
                    dp = used - last[1]
                    dtok = tok - last[2]
                    if dp >= min_dp and dtok > 0:
                        slopes_by_win.setdefault(win, []).append(dtok / dp)
                        prev[win] = (resets, used, tok)
                else:
                    prev[win] = (resets, used, tok)
        fits = {}
        for win, slopes in slopes_by_win.items():
            s = _summarize(slopes, "snapshots", now_iso)
            if s:
                fits[win] = s
        return fits

    def collect(self, quota_map=None):
        """Scan local logs, record live quota snapshots if provided, and save calibration state."""
        state = self.load_state()
        now_iso = self.now().astimezone(UTC).isoformat()
        min_dp = float(self.cfg.get("min_delta_percent", 0.5))
        sources = self.cfg.get("sources") or {}
        for aid, spec in sources.items():
            kind = spec.get("kind", "")
            if kind == "codex_rollout":
                tok, fits = self._collect_codex(spec, min_dp, now_iso)
                state["tokens"][aid] = tok
                if fits:
                    state["fits"][aid] = fits
            elif kind in ("claude_transcript", "gemini_transcript"):
                tok = self._collect_transcripts(spec, state["file_cache"])
                state["tokens"][aid] = tok
                q = (quota_map or {}).get(aid)
                self._record_snapshot(state, aid, tok, q, now_iso)
                fits = self._fit_snapshots(state["snapshots"].get(aid) or [], min_dp, now_iso)
                if fits:
                    state["fits"][aid] = fits
        state["updated_at"] = now_iso
        self.save_state(state)
        return state

    def estimate(self, agent_id, window, state=None):
        st = state if state is not None else self.load_state()
        fit = (st.get("fits") or {}).get(agent_id, {}).get(window)
        if fit and fit.get("tokens_per_percent"):
            return fit
        return (self.cfg.get("defaults") or {}).get(agent_id, {}).get(window)

    def format_line(self, agent_id, state=None):
        st = state if state is not None else self.load_state()
        fits = dict((self.cfg.get("defaults") or {}).get(agent_id) or {})
        fits.update((st.get("fits") or {}).get(agent_id) or {})
        parts = []
        for win in sorted(fits.keys()):
            f = fits[win]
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
        tok = (st.get("tokens") or {}).get(agent_id, 0)
        snaps = len((st.get("snapshots") or {}).get(agent_id) or [])
        return "%s | collecting (%s tok, %d snaps)" % (agent_id, _fmt_m(tok), snaps)
