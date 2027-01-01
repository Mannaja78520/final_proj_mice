"""AI quota-to-tokens calibration collector, watcher update, and board lines (user 2026-12-11).

Fakes only (temp dirs, fake clock, fake QuotaReader). Never starts a real watcher or AI,
and never reads real user ~/.codex, ~/.claude, or ~/.gemini logs.
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI quota percent to tokens calibration collector, watcher, and board"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
UTC = dt.timezone.utc


def _write_codex_rollout(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for tok, p5, pw, r5, rw, lid in rows:
        lines.append(json.dumps({
            "type": "event_msg",
            "payload": {
                "type": "token_count",
                "info": {"total_token_usage": {"total_tokens": tok}},
                "rate_limits": {
                    "limit_id": lid,
                    "primary": {"used_percent": p5, "resets_at": r5},
                    "secondary": {"used_percent": pw, "resets_at": rw},
                },
            },
        }))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_claude_jsonl(path, usages):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps({"type": "assistant", "message": {"model": "claude-sonnet", "usage": u}})
        for u in usages
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_gemini_transcript(path, steps):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(s) for s in steps]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _check_gemini_pool(t, cal, path, quota, clock):
    # Old state can be read for dispatch before the next collection.
    claude = cal.tokens_per_percent("claude")
    old = cal.load_state()
    old.pop("gemini_basis", None)
    entry = next(v for k, v in old["file_cache"].items() if Path(k) == path)
    entry.pop("basis", None)
    entry["tokens"] = 999_999
    cal.save_state(old)
    t.eq(cal.tokens_per_percent("gemini"), {}, "ignore unversioned Gemini fits before collection")
    t.eq(cal.tokens_per_percent("claude"), claude, "keep other providers during migration")
    state = cal.collect({"gemini": quota})
    t.eq(state["tokens"]["gemini"], 820_000, "recount legacy file cache even at identical size and mtime")
    t.eq(len(state["snapshots"]["gemini"]), 1, "start a new Gemini series")
    t.eq(cal.tokens_per_percent("gemini"), {}, "no old fit while waiting for a second clean sample")

    clock[0] += dt.timedelta(minutes=1)
    _write_gemini_transcript(path, [
        {"model": "gemini-4-carbon-high", "input_tokens": 10, "cache_read_tokens": 20, "output_tokens": 5},
        {"model": "claude-sonnet", "input_tokens": 40},
        {"model": "gpt-other", "output_tokens": 50},
        {"input_tokens": 60},
    ])
    state = cal.collect({"gemini": quota})
    t.eq(state["tokens"]["gemini"], 35, "only confirmed Gemini rows in mixed AGY files")
    t.eq(len(state["snapshots"]["gemini"]), 1, "cached quota cannot pair with later tokens")
    quota.observed_at = clock[0] - dt.timedelta(seconds=1)
    state = cal.collect({"gemini": quota})
    row = state["snapshots"]["gemini"][-1]
    t.eq(row.get("observed_at"), quota.observed_at.isoformat(), "record source time separately from scan time")
    cal.cfg["sources"]["gemini"]["max_files"] = 1
    other = path.parents[3] / "c2" / ".system_generated" / "logs" / path.name
    _write_gemini_transcript(other, [{"model": "gemini-helium-low", "input_tokens": 70}])
    os.utime(other, (path.stat().st_mtime + 5,) * 2)
    t.eq(cal.collect()["tokens"]["gemini"], 105, "eviction does not subtract old usage from new usage")

    # A drop can be above the last accepted anchor and in a tick missing one window.
    def snap(tok, used, windows=("5h", "week")):
        return {"tokens": tok, "buckets": {w: {"used_percent": used, "resets_at": "a"} for w in windows}}

    points = [snap(100, 1), snap(300, 1.2), snap(150, 1.3, ("5h",)), snap(250, 2.3), snap(450, 3.3)]
    fits = cal._fit_snapshots(points, 0.5, clock[0].isoformat(), "gemini")
    t.eq(fits["5h"]["normal"]["tokens_per_percent"], 150, "discard pending interval on adjacent counter drop")
    t.eq(fits["week"]["normal"]["n"], 1, "invalidate absent window too")
    t.eq(fits["week"]["normal"]["tokens_per_percent"], 200, "re-anchor absent window after drop")


def _check_claude_count(t, cal, folder):
    """Claude Code writes one row per content block and repeats the whole message's usage in each (2.1 to 2.7 times too many)."""
    def row(mid, n, model="claude-sonnet"):
        return json.dumps({"type": "assistant", "message": {"id": mid, "model": model, "usage": {"input_tokens": n}}})

    path, other = folder / "s1.jsonl", folder / "s2.jsonl"
    path.write_text("\n".join([row("m1", 100), row("m1", 100), row("m2", 30), row("m1", 100),
                               row("m9", 5000, "muse")]) + "\n", encoding="utf-8")
    t.eq(cal.collect()["tokens"]["claude"], 130, "a Claude message in several rows counts once, and the model on this PC does not count")

    # A state saved by the old counting: never used, never kept, also not its file totals.
    old = cal.load_state()
    old.pop("claude_basis", None)
    for v in old["file_cache"].values():
        if v["tokens"] == 130:
            v["tokens"] = 330
            v.pop("basis", None)
    fit = {"5h": {"normal": {"tokens_per_percent": 999, "n": 9}}}
    old["fits_by_kind"]["claude"], old["fits"]["claude"] = fit, {"5h": fit["5h"]["normal"]}
    old["snapshots"]["claude"] = [{"ts": "2026-12-11T01:00:00+00:00", "tokens": 330, "buckets": {}}]
    codex = cal.tokens_per_percent("codex")
    cal.save_state(old)
    t.eq(cal.tokens_per_percent("claude"), {}, "ignore Claude fits of the old counting before the first collection")
    t.eq(cal.tokens_per_percent("codex"), codex, "other providers keep their fits")
    state = cal.collect()
    t.eq(state["tokens"]["claude"], 130, "recount a Claude file cached by the old counting at the same size and time")
    t.eq(state["snapshots"].get("claude") or [], [], "old Claude snapshots are dropped")
    state["fits_by_kind"]["claude"] = fit
    cal.save_state(state)
    t.eq(cal.tokens_per_percent("claude"), {"5h": 999}, "fits of the new counting are kept")

    cal.cfg["sources"]["claude"]["max_files"] = 1
    other.write_text(row("m3", 7) + "\n", encoding="utf-8")
    os.utime(other, (path.stat().st_mtime + 5,) * 2)
    gemini = cal.load_state()["tokens"].get("gemini")
    state = cal.collect()
    t.eq(state["tokens"]["claude"], 137, "a Claude file that falls out of max_files keeps its tokens in the total")
    t.eq(state["tokens"].get("gemini"), gemini, "the Claude total takes nothing from the Gemini files")


def run(t):
    import handoff_live as HL
    from limitwatch.calibration import QuotaCalibrator
    from limitwatch.agents import AgentRegistry
    from limitwatch.quota import AgentQuota, QuotaBucket, QuotaReader
    from limitwatch.watcher import Watcher

    cfg_src = F.CODE / "config" / "ai_calibration.default.json"
    t.ok(cfg_src.is_file(), "default calibration config exists")
    cfg = json.loads(cfg_src.read_text(encoding="utf-8"))
    t.ok(cfg.get("state_path", "").startswith(".local/"), "state_path is under gitignored .local/")
    t.ok("5h" in (cfg.get("defaults") or {}).get("codex", {}), "codex 5h default present")

    clock = [dt.datetime(2026, 12, 11, 1, 0, tzinfo=UTC)]

    with tempfile.TemporaryDirectory(prefix="qc_calib_") as d:
        root = Path(d) / "repo"
        home = Path(d) / "home"
        (root / "config").mkdir(parents=True, exist_ok=True)
        shutil.copy2(cfg_src, root / "config" / "ai_calibration.default.json")
        shutil.copy2(F.CODE / "config" / "ai_agents.json", root / "config" / "ai_agents.json")

        # 1. Defaults fallback before any logs exist
        cal = QuotaCalibrator(root, home=str(home), now=lambda: clock[0])
        t.eq(cal.estimate("codex", "5h")["tokens_per_percent"], 690000, "codex 5h default fallback")
        t.ok("collecting" in cal.format_line("claude"), "claude collecting before snapshots")

        # 2. Codex log fitting (ignores non-codex limit_id and reset boundary jumps)
        codex_file = home / ".codex" / "sessions" / "2026" / "12" / "11" / "rollout-a.jsonl"
        _write_codex_rollout(codex_file, [
            (100_000, 1.0, 10.0, 1000, 2000, "codex"),
            (700_000, 2.0, 10.0, 1000, 2000, "codex"),     # 5h: +600k / 1% = 600k
            (1_500_000, 3.0, 10.2, 1000, 2000, "codex"),   # 5h: +800k / 1% = 800k; week dp<0.5 ignored
            (9_999_999, 99.0, 99.0, 1000, 2000, "codex_premium"),  # ignored limit_id
            (4_500_000, 3.0, 11.0, 1000, 2000, "codex"),   # week: +4.4M / 1% = 4.4M
        ])

        # 3. Claude & Gemini token logs + 2 snapshot ticks
        claude_file = home / ".claude" / "projects" / "p1" / "s1.jsonl"
        _write_claude_jsonl(claude_file, [
            {"input_tokens": 100_000, "cache_creation_input_tokens": 50_000,
             "cache_read_input_tokens": 50_000, "output_tokens": 50_000},
        ])
        gemini_file = home / ".gemini" / "antigravity-cli" / "brain" / "c1" / ".system_generated" / "logs" / "transcript.jsonl"
        _write_gemini_transcript(gemini_file, [
            {"model": "gemini-4-neon-high", "step_index": 1, "input_tokens": 200_000, "cache_read_tokens": 100_000, "output_tokens": 20_000},
        ])

        reset_5h = clock[0] + dt.timedelta(hours=5)
        qmap1 = {
            "claude": AgentQuota("claude", status="ok", buckets=[QuotaBucket("5h", 90.0, reset_5h)], observed_at=clock[0]),
            "gemini": AgentQuota("gemini", status="ok", buckets=[QuotaBucket("5h", 80.0, reset_5h)], observed_at=clock[0]),
        }
        st1 = cal.collect(qmap1)
        t.eq(st1["fits"]["codex"]["5h"]["tokens_per_percent"], 700000, "codex 5h median fit (600k, 800k)")
        t.eq(st1["fits"]["codex"]["5h"]["p25"], 650000, "codex 5h p25")
        t.eq(st1["fits"]["codex"]["5h"]["p75"], 750000, "codex 5h p75")
        t.eq(st1["fits"]["codex"]["5h"]["n"], 2, "codex 5h sample count")
        t.eq(st1["fits"]["codex"]["week"]["tokens_per_percent"], 4400000, "codex week fit")
        t.eq(st1["tokens"]["claude"], 250000, "claude token sum")
        t.eq(st1["tokens"]["gemini"], 320000, "gemini token sum")
        t.eq(len(st1["snapshots"]["gemini"]), 1, "gemini snapshot 1 recorded")

        # Tick 2: append tokens and drop remaining percent
        clock[0] += dt.timedelta(minutes=10)
        _write_claude_jsonl(claude_file, [
            {"input_tokens": 100_000, "cache_creation_input_tokens": 50_000,
             "cache_read_input_tokens": 50_000, "output_tokens": 50_000},
            {"input_tokens": 200_000, "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 0, "output_tokens": 50_000},
        ])
        _write_gemini_transcript(gemini_file, [
            {"model": "gemini-4-neon-high", "step_index": 1, "input_tokens": 200_000, "cache_read_tokens": 100_000, "output_tokens": 20_000},
            {"model": "gemini-4-neon-high", "step_index": 2, "input_tokens": 400_000, "cache_read_tokens": 0, "output_tokens": 100_000},
        ])
        qmap2 = {
            "claude": AgentQuota("claude", status="ok", buckets=[QuotaBucket("5h", 89.0, reset_5h)], observed_at=clock[0]),
            "gemini": AgentQuota("gemini", status="ok", buckets=[QuotaBucket("5h", 78.0, reset_5h)], observed_at=clock[0]),
        }
        st2 = cal.collect(qmap2)
        t.eq(st2["fits"]["claude"]["5h"]["tokens_per_percent"], 250000, "claude 5h snapshot fit (250k / 1%)")
        t.eq(st2["fits"]["gemini"]["5h"]["tokens_per_percent"], 250000, "gemini 5h snapshot fit (500k / 2%)")
        t.ok((root / ".local" / "ai_watch" / "calibration.json").is_file(), "gitignored calibration state written")

        hist = cal.state_path.with_name("quota_history.jsonl")
        rows = [json.loads(x) for x in hist.read_text(encoding="utf-8").splitlines()] if hist.is_file() else []
        used = [r["buckets"]["5h"]["used_percent"] for r in rows if r["ai"] == "claude"]
        t.eq(used, [10.0, 11.0], "quota history keeps every claude reading in order (append-only)")

        _check_gemini_pool(t, cal, gemini_file, qmap2["gemini"], clock)
        _check_claude_count(t, cal, claude_file.parent)

        # claude_usage: the official `claude -p /usage` text gives 5h and week, with no model call
        seen = []
        text = ("Current session: 39% used \u00b7 resets Dec 11, 3:40pm (Asia/Bangkok)\n"
                "Current week (all models): 72% used \u00b7 resets Dec 15, 8pm (Asia/Bangkok)\n")

        def fake_run(argv, timeout):
            seen.append(argv)
            return 0, text, ""

        agents = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
        got = QuotaReader(AgentRegistry(agents), run_fn=fake_run, home=home).read("claude", clock[0])
        left = {b.window: b.left_percent for b in got.buckets}
        t.eq(left, {"5h": 61.0, "week": 28.0}, "claude /usage text parses into 5h and week left percent")
        t.ok(seen and "/usage" in seen[0] and "--no-session-persistence" in seen[0],
             "claude quota is asked with /usage and leaves no session behind", str(seen))
        t.ok(all(b.reset_at for b in got.buckets), "claude /usage reset times parse")

        # 4. Watcher.tick() updates calibration without starting real watcher
        cal.state_path.unlink()
        t.ok(not cal.state_path.exists(), "calibration state removed before watcher tick")
        wcfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        wcfg["providers"]["claude"]["sources"] = []
        wcfg["providers"]["codex"]["sources"] = []
        wcfg["providers"]["gemini"]["sources"] = []
        class FakeQR:
            def read_all(self, now=None):
                return qmap2
        w = Watcher(wcfg, root / "_out" / "ai_watch", root, now=lambda: clock[0],
                    home=str(home), quota_reader=FakeQR())
        w.tick()
        t.ok(cal.state_path.is_file(), "watcher tick creates/updates calibration state")

        # 5. Board collect() + render() shows one line per AI under CALIBRATION
        orig = (HL.repo_list, HL.fetch, HL.github, HL.refs, HL.task_copies)
        try:
            HL.repo_list = lambda _r: []
            HL.fetch = lambda _r: ""
            HL.github = lambda _r, _repos: ({}, "")
            HL.refs = lambda _r, _now, _m: []
            HL.task_copies = lambda _r, _now, _b: {}
            board_data = HL.collect(root, clock[0])
        finally:
            HL.repo_list, HL.fetch, HL.github, HL.refs, HL.task_copies = orig
        n_agents = len(AgentRegistry.load(root / "config" / "ai_agents.json").ids())
        t.eq(len(board_data["calibration"]), n_agents, "one calibration line per AI")
        rendered = HL.render(board_data)
        t.contains(rendered, "== CALIBRATION (%d)" % n_agents, "board renders CALIBRATION section")
        t.contains(rendered, "codex | 5h 0.70M/1%", "board shows codex fitted line")
        t.contains(rendered, "gemini | collecting", "board shows gemini line")
