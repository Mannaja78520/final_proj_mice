"""Tiered AI model routing stays in config/ai_model_tiers.json, dispatchers, and rules.

User order (2026-12-02, ai-model-tiers-1202; effort of hard work changed by the user 2026-12-23):
- Codex: simple -> gpt-6-luna (low/medium), normal -> gpt-6.1-terra, hard -> gpt-6.2-sol (high, was medium)
- Gemini: simple -> gemini-helium-low (low), hard -> gemini-4-neon-high (high, was neon-medium)
- Simple and normal never default to high or xhigh; hard and architect start at high, never xhigh.
- CLAUDE.md, AGENTS.md, and GEMINI.md all carry the tiered model & limit-takeover rule.
"""
import importlib.util
import json
import sys
import qc as F

AREA = "tools"
TITLE = "tiered AI model routing stays in config, dispatchers, and generated rules"

FORBIDDEN_DEFAULT_EFFORTS = ("high", "xhigh", "extra-high")


def _load_mod(name, rel_path):
    path = F.CODE / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _gemini_routes(t, registry, gemini, adv):
    from unittest.mock import patch

    def invoke(entry, argv):
        with patch.object(sys, "argv", argv[1:]):
            try:
                entry()
            except SystemExit as e:
                return e.code

    for tier, model, effort in (("simple", "gemini-helium-low", "low"), ("normal", "gemini-helium-medium", "medium"),
                                ("hard", "gemini-4-neon-high", "high"), ("architect", "gemini-4-neon-high", "high")):
        argv = registry.format_argv("gemini", "tier_dispatch", cwd=".", log="", tier=tier, prompt="work")
        with patch.object(gemini, "managed_provider_enabled", return_value=True), \
             patch.object(gemini, "enter", return_value=tier), patch.object(gemini, "run_agy", return_value=0) as run:
            t.eq(invoke(gemini.main, argv), 0, tier + " worker launches")
            cmd = run.call_args.args[0]
            t.eq([cmd[cmd.index(k) + 1] for k in ("--mode", "--model", "--effort")],
                 ["accept-edits", model, effort], tier + " Gemini worker argv")
            t.eq(registry.resolve_tier("gemini", tier), (model, effort), tier + " Gemini tracking")

    for section, model in (("plan", "gemini-4-carbon-high"), ("review", "gemini-4-neon-high")):
        argv = registry.format_argv("gemini", section, cwd=".", prompt="read")
        with patch.object(adv, "subprocess") as proc, patch.object(type(registry), "enabled", return_value=True), patch.object(adv, "_open_task", return_value=None) as opened, \
             patch.object(sys, "stdout"):
            run = proc.run
            run.return_value.returncode, run.return_value.stdout = 0, "ok"
            t.eq(invoke(adv.main, argv), 0, section + " CLI runs")
            cmd = run.call_args.args[0]
            t.eq([cmd[cmd.index(k) + 1] for k in ("--mode", "--model", "--effort")],
                 ["plan", model, "high"], section + " read-only argv")
            if section == "plan":
                invoke(adv.main, [arg for arg in argv if arg != "--raw"])
                t.ok(not opened.called, "planning never answers a failed attempt")

    carbon = "gemini-4-carbon-high"
    newer = "gemini-4.1-carbon-high"
    with patch.object(gemini.model_choice, "load", return_value={"gemini": {carbon: newer}}), \
         patch.object(gemini, "managed_provider_enabled", return_value=True), patch.object(gemini, "enter") as enter, \
         patch.object(gemini, "run_agy") as run, patch.object(sys, "stderr"):
        for model in (carbon, newer):
            t.eq(invoke(gemini.main, ["python", "dispatch", "--cwd", ".", "--model", model, "work"]), 2,
                 "explicit planning model refused: " + model)
        t.ok(not enter.called and not run.called, "no lease or launch for a planner model override")


def run(t):
    cfg_path = F.CODE / "config" / "ai_model_tiers.json"
    t.ok(cfg_path.is_file(), "config/ai_model_tiers.json exists", str(cfg_path))
    data = json.loads(cfg_path.read_text(encoding="utf-8"))

    for provider in ("codex", "gemini"):
        t.ok(provider in data, "config defines %s" % provider, "missing key")
        tiers = data[provider].get("tiers", {})
        t.ok("simple" in tiers and "hard" in tiers,
             "%s defines simple and hard tiers" % provider,
             "got: %s" % sorted(tiers))
        for tier_name in ("simple", "normal"):
            eff = str(tiers[tier_name].get("effort", "")).lower()
            t.ok(eff not in FORBIDDEN_DEFAULT_EFFORTS,
                 "%s %s tier does not default to high/xhigh" % (provider, tier_name),
                 "got effort=%r" % eff)
        for tier_name in ("hard", "architect"):
            if tier_name in tiers:
                t.eq(tiers[tier_name].get("effort"), "high", "%s %s tier starts at high" % (provider, tier_name))

    codex = _load_mod("mice_codex_dispatch", "tools/codex_dispatch.py")
    gemini = _load_mod("mice_gemini_dispatch", "tools/gemini_dispatch.py")

    t.eq(codex.resolve_model_effort(tier="simple", config_path=cfg_path),
         ("gpt-6-luna", "low"), "codex simple tier resolves to gpt-6-luna low")
    t.eq(codex.resolve_model_effort(tier="hard", config_path=cfg_path),
         ("gpt-6.2-sol", "high"), "codex hard tier resolves to gpt-6.2-sol high")
    t.eq(codex.resolve_model_effort(config_path=cfg_path),
         ("gpt-6.1-terra", "medium"), "direct codex CLI default is normal; managed tasks require an assessed tier")
    t.eq(codex.resolve_model_effort(tier="simple", effort="medium", config_path=cfg_path),
         ("gpt-6-luna", "medium"), "codex explicit effort override works")

    t.eq(gemini.resolve_model_effort(tier="simple", config_path=cfg_path),
         ("gemini-helium-low", "low"), "gemini simple tier resolves to gemini-helium-low low")
    t.eq(gemini.resolve_model_effort(tier="hard", config_path=cfg_path),
         ("gemini-4-neon-high", "high"), "gemini hard tier resolves to gemini-4-neon-high high")
    t.eq(gemini.resolve_model_effort(config_path=cfg_path),
         ("gemini-helium-medium", "medium"), "direct Gemini CLI default is normal; managed tasks require an assessed tier")
    t.eq(gemini.resolve_model_effort(tier="simple", model="gemini-helium-medium", effort="medium", config_path=cfg_path),
         ("gemini-helium-medium", "medium"), "gemini explicit model/effort override works")
    t.eq(gemini.resolve_model_effort(model="gemini-4-neon-medium", config_path=cfg_path),
         ("gemini-4-neon-medium", "medium"), "gemini explicit model infers medium effort")
    t.eq(gemini.resolve_model_effort(model="gemini-4-neon-high", config_path=cfg_path),
         ("gemini-4-neon-high", "high"), "gemini explicit model infers high effort")
    agents_data = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    gem_work = agents_data["agents"]["gemini"]["models"]["work"]
    t.ok(not gem_work.endswith("-high"),
         "ai_agents.json gemini work model does not default to -high", gem_work)
    t.eq(agents_data["agents"]["claude"]["models"]["work"], "sonnet",
         "ai_agents.json claude work model defaults to sonnet, not opus")

    for provider in ("codex", "gemini"):
        t.ok("normal" in data[provider]["tiers"], "%s defines a normal tier (3 tiers)" % provider, "missing normal")
        t.eq(data[provider].get("advisor_tier"), "hard", "%s advisor is the hard tier" % provider)
    sys.path.insert(0, str(F.CODE / "tools"))
    from limitwatch.agents import AgentRegistry
    registry = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
    for provider, wrapper in (("codex", codex), ("gemini", gemini)):
        for tier in data[provider]["tiers"]:
            t.eq(registry.resolve_tier(provider, tier), wrapper.resolve_model_effort(tier=tier, config_path=cfg_path),
                 "%s %s telemetry resolves the same request as its dispatch wrapper" % (provider, tier))
    claude_efforts = agents_data["agents"]["claude"]["tier_efforts"]
    t.eq([claude_efforts[x] for x in ("simple", "normal", "hard", "architect")], ["low", "medium", "high", "high"],
         "Claude hard and architect start at high, simple and normal below")
    for tier, model in agents_data["agents"]["claude"]["tier_models"].items():
        effort = agents_data["agents"]["claude"]["tier_efforts"][tier]
        t.eq(registry.resolve_tier("claude", tier), (model, effort), "Claude %s configured request" % tier)
    t.eq(registry.resolve_tier("codex", "missing"), (None, None), "unconfigured tier does not guess a request")
    # User 2027-01-01: the first managed try of hard work runs at medium; planning, advisors and a failed try at high.
    from limitwatch.roles import Roles
    import handoff_lease as L
    for agent in ("codex", "claude"):
        for tier in ("hard", "architect"):
            t.eq((registry.launch_effort(agent, tier, False), registry.launch_effort(agent, tier, True)),
                 ("medium", "high"), "%s %s: first try medium, after a failed try high" % (agent, tier))
        for tier in ("simple", "normal"):
            t.eq(registry.launch_effort(agent, tier, False), registry.tier_effort(agent, tier),
                 "%s %s keeps its own effort" % (agent, tier))
    t.eq((registry.launch_effort("gemini", "hard", False), registry.launch_effort("gemini", "hard", True)),
         ("high", "high"), "Gemini keeps its approved effort")
    t.eq({registry.launch_effort("claude_agy", tier, True) for tier in ("hard", "architect")}, {"medium"},
         "a failed try does not raise the small Claude AGY pool")
    for agent in ("codex", "claude"):
        first_argv = registry.format_argv(agent, "tier_dispatch", cwd=".", log="l", prompt="p", tier="hard",
                                          tier_effort=registry.launch_effort(agent, "hard", False))
        retry_argv = registry.format_argv(agent, "tier_dispatch", cwd=".", log="l", prompt="p", tier="hard",
                                          tier_effort=registry.launch_effort(agent, "hard", True))
        t.eq((first_argv[first_argv.index("--effort") + 1], retry_argv[retry_argv.index("--effort") + 1]),
             ("medium", "high"), "%s tier_dispatch receives medium on first try and high after failure" % agent)
    t.eq(codex.resolve_model_effort(tier="hard", effort="medium", config_path=cfg_path), ("gpt-6.2-sol", "medium"),
         "Codex keeps the hard model and takes the phase effort")
    import os, pathlib, tempfile
    from unittest import mock
    with tempfile.TemporaryDirectory() as alias_tmp:
        choice_file = pathlib.Path(alias_tmp) / "model_choice.json"
        choice_file.write_text(json.dumps({"codex": {"gpt-6.2-sol": "gpt-6.3-alias"}}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"MICE_MODEL_CHOICE": str(choice_file)}):
            t.eq(codex.resolve_model_effort(tier="hard", effort="medium", config_path=cfg_path),
                 ("gpt-6.3-alias", "medium"), "Codex preserves configured model alias under phase effort")
    plan = registry.format_argv("claude", "plan", prompt="p")
    t.eq(plan[plan.index("--effort") + 1], "high", "Claude planner asks for high")
    roles = Roles()
    t.ok(roles.full_effort(L.Task("p", "# p\n\nRole: planner\n")), "Role: planner requires full effort")
    t.ok(not roles.full_effort(L.Task("i", "# i\n\nRole: implementer\n"))
         and not roles.full_effort(L.Task("n", "# n\n\nTier: hard\n")),
         "implementation tasks do not force full effort on first try")
    adv = _load_mod("mice_ai_advisor", "tools/ai_advisor.py")
    for provider, flag in (("codex", "read-only"), ("gemini", "plan")):
        cmd = adv.build_cmd(provider, "q", ".")
        t.ok(flag in cmd, "%s advisor command is read-only" % provider, str(cmd))
    claude_cmd = adv.build_cmd("claude", "q", ".")
    claude_tier = "architect" if registry.resolve_tier("claude", "architect")[0] else "hard"
    claude_model, claude_effort = registry.resolve_tier("claude", claude_tier)
    t.ok("--permission-mode" in claude_cmd and "plan" in claude_cmd and claude_model in claude_cmd
         and claude_effort in claude_cmd, "Claude advisor uses configured tier and read-only plan mode", str(claude_cmd))
    src = (F.CODE / "tools/ai_advisor.py").read_text(encoding="utf-8")
    t.ok("shell=" not in src, "the advisor starts no shell (cmd.exe cut every question after line 1)", "shell= is back")
    t.ok("do not run shell commands" in claude_cmd[-1], "Claude advisor prompt preserves read-only restriction", str(claude_cmd))
    t.ok("gpt-6.2-sol" in adv.build_cmd("codex", "q", "."), "codex advisor uses the hard model", "wrong model")
    _gemini_routes(t, registry, gemini, adv)
    gem_adv_cmd = adv.build_cmd("gemini", "q", ".")
    t.ok("gemini-4-neon-high" in gem_adv_cmd and "high" in gem_adv_cmd,
         "gemini advisor uses gemini-4-neon-high (high)", str(gem_adv_cmd))

    t.ok("do not run shell commands" in adv.build_cmd("gemini", "q", ".")[-1],
         "the advisor is told not to run commands (print mode refuses them and prints nothing)")
    t.ok(adv.exit_code(0, " \n") == 1 and adv.exit_code(0, "ok") == 0 and adv.exit_code(3, "x") == 3,
         "an empty advisor answer is reported as a failure")
    import contextlib, io, subprocess
    from unittest import mock
    raw = io.BytesIO()
    pipe = io.TextIOWrapper(raw, encoding="cp1252")
    done = subprocess.CompletedProcess([], 0, "go \u2192 \u0e44\u0e1b", "")
    with mock.patch.object(adv.subprocess, "run", return_value=done), mock.patch.object(adv.sys, "argv",
                           ["x", "--provider", "codex", "--ask", "q"]), contextlib.redirect_stdout(pipe):
        try:
            adv.main()
            code = None
        except SystemExit as e:
            code = e.code
        except UnicodeError as e:
            code = str(e)
        pipe.flush()
    t.ok(code == 0 and "\u2192".encode() in raw.getvalue(), "an answer with an arrow or Thai survives a cp1252 pipe", str(code))

    for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
        text = (F.CODE / name).read_text(encoding="utf-8", errors="replace")
        for needle in ("config/ai_model_tiers.json", "classify", "architect", "capability"):
            t.ok(needle in text, "%s mentions %s" % (name, needle), "missing from %s" % name)
