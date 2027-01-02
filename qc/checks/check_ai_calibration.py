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


def _check_claude_agy_observations(t, root, home, cal, clock, AgentRegistry, QuotaReader):
    agents_path = root / "config" / "ai_agents.json"
    agents_cfg = json.loads(agents_path.read_text(encoding="utf-8"))
    reg = AgentRegistry(agents_cfg)
    agy_calls = []
    payloads = [
        {"groups": [
            {"name": "Gemini Models", "buckets": [
                {"window": "5h", "remaining_fraction": 0.8746595, "reset_time": "2026-12-31T16:44:42Z"},
                {"window": "week", "remaining_fraction": 0.9686649, "reset_time": "2027-01-07T11:44:42Z"},
            ]},
            {"name": "Claude and GPT models", "buckets": [
                {"window": "5h", "remaining_fraction": 0.591416, "reset_time": "2026-12-31T16:44:52Z"},
                {"window": "week", "remaining_fraction": 0.795708, "reset_time": "2027-01-07T11:44:52Z"},
            ]},
        ]},
        {"groups": [
            {"name": "Gemini Models", "buckets": [
                {"window": "5h", "remaining_fraction": 0.86, "reset_time": "2026-12-31T16:44:42Z"},
                {"window": "week", "remaining_fraction": 0.96, "reset_time": "2027-01-07T11:44:42Z"},
            ]},
            {"name": "Claude and GPT models", "buckets": [
                {"window": "5h", "remaining_fraction": 0.591416, "reset_time": "2026-12-31T16:44:52Z"},
                {"window": "week", "remaining_fraction": 0.795708, "reset_time": "2027-01-07T11:44:52Z"},
            ]},
        ]},
        {"groups": [
            {"name": "Gemini Models", "buckets": [
                {"window": "5h", "remaining_fraction": 0.85, "reset_time": "2026-12-31T16:44:42Z"},
                {"window": "week", "remaining_fraction": 0.95, "reset_time": "2027-01-07T11:44:42Z"},
            ]},
            {"name": "Claude and GPT models", "buckets": [
                {"window": "5h", "remaining_fraction": 0.557979, "reset_time": "2026-12-31T16:44:52Z"},
                {"window": "week", "remaining_fraction": 0.778989, "reset_time": "2027-01-07T11:44:52Z"},
            ]},
        ]},
    ]
    idx = [0]

    def fake_run(argv, timeout):
        agy_calls.append(argv)
        if argv and argv[0] == "agy":
            out = json.dumps(payloads[min(idx[0], len(payloads) - 1)])
            return 0, out, ""
        return 1, "", "unexpected non-agy call"

    qr = QuotaReader(reg, run_fn=fake_run, home=home, now=lambda: clock[0], rpc_fn=lambda *_: None)
    before_claude = cal.tokens_per_percent("claude")
    before_codex = cal.tokens_per_percent("codex")
    clock[0] += dt.timedelta(minutes=2)
    q_gem = qr.read("gemini", clock[0])
    q_ca = qr.read("claude_agy", clock[0])
    t.eq(len(agy_calls), 1, "one agy usage call serves both Gemini and Claude-AGY pools without paid calls")
    t.eq(q_ca.pool, "Claude and GPT models", "QuotaReader carries selected AGY pool onto AgentQuota")

    # Even if config on disk changes later, the observation must keep the pool selected by the reader.
    orig_agents_text = agents_path.read_text(encoding="utf-8")
    try:
        mutated = json.loads(orig_agents_text)
        mutated["agents"]["claude_agy"]["usage"]["group"] = "Renamed Pool"
        agents_path.write_text(json.dumps(mutated), encoding="utf-8")
        st = cal.collect({"gemini": q_gem, "claude_agy": q_ca})
    finally:
        agents_path.write_text(orig_agents_text, encoding="utf-8")

    hist = cal.state_path.with_name("quota_history.jsonl")
    ca_rows = [r for r in (json.loads(x) for x in hist.read_text(encoding="utf-8").splitlines()) if r.get("ai") == "claude_agy"]
    t.eq(len(ca_rows), 1, "first claude_agy observation appends one history row")
    row0 = ca_rows[0]
    t.eq(row0.get("pool"), "Claude and GPT models", "observation uses reader-selected pool, not later config")
    t.eq(row0.get("provider"), "agy", "observation records provider")
    t.eq(row0.get("observed_at"), q_ca.observed_at.isoformat(), "observation records source timestamp")
    t.eq(row0.get("observation_only"), True, "observation row is explicitly marked observation_only")
    t.ok("tokens" not in row0, "observation row does not fabricate tokens", repr(row0))
    t.eq(row0["buckets"]["5h"]["left_percent"], 59.1416, "observation records remaining 5h quota")
    t.eq(row0["buckets"]["5h"]["resets_at"], "2026-12-31T16:44:52+00:00", "observation records 5h reset time")
    t.eq(cal.tokens_per_percent("claude_agy"), {}, "claude_agy never trains or reuses a calibration fit")
    t.eq(cal.estimate("claude_agy", "5h"), None, "claude_agy has no scheduler estimate")
    t.ok("claude_agy" not in st.get("snapshots", {}) and "claude_agy" not in st.get("fits", {})
         and "claude_agy" not in st.get("tokens", {}), "claude_agy stays out of fit/snapshot/token tables")
    t.eq(cal.tokens_per_percent("claude"), before_claude, "ordinary claude calibration unchanged by claude_agy observation")
    t.eq(cal.tokens_per_percent("codex"), before_codex, "codex calibration unchanged by claude_agy observation")

    # Repeated cached reading (within 45s TTL -> same observed_at) must NOT duplicate.
    clock[0] += dt.timedelta(seconds=10)
    q_ca_cached = qr.read("claude_agy", clock[0])
    t.eq(len(agy_calls), 1, "cached agy read makes no second subprocess call")
    cal.collect({"claude_agy": q_ca_cached})
    ca_rows = [r for r in (json.loads(x) for x in hist.read_text(encoding="utf-8").splitlines()) if r.get("ai") == "claude_agy"]
    t.eq(len(ca_rows), 1, "repeated cached claude_agy reading is deduplicated")

    # Fresh reading with identical quota values (new observed_at) IS recorded for pre-round freshness.
    idx[0] = 1
    clock[0] += dt.timedelta(minutes=2)
    q_ca_equal = qr.read("claude_agy", clock[0])
    cal.collect({"claude_agy": q_ca_equal})
    ca_rows = [r for r in (json.loads(x) for x in hist.read_text(encoding="utf-8").splitlines()) if r.get("ai") == "claude_agy"]
    t.eq(len(ca_rows), 2, "fresh equal claude_agy reading with newer observed_at is kept")
    t.eq(ca_rows[1]["observed_at"], q_ca_equal.observed_at.isoformat(), "fresh equal row records new observed_at")

    # Fresh reading with moved quota values IS recorded and board line shows observing count.
    idx[0] = 2
    clock[0] += dt.timedelta(minutes=2)
    q_ca_moved = qr.read("claude_agy", clock[0])
    st_moved = cal.collect({"claude_agy": q_ca_moved})
    ca_rows = [r for r in (json.loads(x) for x in hist.read_text(encoding="utf-8").splitlines()) if r.get("ai") == "claude_agy"]
    t.eq(len(ca_rows), 3, "fresh moved claude_agy reading appends third row")
    t.eq(ca_rows[2]["buckets"]["5h"]["left_percent"], 55.7979, "moved claude_agy left_percent recorded")
    t.contains(cal.format_line("claude_agy", st_moved, clock[0]), "observing (3 obs, Claude and GPT models)",
               "board format_line reports claude_agy observation count and pool")


def _check_claude_usage_parsing(t, agents, AgentRegistry, QuotaReader, home):
    from limitwatch.pinger import AgentPinger
    from limitwatch.reset_time import ResetClock

    reg = AgentRegistry(agents)
    bkk = dt.timezone(dt.timedelta(hours=7))

    # Modern format with intervening elapsed text, explicit year, model-only bucket, and Asia/Bangkok TZ
    now_dec31 = dt.datetime(2026, 12, 31, 12, 0, tzinfo=UTC)  # 19:00 +07:00
    modern = (
        "Current session: 42% used \u00b7 1h 3m of 5h \u00b7 resets Dec 31, 11:30pm (Asia/Bangkok)\n"
        "Current week (all models): 13% used \u00b7 day 2 of 7 \u00b7 resets Jan 5, 2027, 8pm (Asia/Bangkok)\n"
        "Current week (Sonnet only): 5% used \u00b7 day 2 of 7 \u00b7 resets Jan 5, 2027, 8pm (Asia/Bangkok)\n"
    )
    got = QuotaReader(reg, run_fn=lambda *_: (0, modern, ""), home=home).read("claude", now_dec31)
    by_win = {b.window: b for b in got.buckets}
    t.eq(by_win["5h"].left_percent, 58.0, "modern claude /usage 5h left percent")
    t.eq(by_win["5h"].reset_at.astimezone(UTC), dt.datetime(2026, 12, 31, 16, 30, tzinfo=UTC),
         "modern claude /usage 5h reset parses across elapsed text with Asia/Bangkok TZ")
    t.eq(by_win["week"].left_percent, 87.0, "modern claude /usage week left percent")
    t.eq(by_win["week"].reset_at.astimezone(UTC), dt.datetime(2027, 1, 5, 13, 0, tzinfo=UTC),
         "modern claude /usage week reset parses explicit year with elapsed text")
    sonnet = [b for b in got.recovery_buckets if "sonnet" in b.window.lower()]
    t.ok(sonnet and sonnet[0].reset_at.astimezone(UTC) == dt.datetime(2027, 1, 5, 13, 0, tzinfo=UTC),
         "model-scoped claude bucket preserves parsed reset_at", repr(sonnet))

    # Year boundaries without explicit year (Dec->Jan forward, Jan->Dec backward, leap day Feb 29)
    no_yr_fwd = "Current week (all models): 13% used \u00b7 day 2 of 7 \u00b7 resets Jan 5, 8pm (Asia/Bangkok)\n"
    q_fwd = QuotaReader(reg, run_fn=lambda *_: (0, no_yr_fwd, ""), home=home).read("claude", now_dec31)
    t.eq(q_fwd.buckets[0].reset_at.astimezone(UTC), dt.datetime(2027, 1, 5, 13, 0, tzinfo=UTC),
         "Dec->Jan year boundary rolls forward without explicit year")

    now_jan1 = dt.datetime(2027, 1, 1, 0, 5, tzinfo=bkk)
    no_yr_back = "Current session: 0% used \u00b7 resets Dec 31, 11:30pm (Asia/Bangkok)\n"
    q_back = QuotaReader(reg, run_fn=lambda *_: (0, no_yr_back, ""), home=home).read("claude", now_jan1)
    t.eq(q_back.buckets[0].reset_at.astimezone(UTC), dt.datetime(2026, 12, 31, 16, 30, tzinfo=UTC),
         "Jan->Dec year boundary rolls back to just-passed reset")

    now_pre_leap = dt.datetime(2027, 12, 31, 12, 0, tzinfo=UTC)
    leap_txt = ("Current session: 10% used \u00b7 resets Feb 29, 8pm (UTC)\n"
                "Current week (all models): 10% used \u00b7 resets Feb 29, 2027, 8pm (UTC)\n")
    q_leap = QuotaReader(reg, run_fn=lambda *_: (0, leap_txt, ""), home=home).read("claude", now_pre_leap)
    lb = {b.window: b for b in q_leap.buckets}
    t.eq(lb["5h"].reset_at, dt.datetime(2028, 2, 29, 20, 0, tzinfo=UTC), "implicit leap day resolves to leap year")
    t.eq(lb["week"].reset_at, None, "explicit invalid leap day stays None")

    # Numeric offset timezone and time-only format across UTC/local date boundary
    tz_txt = ("Current session: 25% used \u00b7 resets 3am (Asia/Bangkok)\n"
              "Current week (all models): 10% used \u00b7 resets Jan 2, 2027, 9:15am (+09:00)\n")
    now_midnight_split = dt.datetime(2026, 12, 31, 18, 0, tzinfo=UTC)  # 2027-01-01 01:00 +07:00
    q_tz = QuotaReader(reg, run_fn=lambda *_: (0, tz_txt, ""), home=home).read("claude", now_midnight_split)
    tzb = {b.window: b for b in q_tz.buckets}
    t.eq(tzb["5h"].reset_at.astimezone(UTC), dt.datetime(2026, 12, 31, 20, 0, tzinfo=UTC),
         "time-only reset resolves in target timezone across UTC date split")
    t.eq(tzb["week"].reset_at.astimezone(UTC), dt.datetime(2027, 1, 2, 0, 15, tzinfo=UTC),
         "numeric offset timezone resolves via ResetClock.zone")

    # Absent reset stays None without stealing the next line's reset
    absent_txt = ("Current session: 42% used \u00b7 1h 3m of 5h\n"
                  "Current week (all models): 13% used \u00b7 resets Jan 5, 2027, 8pm (UTC)\n")
    q_abs = QuotaReader(reg, run_fn=lambda *_: (0, absent_txt, ""), home=home).read("claude", now_dec31)
    ab = {b.window: b for b in q_abs.buckets}
    t.eq(ab["5h"].reset_at, None, "absent reset stays explicitly None and never bleeds from next line")
    t.eq(ab["week"].reset_at, dt.datetime(2027, 1, 5, 20, 0, tzinfo=UTC), "next line reset still parses")

    # Low-quota pinger test: parsed reset sets exact retry deadline; absent reset falls back to unknown retry
    low_txt = "Current session: 100% used \u00b7 4h 59m of 5h \u00b7 resets Dec 31, 11:30pm (Asia/Bangkok)\n"
    qr_low = QuotaReader(reg, run_fn=lambda *_: (0, low_txt, ""), home=home, now=lambda: now_dec31)
    state_low = {"limited": {}, "availability": {}, "limit_observed_at": {}}
    pinger = AgentPinger(reg, ResetClock({}), F.CODE, state_low, now=lambda: now_dec31, quota_fn=qr_low.read)
    rec = pinger._unclear("claude", "unclear ping", now_dec31)
    t.eq(rec["status"], "unavailable", "low modern claude /usage marks unavailable on unclear ping")
    t.eq(dt.datetime.fromisoformat(rec["unavailable_until"]).astimezone(UTC),
         dt.datetime(2026, 12, 31, 16, 30, tzinfo=UTC),
         "pinger uses exact parsed modern reset timestamp as retry deadline")

    low_no_reset = "Current session: 100% used \u00b7 4h 59m of 5h\n"
    qr_nr = QuotaReader(reg, run_fn=lambda *_: (0, low_no_reset, ""), home=home, now=lambda: now_dec31)
    state_nr = {"limited": {}, "availability": {}, "limit_observed_at": {}}
    pinger_nr = AgentPinger(reg, ResetClock({}), F.CODE, state_nr, now=lambda: now_dec31, quota_fn=qr_nr.read)
    rec_nr = pinger_nr._unclear("claude", "unclear ping", now_dec31)
    want_fallback = now_dec31 + dt.timedelta(minutes=reg.unknown_retry_minutes)
    t.eq(dt.datetime.fromisoformat(rec_nr["unavailable_until"]).astimezone(UTC), want_fallback,
         "absent reset falls back to unknown_retry_minutes in pinger")


def _check_claude_guards(t, root, home, clock, QuotaCalibrator, AgentQuota, QuotaBucket):
    # 1. Counter drop in unchanged reset window (including drop below min_delta_percent and absent week)
    def snap(tok, used, resets="2027-01-01T09:30:00+07:00", windows=("5h", "week"), ts="2026-12-11T01:00:00+00:00"):
        return {"ts": ts, "tokens": tok, "buckets": {w: {"used_percent": used, "resets_at": resets} for w in windows}}

    cal = QuotaCalibrator(root, home=str(home), now=lambda: clock[0])
    drop_points = [
        snap(100_000, 10.0),
        snap(300_000, 10.2),                 # dp < 0.5, token rises
        snap(150_000, 10.3, windows=("5h",)),  # counter drop below min_dp, week absent -> clears both
        snap(250_000, 11.3),                 # 5h fits 100k/1%; week re-anchors
        snap(450_000, 12.3),                 # 5h fits 200k/1% (med 150k); week fits 200k/1%
    ]
    fits = cal._fit_snapshots(drop_points, 0.5, clock[0].isoformat(), "claude")
    t.eq(fits["5h"]["normal"]["tokens_per_percent"], 150_000, "claude discards pending interval across counter drop")
    t.eq(fits["week"]["normal"]["n"], 1, "claude invalidates absent week window on counter drop")
    t.eq(fits["week"]["normal"]["tokens_per_percent"], 200_000, "claude re-anchors week window after counter drop")

    # 2. Unknown reset (None) never pairs across unverified boundaries and clears pending anchor
    null_points = [
        snap(100_000, 10.0, resets=None),
        snap(300_000, 12.0, resets=None),
        snap(500_000, 15.0, resets="r1"),
        snap(600_000, 16.0, resets=None),    # unknown tick intervenes -> clears r1 anchor
        snap(800_000, 17.0, resets="r1"),    # re-anchors, must NOT pair with 500k
    ]
    t.eq(cal._fit_snapshots(null_points, 0.5, clock[0].isoformat(), "claude"), {},
         "claude never pairs observations with unknown resets_at or bridges across None")

    # 3. Rising-total file eviction: newer larger Claude file evicting older file must not undercount delta
    with tempfile.TemporaryDirectory(prefix="qc_claude_evict_") as td:
        eroot, ehome = Path(td) / "repo", Path(td) / "home"
        (eroot / "config").mkdir(parents=True)
        shutil.copy2(F.CODE / "config" / "ai_calibration.default.json", eroot / "config" / "ai_calibration.default.json")
        shutil.copy2(F.CODE / "config" / "ai_agents.json", eroot / "config" / "ai_agents.json")
        ecal = QuotaCalibrator(eroot, home=str(ehome), now=lambda: clock[0])
        ecal.cfg["sources"]["claude"]["max_files"] = 1
        r5 = clock[0] + dt.timedelta(hours=5)
        f1 = ehome / ".claude" / "projects" / "p1" / "s1.jsonl"
        f2 = ehome / ".claude" / "projects" / "p1" / "s2.jsonl"
        _write_claude_jsonl(f1, [{"input_tokens": 100_000}])
        st_a = ecal.collect({"claude": AgentQuota("claude", "ok", [QuotaBucket("5h", 90.0, r5)], observed_at=clock[0])})
        t.eq(st_a["tokens"]["claude"], 100_000, "claude initial file token count")
        clock[0] += dt.timedelta(minutes=5)
        _write_claude_jsonl(f2, [{"input_tokens": 150_000}])
        os.utime(f2, (f1.stat().st_mtime + 10,) * 2)
        st_b = ecal.collect({"claude": AgentQuota("claude", "ok", [QuotaBucket("5h", 89.0, r5)], observed_at=clock[0])})
        t.eq(st_b["tokens"]["claude"], 250_000, "evicting older claude file keeps its total (no rising-total undercount)")
        t.eq(st_b["fits"]["claude"]["5h"]["tokens_per_percent"], 150_000,
             "claude fit after rising-total eviction uses true 150k delta, not 50k")

    # 4. Startup with legacy unguarded Claude fit + zero valid pairs clears Claude but keeps Gemini forecast
    with tempfile.TemporaryDirectory(prefix="qc_claude_mig_") as td:
        mroot, mhome = Path(td) / "repo", Path(td) / "home"
        (mroot / "config").mkdir(parents=True)
        shutil.copy2(F.CODE / "config" / "ai_calibration.default.json", mroot / "config" / "ai_calibration.default.json")
        shutil.copy2(F.CODE / "config" / "ai_agents.json", mroot / "config" / "ai_agents.json")
        from limitwatch.calibration import GEMINI_BASIS
        mcal = QuotaCalibrator(mroot, home=str(mhome), now=lambda: clock[0])
        legacy_state = {
            "gemini_basis": GEMINI_BASIS,
            "claude_basis": "claude-dedupe-v1",
            "fits": {
                "claude": {"5h": {"tokens_per_percent": 2_800_000, "n": 30, "source": "snapshots"}},
                "gemini": {"5h": {"tokens_per_percent": 210_000, "n": 35, "source": "snapshots"}},
            },
            "fits_by_kind": {
                "claude": {"5h": {"normal": {"tokens_per_percent": 2_800_000, "n": 30, "source": "snapshots"}}},
                "gemini": {"5h": {"normal": {"tokens_per_percent": 210_000, "n": 35, "source": "snapshots"}}},
            },
            "snapshots": {
                "claude": [snap(100_000, 10.0, resets=None), snap(300_000, 12.0, resets=None)],
                "gemini": [],
            },
            "tokens": {"claude": 300_000, "gemini": 500_000},
            "file_cache": {},
        }
        mcal.save_state(legacy_state)
        t.eq(mcal.tokens_per_percent("claude"), {}, "legacy unguarded claude fit is ignored before collection")
        t.eq(mcal.tokens_per_percent("gemini"), {"5h": 210_000}, "gemini forecast survives claude_basis migration")
        # Even after collect() with null-reset claude snapshots (zero valid pairs), claude stays empty and gemini survives.
        _write_claude_jsonl(mhome / ".claude" / "projects" / "p1" / "s1.jsonl", [{"input_tokens": 50_000}])
        mcal.collect({"claude": AgentQuota("claude", "ok", [QuotaBucket("5h", 80.0, None)], observed_at=clock[0])})
        t.eq(mcal.tokens_per_percent("claude"), {}, "claude stays empty after zero-valid-pair collection")
        t.eq(mcal.tokens_per_percent("gemini"), {"5h": 210_000}, "gemini forecast survives claude empty refit")

    # 5. Counter drop inside Claude promo window preserves promo factor and rejects drop-spanning slope
    bkk = dt.timezone(dt.timedelta(hours=7))
    promos = QuotaCalibrator(F.CODE, home=str(home), now=lambda: dt.datetime(2026, 12, 24, 3, 0, tzinfo=bkk)).load_promos(
        dt.datetime(2026, 12, 24, 3, 0, tzinfo=bkk))
    promo_snaps = [
        snap(1_000_000, 10.0, resets="r1", windows=("5h",), ts="2026-12-24T03:00:00+07:00"),
        snap(3_000_000, 11.0, resets="r1", windows=("5h",), ts="2026-12-24T03:05:00+07:00"),  # promo #1: 2.0M/1%
        snap(2_000_000, 12.0, resets="r1", windows=("5h",), ts="2026-12-24T03:10:00+07:00"),  # drop -> re-anchor
        snap(4_400_000, 13.0, resets="r1", windows=("5h",), ts="2026-12-24T03:15:00+07:00"),  # promo #2: 2.4M/1%
    ]
    pfits = cal._fit_snapshots(promo_snaps, 0.5, clock[0].isoformat(), "claude", promos=promos)
    t.eq(pfits["5h"]["promo"]["n"], 2, "promo fit keeps only the 2 valid non-dropping intervals")
    t.eq(pfits["5h"]["promo"]["tokens_per_percent"], 2_200_000, "promo median excludes counter-drop interval")
    t.eq(pfits["5h"]["promo"]["factor"], 0.5, "promo factor preserved under counter-drop guard")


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
        _check_claude_agy_observations(t, root, home, cal, clock, AgentRegistry, QuotaReader)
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

        _check_claude_usage_parsing(t, agents, AgentRegistry, QuotaReader, home)
        _check_claude_guards(t, root, home, clock, QuotaCalibrator, AgentQuota, QuotaBucket)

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
