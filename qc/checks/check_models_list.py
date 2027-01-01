"""tools/check_models.py reports a missing, new or unreadable model list correctly (user 2026-12-19).

Uses a saved listing and temp files only: no agy call, no real .local data.
"""
import importlib.util
import json
import tempfile
from pathlib import Path
import qc as F

AREA = "tools"
TITLE = "daily model-list check finds missing and new model ids"



def run(t):
    spec = importlib.util.spec_from_file_location("check_models_mod", F.CODE / "tools" / "check_models.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ids = sorted(mod.configured_ids())
    t.ok(len(ids) >= 3, "config holds gemini ids", repr(ids))
    LISTING = "".join("%s\tName\n" % i for i in ids)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        listing, state, report = tmp / "list.txt", tmp / "known.json", tmp / "report.md"
        args = ["--list", str(listing), "--state", str(state), "--report", str(report), "--quiet"]
        listing.write_text(LISTING, encoding="utf-8")
        t.eq(mod.main(args), 0, "all configured ids offered -> exit 0")
        t.ok(state.exists() and report.exists(), "state and report written", "no files")
        listing.write_text(LISTING.replace(ids[0], ids[0] + "-gone"), encoding="utf-8")
        t.eq(mod.main(args), 1, "a configured id removed -> exit 1")
        t.contains(report.read_text(encoding="utf-8"), "MISSING", "report names the missing id")
        listing.write_text("", encoding="utf-8")
        t.eq(mod.main(args), 2, "empty listing -> exit 2")
    check_update(t, mod)


def check_update(t, mod):
    """--update takes a newer model only after its test passes, and skips an AI that is OFF."""
    t.ok("plan-1" in mod.configured_models({}, {"planner": {"model": "plan-1"}}),
         "model discovery keeps the separate planner")
    seen = []
    mod.run_cli = lambda argv, timeout=180: seen.append(argv) or (0, '{"modelUsage": {"claude-x-1": {}}}')
    t.eq(mod.claude_resolve("x"), "claude-x-1", "the Claude probe reads the model id the CLI used")
    t.ok({"--safe-mode", "--strict-mcp-config", "--tools"} <= set(seen[0]), "the Claude probe loads no rules or tools",
         repr(seen[0]))
    t.eq(mod.newest("gemini-4-neon-medium", ["gemini-4.1-neon-medium", "gemini-4.1-neon-high", "gemini-3-neon-medium"]),
         ["gemini-4.1-neon-medium"], "newer = same family and effort, higher version")
    t.eq(mod.newest("gpt-6.2-sol", ["gpt-6.3-astra", "gpt-6.2-sol"], "gpt-astra"), ["gpt-6.3-astra"],
         "follow moves a tier to the named family")
    agents = {"agents": {
        "a": {"models": {"work": "a-1-big"}, "discover": {"kind": "command", "argv": ["x"]}, "ping": {"argv": ["x"]}},
        "off": {"models": {"work": "b-1"}, "discover": {"kind": "command", "argv": ["x"]}, "ping": {"argv": ["x"]}}}}
    answers = {"a-3-big": False, "a-2-big": True}
    mod.list_models = lambda discover: ["a-1-big", "a-2-big", "a-3-big"]
    mod.test_model = lambda spec, model: answers[model]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "off_flags").mkdir()
        (tmp / "off_flags" / "off").touch()
        choice = tmp / "model_choice.json"
        out = mod.update(choice_path=choice, agents=agents, tiers={}, control_dir=tmp / "off_flags")
        picked = json.loads(choice.read_text(encoding="utf-8"))
        t.eq(picked.get("a"), {"a-1-big": "a-2-big"}, "the newest model that passes is chosen")
        t.ok("off" not in picked and "- off: skipped (OFF)" in out, "an AI that is OFF is not called", repr(out))
        t.eq(mod.model_choice.swap(agents["agents"]["a"]["models"], picked["a"]), {"work": "a-2-big"},
             "the choice is laid over the config")
        mod.list_models = lambda discover: ["a-1-big"]
        mod.update(choice_path=choice, agents=agents, tiers={}, control_dir=tmp / "off_flags")
        t.eq(json.loads(choice.read_text(encoding="utf-8"))["a"], {}, "a model that disappears falls back to config")
