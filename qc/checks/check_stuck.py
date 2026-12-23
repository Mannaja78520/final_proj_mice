"""The same QC check failing twice with new code asks a stronger AI (direct chat)."""
import importlib.util
import io
import os
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "tools/stuck.py: second failure after code change prints advisor command once"


def _load_stuck():
    path = F.CODE / "tools" / "stuck.py"
    spec = importlib.util.spec_from_file_location("stuck_under_test", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_run_qc():
    path = F.CODE / "qc" / "run_qc.py"
    spec = importlib.util.spec_from_file_location("run_qc_stuck_test", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(t):
    stuck = _load_stuck()
    tools_dir = str(F.CODE / "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    from limitwatch.agents import AgentRegistry
    from limitwatch.quota import AgentQuota, QuotaBucket

    with tempfile.TemporaryDirectory() as tmp:
        state_file = Path(tmp) / "git" / stuck.STATE_NAME

        # 1. First failure returns nothing and stores state outside the repo.
        r1 = stuck.note("feat/x", ["check_alpha"], "code-1", path=state_file)
        t.eq(r1, [], "first failure does not advise yet")
        t.ok(state_file.is_file(), "state file written to supplied git dir", str(state_file))

        # 2. Rerun with identical code does not count as a second failure.
        r_same = stuck.note("feat/x", ["check_alpha"], "code-1", path=state_file)
        t.eq(r_same, [], "rerun with same code does not count")

        # 3. Another check failing once does not trigger advice.
        r_other = stuck.note("feat/x", ["check_beta"], "code-2", path=state_file)
        t.eq(r_other, [], "different check failing once does not trigger")

        # 4. Second failure of check_alpha with new code triggers once.
        r2 = stuck.note("feat/x", ["check_alpha"], "code-2", path=state_file)
        t.eq(r2, ["check_alpha"], "second failure with new code triggers advice")

        # 5. Third failure with new code does not repeat advice.
        r3 = stuck.note("feat/x", ["check_alpha"], "code-3", path=state_file)
        t.eq(r3, [], "third failure does not repeat advice")

        # 6. Green run clears the branch count (and the advised flag).
        r_ok = stuck.note("feat/x", [], "code-4", path=state_file)
        t.eq(r_ok, [], "green run returns no advice")
        r_again = stuck.note("feat/x", ["check_alpha"], "code-5", path=state_file)
        t.eq(r_again, [], "after green run, failure starts again from 1")
        r_again2 = stuck.note("feat/x", ["check_alpha"], "code-6", path=state_file)
        t.eq(r_again2, ["check_alpha"], "after green run, second failure advises again")
        r_beta = stuck.note("feat/x", ["check_beta"], "code-7", path=state_file)
        t.eq(r_beta, [], "previously failed check_beta also cleared by green run")

        # 7. CI never writes or prints.
        ci_state = Path(tmp) / "ci" / stuck.STATE_NAME
        ci_out = stuck.report(
            ["check_alpha"],
            root=F.CODE,
            env={"CI": "true"},
            branch="feat/ci",
            code="c1",
            path=ci_state,
        )
        t.eq(ci_out, "", "CI produces no output")
        t.ok(not ci_state.exists(), "CI writes no state file", str(ci_state))

        gha_out = stuck.report(
            ["check_alpha"],
            root=F.CODE,
            env={"GITHUB_ACTIONS": "true"},
            branch="feat/ci",
            code="c1",
            path=ci_state,
        )
        t.eq(gha_out, "", "GITHUB_ACTIONS produces no output")
        t.ok(not ci_state.exists(), "GITHUB_ACTIONS writes no state file", str(ci_state))

        # 8. Provider selection: another vendor first, honors on/off and quota.
        ctrl = Path(tmp) / "provider_disabled"
        ctrl.mkdir(parents=True, exist_ok=True)
        reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json", control_dir=ctrl)
        quotas_ok = {
            "codex": AgentQuota("codex", status="ok", buckets=[QuotaBucket("5h", 50.0)]),
            "gemini": AgentQuota("gemini", status="ok", buckets=[QuotaBucket("5h", 50.0)]),
            "claude_agy": AgentQuota("claude_agy", status="ok", buckets=[QuotaBucket("5h", 50.0)]),
            "claude": AgentQuota("claude", status="ok", buckets=[QuotaBucket("5h", 50.0)]),
        }
        p_other = stuck.pick_provider(registry=reg, quotas=quotas_ok, current="codex")
        t.ok(p_other is not None and not reg.same_vendor(p_other, "codex"),
             "prefers another vendor than running AI", str(p_other))

        quotas_low = {
            "codex": AgentQuota("codex", status="ok", buckets=[QuotaBucket("5h", 0.0)]),
            "gemini": AgentQuota("gemini", status="ok", buckets=[QuotaBucket("5h", 50.0)]),
            "claude_agy": AgentQuota("claude_agy", status="ok", buckets=[QuotaBucket("5h", 0.0)]),
            "claude": AgentQuota("claude", status="ok", buckets=[QuotaBucket("5h", 50.0)]),
        }
        p_quota = stuck.pick_provider(registry=reg, quotas=quotas_low, current="claude")
        t.eq(p_quota, "gemini", "skips provider with exhausted quota")

        reg.set_enabled("gemini", False)
        p_off = stuck.pick_provider(registry=reg, quotas=quotas_low, current="claude")
        t.eq(p_off, "claude", "skips disabled provider and falls back to enabled one")

        # 9. All AIs off -> honest fallback message, <= 3 lines, keeps task-file note.
        reg.set_enabled("codex", False)
        reg.set_enabled("claude", False)
        msg_none = stuck.advice(["check_alpha"], registry=reg, quotas=quotas_ok, current="codex")
        lines_none = msg_none.splitlines()
        t.ok(len(lines_none) <= 3, "all-off advice is at most 3 lines", msg_none)
        t.contains(msg_none, "No AI advisor is enabled", "all-off message explains why")
        t.contains(msg_none, "task file", "all-off message mentions task file")

        # 10. Normal advice message contains exact ready command, <= 3 lines, task-file note.
        reg.set_enabled("gemini", True)
        msg = stuck.advice(["check_alpha"], registry=reg, quotas=quotas_ok, current="codex")
        lines = msg.splitlines()
        t.ok(len(lines) <= 3, "advice is at most 3 lines", msg)
        t.contains(msg, "python tools/ai_advisor.py --provider gemini --ask", "advice prints ready advisor command")
        t.contains(msg, "wrong idea", "advice asks to record wrong idea")
        t.contains(msg, "task file", "advice mentions task file")

        # 11. run_qc.py --quiet lets all 3 advice lines through.
        R = _load_run_qc()
        screen, log = io.StringIO(), Path(tmp) / "quiet.log"
        q = R._Quiet(screen, log)
        q.write("\n" + msg + "\n")
        q.close()
        shown = screen.getvalue()
        for idx, line in enumerate(lines, 1):
            t.contains(shown, line, f"quiet filter shows stuck line {idx}")
