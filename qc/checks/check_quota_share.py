"""Quota-surplus work sharing, Antigravity Claude pool (claude_agy), and promo-aware calibration.

Fakes only (temp dirs, fake clocks, fake quota/Popen/git). Never starts a real AI or watcher.
Covers:
- share.surplus / share.rank: sooner reset wins at equal percent, longest known window governs,
  unknown data never beats negative known surplus, idle AI wins over busy, expired reset ignored,
  ties break by caller prefer_order(tier) rather than registry order;
- claude_agy pool: config order & tiers, gemini_dispatch --agent, ai_advisor model resolution,
  jobs.parse_token_usage, agy_usage caching, resolve("agy") -> gemini and resolve("claude") -> claude;
- vendor independence both ways (claude <-> claude_agy) in AgentRegistry, plan_gate, and web_look;
- provider switches: claude OFF stops claude_agy, claude_agy OFF leaves claude ON;
- config/ai_promos.json and QuotaCalibrator: no mixing across offer boundaries, same-kind vs
  converted estimate with explicit source/basis, immediate boundary switch in estimate/format_line,
  expired and malformed entries logged once without crashing.
"""
import datetime as dt
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "Quota-surplus ranking, claude_agy vendor/switch rules, and promo-aware calibration"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
BKK = dt.timezone(dt.timedelta(hours=7))
UTC = dt.timezone.utc


class _FakeProc:
    _n = 7000

    def __init__(self):
        _FakeProc._n += 1
        self.pid = _FakeProc._n

    def poll(self):
        return None


def _check_surplus_and_rank(t, now):
    from limitwatch import share
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.quota import AgentQuota, QuotaBucket
    from limitwatch.reset_time import ResetClock

    # 1. Quota that resets sooner wins at equal percent
    sooner = QuotaBucket("5h", 50.0, now + dt.timedelta(hours=1))   # 20% time left -> +30 surplus
    later = QuotaBucket("5h", 50.0, now + dt.timedelta(hours=4))    # 80% time left -> -30 surplus
    t.ok(round(share.surplus(sooner, now)) == 30 and round(share.surplus(later, now)) == -30,
         "surplus = left_percent minus percent of window time left",
         repr((share.surplus(sooner, now), share.surplus(later, now))))
    q_soon = AgentQuota("gemini", "ok", [sooner], observed_at=now)
    q_late = AgentQuota("codex", "ok", [later], observed_at=now)
    t.ok(share.rank("gemini", q_soon, {}, now) < share.rank("codex", q_late, {}, now),
         "quota that resets sooner wins at equal percent")

    # 2. Longest known window governs; falls back to 5h when week reset is unknown
    q_week_hi = AgentQuota("a", "ok", [
        QuotaBucket("5h", 20.0, now + dt.timedelta(hours=4)),       # -60
        QuotaBucket("week", 80.0, now + dt.timedelta(days=1)),      # 80 - 14.3 = +65.7
    ], observed_at=now)
    q_week_lo = AgentQuota("b", "ok", [
        QuotaBucket("5h", 95.0, now + dt.timedelta(minutes=30)),    # +85
        QuotaBucket("week", 30.0, now + dt.timedelta(days=6)),      # 30 - 85.7 = -55.7
    ], observed_at=now)
    t.ok(share.rank("a", q_week_hi, {}, now) < share.rank("b", q_week_lo, {}, now),
         "longest known window (week) governs over 5h")
    q_no_week_reset = AgentQuota("c", "ok", [
        QuotaBucket("week", 90.0, None),
        QuotaBucket("5h", 80.0, now + dt.timedelta(hours=1)),       # +60
    ], observed_at=now)
    t.ok(share.rank("c", q_no_week_reset, {}, now) < share.rank("b", q_week_lo, {}, now),
         "falls back to 5h surplus when week reset_at is unknown")

    # 3. Unknown data NEVER wins, even against negative known surplus
    q_neg = AgentQuota("codex", "ok", [QuotaBucket("week", 20.0, now + dt.timedelta(days=5.6))], observed_at=now)  # -60
    q_no_reset = AgentQuota("claude", "ok", [QuotaBucket("week", 95.0, None)], observed_at=now)
    q_unknown = AgentQuota("gemini", "unknown")
    t.ok(share.surplus(QuotaBucket("week", 95.0, None), now) is None, "missing reset_at gives None surplus")
    t.eq(share.surplus(QuotaBucket("week", 100.0, None), now), 0.0, "an untouched window (100%, no reset yet) is on pace")
    behind = AgentQuota("gemini", status="ok", buckets=[QuotaBucket("week", 75.0, now + dt.timedelta(days=6, hours=20))])
    untouched = AgentQuota("claude_agy", status="ok", buckets=[QuotaBucket("week", 100.0, None)])
    t.ok(share.rank("claude_agy", untouched, {}, now) < share.rank("gemini", behind, {}, now),
         "an untouched pool gets work before an AI that is ahead of its pace")
    t.ok(share.surplus(QuotaBucket("custom", 95.0, now + dt.timedelta(hours=1)), now) is None,
         "unknown window length gives None surplus")
    t.ok(share.rank("codex", q_neg, {}, now) < share.rank("claude", q_no_reset, {}, now),
         "negative known surplus beats unknown surplus even with higher percent")
    t.ok(share.rank("codex", q_neg, {}, now) < share.rank("gemini", q_unknown, {}, now),
         "negative known surplus beats unknown quota status")
    t.ok(share.rank("codex", q_neg, {}, now) < share.rank("gemini", None, {}, now),
         "negative known surplus beats None quota")

    # 4. Expired reset returns None and never wins over live quota
    exp_bucket = QuotaBucket("5h", 99.0, now - dt.timedelta(minutes=1))
    t.eq(share.surplus(exp_bucket, now), None, "expired reset gives None surplus")
    t.eq(share.surplus(QuotaBucket("5h", 99.0, now), now), None, "reset at exact now gives None surplus")
    q_exp = AgentQuota("claude", "ok", [exp_bucket], observed_at=now)
    t.ok(share.rank("codex", q_neg, {}, now) < share.rank("claude", q_exp, {}, now),
         "expired reset never wins over active quota")

    # 5. Idle AI wins over busy AI even when busy AI has larger surplus
    t.ok(share.rank("codex", q_late, {"gemini": 1}, now) < share.rank("gemini", q_soon, {"gemini": 1}, now),
         "idle AI wins over busy AI regardless of surplus")

    # 6. Tie-break preserves caller order (prefer_order(tier)), not registry order
    free = ["codex", "gemini", "claude_agy", "claude"]
    winner = min(free, key=lambda a: share.rank(a, None, {}, now))
    t.eq(winner, "codex", "equal rank tie-breaks by caller prefer_order, not registry order (claude first)")

    # 7. End-to-end auto_dispatch uses share.rank (sooner reset beats prefer_order)
    cfg = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="qc_share_disp_") as d:
        root = Path(d)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "t1.md").write_text(
            "# t1\n\nOwner: \nConversation: \nLease-until: \nStatus: doing\nQueue: auto\nTier: normal\n"
            "Updated: 2026-12-24 02:00 +0700\nBranch: claude/t1\nLast commit: aaaa1111\n\n## Next\n1. go\n",
            encoding="utf-8",
        )
        reg = AgentRegistry(cfg)
        state = {"limited": {}}
        pinger = AgentPinger(reg, ResetClock({}), root, state, now=lambda: now)
        qmap = {
            "codex": AgentQuota("codex", "ok", [QuotaBucket("5h", 50.0, now + dt.timedelta(hours=4))], observed_at=now),
            "gemini": AgentQuota("gemini", "ok", [QuotaBucket("5h", 50.0, now + dt.timedelta(hours=4))], observed_at=now),
            "claude_agy": AgentQuota("claude_agy", "ok", [QuotaBucket("5h", 50.0, now + dt.timedelta(hours=1))], observed_at=now),
            "claude": AgentQuota("claude", "ok", [QuotaBucket("5h", 50.0, None)], observed_at=now),
        }

        class FakeQR:
            def read_all(self, _at=None):
                return qmap

        disp = LeaseDispatcher(
            reg, pinger, root, state, now=lambda: now, quota_reader=FakeQR(),
            popen_fn=lambda argv, **kw: _FakeProc(),
            git_fn=lambda *a: (1, "", "") if a[:2] == ("merge-base", "--is-ancestor") else (0, "", ""),
        )
        got = disp.auto_dispatch(now)
        t.eq(got, [("auto_dispatch", "t1", "claude_agy", "normal")],
             "auto_dispatch picks claude_agy whose equal quota resets sooner")


def _check_claude_agy_and_vendor_rules(t, now):
    import ai_advisor
    import gemini_dispatch
    import handoff_lease as L
    import plan_gate
    import skill_use
    import web_look
    from limitwatch.agents import AgentRegistry
    from limitwatch.jobs import parse_token_usage

    reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
    spec = reg.get("claude_agy")
    t.ok(spec is not None and spec.get("vendor") == "claude" and spec.get("cli") == "agy"
         and spec.get("max_parallel") == 1,
         "claude_agy configured with vendor=claude, cli=agy, max_parallel=1", repr(spec))
    t.eq(spec.get("usage", {}).get("group"), "Claude and GPT models", "claude_agy reads Claude and GPT models pool")
    t.ok(reg.fallback_candidates().index("gemini") < reg.fallback_candidates().index("claude_agy")
         < reg.fallback_candidates().index("claude"),
         "claude_agy placed after gemini and before claude in fallback_order", repr(reg.fallback_candidates()))
    for tier in ("simple", "normal", "hard", "architect"):
        order = reg.prefer_order(tier)
        t.ok(order.index("gemini") < order.index("claude_agy") < order.index("claude"),
             "claude_agy placed after gemini and before claude in tier_prefer[%s]" % tier, repr(order))

    # Tiers, gemini_dispatch --agent, ai_advisor
    t.eq(gemini_dispatch.resolve_model_effort(tier="simple", agent="claude_agy"),
         ("claude-sonnet-5-5-low", "low"), "claude_agy simple uses sonnet low")
    t.eq(gemini_dispatch.resolve_model_effort(tier="normal", agent="claude_agy"),
         ("claude-sonnet-5-5-medium", "medium"), "claude_agy normal uses sonnet medium")
    t.eq(gemini_dispatch.resolve_model_effort(tier="hard", agent="claude_agy"),
         ("claude-opus-5-5-medium", "medium"), "claude_agy hard uses opus medium")
    t.eq(gemini_dispatch.resolve_model_effort(tier="architect", agent="claude_agy"),
         ("claude-opus-5-5-medium", "medium"), "claude_agy architect uses opus medium")
    adv_cmd = ai_advisor.build_cmd("claude_agy", "check this", ".")
    t.ok(adv_cmd[0] == "agy" and "claude-opus-5-5-medium" in adv_cmd and "medium" in adv_cmd,
         "ai_advisor resolves claude_agy model (not gemini fallback)", repr(adv_cmd))

    # resolve("agy") -> gemini and resolve("claude") -> claude regardless of dict order
    t.eq(reg.resolve("agy"), "gemini", "resolve('agy') gives gemini")
    t.eq(reg.resolve("claude"), "claude", "resolve('claude') gives claude")
    t.eq(reg.resolve("claude_agy"), "claude_agy", "resolve('claude_agy') gives claude_agy")
    rev_cfg = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    rev_cfg["agents"] = dict(reversed(list(rev_cfg["agents"].items())))
    rev_reg = AgentRegistry(rev_cfg)
    t.eq(rev_reg.resolve("agy"), "gemini", "resolve('agy') still gives gemini when claude_agy comes first")
    t.eq(rev_reg.resolve("claude"), "claude", "resolve('claude') still gives claude when claude_agy comes first")

    # Vendor rule BOTH ways (claude <-> claude_agy)
    t.ok(reg.same_vendor("claude", "claude_agy") and reg.same_vendor("claude_agy", "claude"),
         "claude and claude_agy are the same vendor both ways")
    t.ok(not reg.same_vendor("claude_agy", "gemini") and not reg.same_vendor("claude_agy", "codex"),
         "claude_agy is a different vendor from gemini and codex")
    t.ok(not reg.takes("claude_agy", "reviewer", "claude") and not reg.takes("claude", "reviewer", "claude_agy"),
         "claude and claude_agy may never independently review each other")
    t.ok(reg.takes("claude_agy", "reviewer", "codex") and reg.takes("gemini", "reviewer", "claude_agy"),
         "cross-vendor reviews with claude_agy remain allowed")
    t.eq(L.vendor("claude_agy"), "claude", "handoff_lease.vendor maps claude_agy to claude")

    # web_look and plan_gate enforce vendor rule
    wr_cl = web_look.reviewers("claude")
    wr_ca = web_look.reviewers("claude_agy")
    t.ok(wr_cl.index("gemini") < wr_cl.index("claude_agy") and wr_cl.index("codex") < wr_cl.index("claude_agy"),
         "web_look puts other vendors before claude_agy when claude authored", repr(wr_cl))
    t.ok(wr_ca.index("gemini") < wr_ca.index("claude") and wr_ca.index("codex") < wr_ca.index("claude"),
         "web_look puts other vendors before claude when claude_agy authored", repr(wr_ca))

    with tempfile.TemporaryDirectory(prefix="qc_pg_vendor_") as d:
        root = Path(d)
        tpath = root / "handoff" / "tasks" / "demo.md"
        tpath.parent.mkdir(parents=True)
        tpath.write_text("# demo\n\n## Goal\nCheck vendor rule.\n\n## Doing now\n"
                         "Edit tools/demo.py and verify with qc/checks/check_demo.py.\n", encoding="utf-8")
        asked = []

        def fake_ask(who, prompt, _root):
            asked.append(who)
            return "ok\nVERDICT: APPROVE" if who == "claude" else ""

        plan_gate.review("demo", by="claude_agy", root=root, ask=fake_ask)
        t.ok(asked[:2] == ["codex", "gemini"], "plan_gate asks other vendors before same-vendor claude", repr(asked))
        t.contains(tpath.read_text(encoding="utf-8"), "writer's own AI",
                   "plan_gate marks claude reviewing claude_agy as writer's own vendor")

    # skill_use and jobs.parse_token_usage for claude_agy
    missing, note = skill_use.unopened(["token-thrift"], None, owner="claude_agy:123")
    t.ok(missing == [] and "agy" in note.lower(), "skill_use treats claude_agy as agy log owner", repr((missing, note)))
    with tempfile.TemporaryDirectory(prefix="qc_agy_usage_") as d:
        log = Path(d) / "run.log"
        log.write_text("done\n", encoding="utf-8")
        Path(str(log) + ".usage.json").write_text(
            json.dumps({"model": "claude-opus-5-5-medium", "usage": {"input_tokens": 100, "output_tokens": 25}}) + "\n",
            encoding="utf-8",
        )
        u = parse_token_usage("claude_agy", log_path=log)
        t.eq((u["status"], u["actual_model"], u["input_tokens"], u["output_tokens"]),
             ("reported", "claude-opus-5-5-medium", 100, 25),
             "jobs.parse_token_usage reads agy usage.json for claude_agy")

    # Switch rules: claude OFF stops claude_agy; claude_agy OFF leaves claude ON
    with tempfile.TemporaryDirectory(prefix="qc_switch_") as d:
        sreg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json", control_dir=Path(d) / "off")
        t.ok(sreg.enabled("claude") and sreg.enabled("claude_agy"), "both claude and claude_agy start ON")
        sreg.set_enabled("claude", False)
        t.ok(not sreg.enabled("claude") and not sreg.enabled("claude_agy"),
             "turning claude OFF also stops claude_agy")
        sreg.set_enabled("claude", True)
        t.ok(sreg.enabled("claude") and sreg.enabled("claude_agy"),
             "turning claude back ON restores claude_agy")
        sreg.set_enabled("claude_agy", False)
        t.ok(sreg.enabled("claude") and not sreg.enabled("claude_agy"),
             "claude_agy can be switched OFF alone without stopping claude")


def _check_promos_and_calibration(t):
    from limitwatch.calibration import QuotaCalibrator
    from limitwatch.quota import AgentQuota, QuotaBucket

    promos_file = F.CODE / "config" / "ai_promos.json"
    t.ok(promos_file.is_file(), "config/ai_promos.json exists", str(promos_file))

    with tempfile.TemporaryDirectory(prefix="qc_promos_") as d:
        root = Path(d) / "repo"
        home = Path(d) / "home"
        (root / "config").mkdir(parents=True)
        shutil.copy2(F.CODE / "config" / "ai_calibration.default.json", root / "config" / "ai_calibration.default.json")
        shutil.copy2(promos_file, root / "config" / "ai_promos.json")

        # 1. Shipped offer parses cleanly with no warnings, active on Dec 24, inactive after Jan 4
        warns = []
        during = dt.datetime(2026, 12, 24, 3, 0, tzinfo=BKK)
        cal = QuotaCalibrator(root, home=str(home), now=lambda: during, log_fn=warns.append)
        promos = cal.load_promos(during)
        t.ok(len(promos) == 1 and promos[0]["agent"] == "claude" and promos[0]["factor"] == 0.5 and not warns,
             "real config/ai_promos.json parses Claude 0.5 offer cleanly", repr((promos, warns)))
        t.ok(cal._promo_at(promos, "claude", "5h", during) is not None
             and cal._promo_at(promos, "claude", "week", during) is not None,
             "Claude offer applies to both 5h and week during window")
        after = dt.datetime(2027, 1, 4, 8, 0, tzinfo=BKK)
        t.ok(cal._promo_at(promos, "claude", "5h", after) is None,
             "Claude offer ends at 2027-01-04 07:00 +0700")

        # 2. Samples across the start of an offer are NOT mixed
        # Normal: 1.0M tok / 1% (3 samples before Dec 22 02:00 +0700)
        # Boundary pair: 01:50 -> 02:10 spans offer start with bogus ratio 5.0M / 1% -> MUST be ignored!
        # Promo: 2.0M tok / 1% (1 sample inside offer -> too few, so promo estimate converts normal * 2 = 2.0M)
        cl_file = home / ".claude" / "projects" / "p1" / "s1.jsonl"
        cl_file.parent.mkdir(parents=True)
        reset_5h = dt.datetime(2026, 12, 22, 6, 0, tzinfo=BKK)

        def set_tokens(total):
            cl_file.write_text(json.dumps({"type": "assistant", "message": {
                "model": "claude-sonnet", "usage": {"input_tokens": total}
            }}) + "\n", encoding="utf-8")

        clock = [dt.datetime(2026, 12, 22, 1, 10, tzinfo=BKK)]
        cal2 = QuotaCalibrator(root, home=str(home), now=lambda: clock[0], log_fn=warns.append)

        steps = [
            (dt.datetime(2026, 12, 22, 1, 10, tzinfo=BKK), 1_000_000, 90.0),
            (dt.datetime(2026, 12, 22, 1, 20, tzinfo=BKK), 2_000_000, 89.0),   # normal #1: 1.0M/1%
            (dt.datetime(2026, 12, 22, 1, 30, tzinfo=BKK), 3_000_000, 88.0),   # normal #2: 1.0M/1%
            (dt.datetime(2026, 12, 22, 1, 40, tzinfo=BKK), 4_000_000, 87.0),   # normal #3: 1.0M/1%
            (dt.datetime(2026, 12, 22, 2, 10, tzinfo=BKK), 9_000_000, 86.0),   # crosses start: MUST NOT be fitted
            (dt.datetime(2026, 12, 22, 2, 20, tzinfo=BKK), 11_000_000, 85.0),  # promo #1: 2.0M/1%
        ]
        st = None
        for ts, tok, left in steps:
            clock[0] = ts
            set_tokens(tok)
            qmap = {"claude": AgentQuota("claude", "ok", [QuotaBucket("5h", left, reset_5h)], observed_at=ts)}
            st = cal2.collect(qmap)

        by_kind = st["fits_by_kind"]["claude"]["5h"]
        t.eq((by_kind["normal"]["n"], by_kind["normal"]["tokens_per_percent"]), (3, 1_000_000),
             "normal samples before offer start stay clean (3 samples at 1.0M/1%)")
        t.eq((by_kind["promo"]["n"], by_kind["promo"]["tokens_per_percent"]), (1, 2_000_000),
             "cross-boundary pair is not fitted; promo has only its 1 in-offer sample (2.0M/1%)")

        # Inside offer with only 1 promo sample vs 3 normal -> converts normal by 1/0.5 = 2x and says so
        est_conv = cal2.estimate("claude", "5h", state=st, now=dt.datetime(2026, 12, 22, 2, 30, tzinfo=BKK))
        t.ok(est_conv["tokens_per_percent"] == 2_000_000 and est_conv["basis"] == "converted_from_normal"
             and "from normal" in est_conv["source"],
             "inside offer with few promo samples converts normal fit and says so", repr(est_conv))

        # Immediate switch WITHOUT calling collect() when clock passes offer end (2027-01-04 07:00 +0700)
        line_in = cal2.format_line("claude", state=st, now=dt.datetime(2026, 12, 22, 2, 30, tzinfo=BKK))
        line_out = cal2.format_line("claude", state=st, now=after)
        t.ok("2.00M/1%" in line_in and "from normal" in line_in,
             "format_line shows converted promo rate during offer", line_in)
        t.ok("1.00M/1%" in line_out and "from normal" not in line_out,
             "format_line switches immediately back to normal rate after offer ends without collect()", line_out)

        # Add 2 more promo samples (total 3 at 2.4M/1%) -> inside offer uses promo samples directly
        for ts, tok, left in (
            (dt.datetime(2026, 12, 22, 2, 30, tzinfo=BKK), 13_400_000, 84.0),  # promo #2: 2.4M/1%
            (dt.datetime(2026, 12, 22, 2, 40, tzinfo=BKK), 15_800_000, 83.0),  # promo #3: 2.4M/1%
        ):
            clock[0] = ts
            set_tokens(tok)
            st = cal2.collect({"claude": AgentQuota("claude", "ok", [QuotaBucket("5h", left, reset_5h)], observed_at=ts)})
        est_promo = cal2.estimate("claude", "5h", state=st, now=dt.datetime(2026, 12, 22, 3, 0, tzinfo=BKK))
        t.ok(est_promo["tokens_per_percent"] == 2_400_000 and est_promo["basis"] == "promo"
             and "promo" in est_promo["source"],
             "inside offer with >=3 promo samples uses promo fit directly and says so", repr(est_promo))

        # After offer ends, collect() still keeps Dec promo snapshots separate (never mixes into normal)
        clock[0] = after
        st_after = cal2.collect()
        t.eq(st_after["fits_by_kind"]["claude"]["5h"]["normal"]["tokens_per_percent"], 1_000_000,
             "refitting after offer expiry keeps historical promo snapshots out of normal fit")

        # Outside offer with 0 normal samples and 3 promo samples -> converts promo * factor
        promo_only = {"fits_by_kind": {"claude": {"5h": {"promo": {
            "tokens_per_percent": 2_400_000, "p25": 2_000_000, "p75": 2_600_000,
            "n": 3, "source": "snapshots", "factor": 0.5,
        }}}}}
        est_from_promo = cal2.estimate("claude", "5h", state=promo_only, now=after)
        t.ok(est_from_promo["tokens_per_percent"] == 1_200_000 and est_from_promo["basis"] == "converted_from_promo"
             and "from promo" in est_from_promo["source"],
             "outside offer with no normal samples converts promo fit by factor and says so", repr(est_from_promo))

        # 3. Expired and malformed promos file: logged once, never crashes
        exp_logs = []
        cal_exp = QuotaCalibrator(root, home=str(home), now=lambda: after, log_fn=exp_logs.append)
        cal_exp.load_promos(after)
        cal_exp.load_promos(after)
        t.eq(len(exp_logs), 1, "expired offer logs exactly one line")

        bad_json = root / "config" / "bad_promos.json"
        bad_json.write_text("{not valid json", encoding="utf-8")
        bad_logs = []
        cal_bad = QuotaCalibrator(root, home=str(home), now=lambda: during, promos_path=bad_json, log_fn=bad_logs.append)
        t.eq(cal_bad.load_promos(during), [], "malformed JSON promos file is ignored without crashing")
        t.eq(len(bad_logs), 1, "malformed JSON promos file logs one line")

        bad_entry = root / "config" / "bad_entry.json"
        bad_entry.write_text(json.dumps({"promos": [
            {"agent": "claude", "from": "bad-date", "until": "2027-01-01 00:00 +0700", "factor": 0.5},
            {"agent": "claude", "from": "2026-12-22 02:00 +0700", "until": "2027-01-04 07:00 +0700", "factor": 0},
            {"agent": "codex", "from": "2026-12-22 02:00 +0700", "until": "2027-01-04 07:00 +0700", "factor": 0.5},
        ]}), encoding="utf-8")
        entry_logs = []
        cal_entry = QuotaCalibrator(root, home=str(home), now=lambda: during, promos_path=bad_entry, log_fn=entry_logs.append)
        got_entries = cal_entry.load_promos(during)
        t.ok(len(got_entries) == 1 and got_entries[0]["agent"] == "codex" and len(entry_logs) == 2,
             "malformed entries are skipped with one log line each while valid entries survive",
             repr((got_entries, entry_logs)))


def _check_round_fits(t, now):
    from limitwatch.calibration import GEMINI_BASIS
    from limitwatch import share, token_budget as TB
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.quota import AgentQuota, QuotaBucket
    from limitwatch.reset_time import ResetClock

    def sample_usage(new):
        return {"status": "reported", "source": "agy_json", "input_tokens": new,
                "cached_input_tokens": 0, "output_tokens": 0}

    rows = [{"task": "old%d" % n, "agent": "gemini", "tier": "normal", "usage": sample_usage(2_000_000)} for n in range(3)]
    t.eq(TB.round_tokens(rows, "gemini", "normal"), 2_000_000, "a usual round comes from recorded tokens")
    t.eq(TB.round_tokens(rows[:2], "gemini", "normal"), None, "too little history gives no estimate")
    t.eq(TB.round_tokens(rows, "codex", "normal"), None, "another AI's history is not used")
    codex_rows = [
        {"task": "repeated", "agent": "codex", "tier": "hard", "usage": {
            **sample_usage(new + cached), "source": "codex_rollout", "cached_input_tokens": cached, "output_tokens": out}}
        for new, cached, out in ((55_078, 1_043_724, 5_722), (164_835, 19_356_018, 46_134), (123_381, 7_113_508, 22_592))
    ]
    diverse_rows = codex_rows + codex_rows[:2] + [
        dict(codex_rows[0], task=task) for task in ("independent1", "independent2")
    ]
    t.eq(TB.round_tokens(diverse_rows, "codex", "hard"), 7_259_481,
         "repeated rounds contribute one typical round for their task")

    low = AgentQuota("gemini", "ok", [QuotaBucket("5h", 30.0, now + dt.timedelta(hours=2))], observed_at=now)
    t.ok(not share.fits(low, {"5h": 40.0}, 3.0, now), "a round bigger than what is left does not fit")
    t.ok(share.fits(low, {"5h": 10.0}, 3.0, now), "a small round fits")
    t.ok(share.fits(low, {}, 3.0, now) and share.fits(None, {"5h": 40.0}, 3.0, now), "unknown data never blocks")
    full = AgentQuota("gemini", "ok", [QuotaBucket("5h", 95.0, now + dt.timedelta(hours=2))], observed_at=now)
    t.ok(share.fits(full, {"5h": 140.0}, 3.0, now), "an almost full window starts even a very big round")

    cfg = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="qc_share_fit_") as d:
        root = Path(d)
        (root / "handoff" / "tasks").mkdir(parents=True)
        (root / "handoff" / "tasks" / "t1.md").write_text(
            "# t1\n\nOwner: \nStatus: doing\nQueue: auto\nTier: normal\nUpdated: 2026-12-24 02:00 +0700\n"
            "Branch: claude/t1\nLast commit: aaaa1111\n\n## Next\n1. go\n", encoding="utf-8")
        reg = AgentRegistry(cfg)
        state = {"limited": {}}
        order = [a for a in reg.prefer_order("normal")]
        qmap = {a: AgentQuota(a, "ok", [QuotaBucket("5h", 30.0, now + dt.timedelta(hours=1))], observed_at=now)
                for a in order}

        class FakeQR:
            def read_all(self, _at=None):
                return qmap

        events = []
        disp = LeaseDispatcher(
            reg, AgentPinger(reg, ResetClock({}), root, state, now=lambda: now), root, state, now=lambda: now,
            quota_reader=FakeQR(), popen_fn=lambda argv, **kw: _FakeProc(), event_fn=events.append,
            git_fn=lambda *a: (1, "", "") if a[:2] == ("merge-base", "--is-ancestor") else (0, "", ""))
        disp.round_need = lambda agent, tier, at: {"5h": 50.0}
        t.eq(disp.auto_dispatch(now), [], "no AI can hold the round: the task waits")
        t.ok(any(s.startswith("WAIT_QUOTA t1:") for s in events), "ordinary wait is reported")
        disp.round_need = lambda agent, tier, at: {"5h": 50.0} if agent != order[-1] else {"5h": 5.0}
        got = disp.auto_dispatch(now)
        t.eq([(g[1], g[2]) for g in got], [("t1", order[-1])], "the task goes to the AI that can hold the round")

    # The real round_need, from files on disk; only one AI and no history of its launch is faked.
    with tempfile.TemporaryDirectory(prefix="qc_share_need_") as d:
        root = Path(d)
        local = root / ".local" / "ai_watch"
        local.mkdir(parents=True)
        usage = local / "token_usage.jsonl"
        usage.write_text("".join(json.dumps(r) + "\n" for r in rows + codex_rows), encoding="utf-8")
        events = []
        disp = LeaseDispatcher(
            AgentRegistry(cfg), AgentPinger(AgentRegistry(cfg), ResetClock({}), root, {"limited": {}}, now=lambda: now),
            root, {"limited": {}}, now=lambda: now, popen_fn=lambda argv, **kw: _FakeProc(),
            git_fn=lambda *a: (0, "", ""), event_fn=events.append)
        fits = {
            "gemini": {"5h": {"normal": {"tokens_per_percent": 100_000, "n": 5}},
                       "week": {"normal": {"tokens_per_percent": 1_000_000, "n": 5}}},
            "codex": {"5h": {"normal": {"tokens_per_percent": 152_654, "n": 94}},
                      "week": {"normal": {"tokens_per_percent": 215_355, "n": 14}}},
        }
        (local / "calibration.json").write_text(json.dumps({"fits_by_kind": fits, "gemini_basis": GEMINI_BASIS}), encoding="utf-8")
        t.eq(disp.round_need("gemini", "normal", now), {"5h": 20.0, "week": 2.0},
             "the need comes from recorded tokens and calibration")
        neon, carbon = "gemini-4-neon-high", "gemini-4-carbon-high"
        with usage.open("a", encoding="utf-8") as f:
            for n, (tier, requested, actual, tokens) in enumerate((
                ("hard", None, "unreported", 500_000), ("hard", neon, neon, 500_000),
                ("architect", neon, "unreported", 500_000), ("architect", carbon, carbon, 13_280_000),
                ("architect", neon, carbon, 13_280_000), ("architect", None, "unreported", 13_280_000),
                ("architect", carbon, "unreported", 13_280_000),
            )):
                f.write(json.dumps(dict(task="route%d" % n, agent="gemini", tier=tier, requested_model=requested,
                                        usage=dict(sample_usage(tokens), actual_model=actual))) + "\n")
        for tier in ("hard", "architect"):
            t.eq(disp.round_need("gemini", tier, now), {"5h": 5.0, "week": 0.5},
                 tier + " forecast pools Neon workers without old Carbon or unknown architect rounds")
        codex_quota = AgentQuota("codex", "ok", [QuotaBucket("5h", 100.0, now + dt.timedelta(hours=5)),
                                                 QuotaBucket("week", 89.0, now + dt.timedelta(days=2))], observed_at=now)
        t.eq(disp.round_need("codex", "hard", now), {}, "three rounds from one task do not support a tier estimate")
        t.ok(disp.round_fits("codex", "hard", codex_quota, now),
             "repeated hard-task history does not block a usable post-reset window")

        with usage.open("a", encoding="utf-8") as f:
            for task in ("independent1", "independent2"):
                f.write(json.dumps(dict(codex_rows[1], task=task)) + "\n")
        next_pass = now + dt.timedelta(seconds=1)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        for name in ("t2", "t3"):
            (tasks / (name + ".md")).write_text(
                "# %s\n\nOwner: \nStatus: doing\nQueue: auto\nTier: hard\n\n## Next\n1. go\n" % name,
                encoding="utf-8")
        ready = {"codex"}
        disp._is_ready = lambda agent, at, quotas=None: agent in ready
        jobs = disp.state["auto_jobs"]
        hard_job = {"task": "t2", "agent": "codex", "tier": "hard"}
        jobs["t2"] = hard_job
        quotas = {"codex": codex_quota}
        with patch("limitwatch.lease_dispatch.heavy_busy", return_value=False):
            codex_quota.buckets[1].left_percent = 100.0
            t.eq(disp.completion._start_next("t2", hard_job, "codex", next_pass, quotas, "RESEND"),
                 [("resend", "t2", "codex", "hard")], "the near-full exception still starts a tracked round")
            disp._procs.pop("t2", None)
            jobs["t2"]["pid"] = None
            codex_quota.buckets[1].left_percent = 89.0
            ready.clear()
            t.eq(disp.completion._start_next("t2", jobs["t2"], "codex",
                 next_pass + dt.timedelta(seconds=1), quotas, "WAKE"), [],
                 "a prior availability wait can precede a quota wait")
            ready.add("codex")
            for seconds in (2, 3):
                t.eq(disp.completion._start_next("t2", jobs["t2"], "codex",
                     next_pass + dt.timedelta(seconds=seconds), quotas, "WAKE"), [],
                     "a supported estimate can still hold a follow-up after the short reset")
            waits = [e for e in events if e.startswith("WAIT_QUOTA t2:")]
            t.eq(len(waits), 1, "report the task's forecast wait once, even after an earlier advisory")
            t.ok(bool(waits) and "week" in waits[0] and "89.0%" in waits[0] and "5h" not in waits[0],
                 "the wait names the blocking weekly window, not the near-full short window")
        t.ok(any(e.startswith("QUOTA_ESTIMATE_OVERSIZED codex hard:") and "128.2% of 5h/90.9% of week" in e for e in events),
             "a successful launch still exposes the oversized forecast and both windows")
        t.eq(sum(e.startswith("QUOTA_ESTIMATE_OVERSIZED codex hard:") for e in events), 1,
             "the same oversized windows produce one advisory across passes")

        def quota(five, week):
            return AgentQuota("gemini", "ok", [QuotaBucket("5h", five, now + dt.timedelta(hours=1)),
                                               QuotaBucket("week", week, now + dt.timedelta(days=2))], observed_at=now)

        def capacity(q, **kw):
            return disp.has_capacity("gemini", now, {"gemini": q}, tier="normal", **kw)

        t.ok(capacity(quota(30.0, 50.0)), "a later round that fits may start")
        t.ok(not capacity(quota(30.0, 4.0)), "one full window blocks even when the other has room")
        t.ok(capacity(quota(30.0, 4.0), check_round=False), "a person's one-shot order skips the size check")
        job = {"task": "t1", "tier": "normal"}
        disp._is_ready = lambda agent, at, quotas=None: True
        t.ok(not disp.completion._free("gemini", job, now, {"gemini": quota(15.0, 50.0)}),
             "a follow-up round waits when it does not fit")
        t.ok(disp.completion._free("gemini", dict(job, one_shot=["gemini"]), now, {"gemini": quota(15.0, 50.0)}),
             "a one-shot follow-up is not held back")
        disp.hold_round("gemini", "normal", now)
        t.ok(not capacity(quota(30.0, 50.0)), "the same pass does not give one quota to two rounds")
        later = now + dt.timedelta(minutes=1)
        t.ok(disp.round_fits("gemini", "normal", quota(30.0, 50.0), later), "the next pass reads the quota again")
        t.ok(not disp.round_fits("gemini", "normal", quota(15.0, 50.0), later), "the next pass still knows the need")
        fits["gemini"]["5h"]["normal"]["tokens_per_percent"] = 20_408
        (local / "calibration.json").write_text(json.dumps({"fits_by_kind": fits, "gemini_basis": GEMINI_BASIS}), encoding="utf-8")
        disp.round_need("gemini", "normal", later + dt.timedelta(seconds=1))
        t.ok(any(e.startswith("QUOTA_ESTIMATE_OVERSIZED gemini normal: 98.0% of 5h") for e in events),
             "a forecast can exceed the full window once it includes the quota floor")
        ready.add("gemini")
        disp._is_ready = lambda agent, at, quotas=None: agent in ready
        jobs["t3"] = dict(hard_job, task="t3")
        with patch("limitwatch.lease_dispatch.heavy_busy", return_value=False):
            t.eq(disp.completion._start_next("t3", jobs["t3"], "codex",
                 later + dt.timedelta(seconds=2), quotas, "WAKE"),
                 [("wake", "t3", "gemini", "hard")], "a fitting fallback still starts")
        t.ok(not any(e.startswith("WAIT_QUOTA t3:") for e in events),
             "a successful fallback emits no quota wait")


def run(t):
    now = dt.datetime(2026, 12, 24, 3, 0, tzinfo=BKK)
    _check_round_fits(t, now)
    _check_surplus_and_rank(t, now)
    _check_claude_agy_and_vendor_rules(t, now)
    _check_promos_and_calibration(t)
