#!/usr/bin/env python3
"""Ask the top-tier model of an AI for advice (Opus-advisor pattern for Codex and Gemini).

    python tools/ai_advisor.py --provider codex  --ask "Which lock fits here? ..." [--cwd <dir>]
    python tools/ai_advisor.py --provider gemini --ask "..."

Cheap workers (simple / normal tier) call this ONLY for a hard decision or an important review (user 2026-12-09).
The advisor reads and answers; it never edits files (codex `-s read-only`, agy `--mode plan`). It uses the provider's
`advisor_tier` from config/ai_model_tiers.json, so the model name lives in one place. Answer is printed to stdout.
Ask one narrow question with the facts it needs; the answer is capped by the line budget in the prompt.
"""
# agy's background updater re-runs itself with no console, which opens a visible window (caught 2026-12-18).
__import__("os").environ.setdefault("AGY_CLI_DISABLE_AUTO_UPDATE", "true")
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
LINES = 25


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_cmd(provider, question, cwd, lines=LINES, raw=False, plan=False):
    """Return the read-only advisor command for a provider (pure, so QC can test it)."""
    clean_q = question.replace(chr(34), chr(39))
    if raw:
        prompt = clean_q
    else:
        prompt = f"{clean_q} Answer as an advisor in at most {lines} lines: recommendation first, then why. Do not edit files. "
        prompt += "In a review report only findings you are over 80% sure of, merge repeats, and say approve when the diff is clean. "
        prompt += "Read files with your file tools only; do not run shell commands (none can be approved here)."
    if provider == "codex":
        mod = _load("codex_dispatch")
        model, effort = _advisor_model_effort(provider, mod)
        return ["node", mod.codex_js(), "exec", "-m", model, "-c", f"model_reasoning_effort={effort}",
                "-s", "read-only", "--skip-git-repo-check", "-C", cwd, prompt]
    if provider == "claude":
        from limitwatch.agents import AgentRegistry
        registry = AgentRegistry.load(HERE.parent / "config" / "ai_agents.json")
        model, effort = registry.resolve_tier("claude", "architect")
        if not model:
            model, effort = registry.resolve_tier("claude", "hard")
        if not model or not effort:
            raise ValueError("Claude advisor requires a configured model and effort")
        return [registry.get("claude")["cli"], "-p", "--model", model, "--effort", effort,
                "--permission-mode", "plan", prompt]
    from limitwatch.agents import AgentRegistry
    registry = AgentRegistry.load(HERE.parent / "config" / "ai_agents.json")
    spec = registry.get(provider)
    if not spec or spec.get("cli") != "agy":
        raise ValueError("Unknown advisor provider: " + provider)
    planner = registry.model_tiers[provider].get("planner") if plan else None
    if planner:
        from limitwatch import model_choice
        model, effort = model_choice.apply(provider, planner["model"]), planner["effort"]
    else:
        model, effort = _advisor_model_effort(provider, _load("gemini_dispatch"))
    return ["agy", "--mode", "plan", "--add-dir", cwd, "--model", model, "--effort", effort, "-p", prompt]


def child_env(env):
    """Tells the repo's Stop hook (tools/end_guard.py) that this session cannot push. Without it the hook asked
    about unpushed commits and the reply to that replaced the advice (2026-12-23)."""
    return dict(env, MICE_ADVISOR="1")


def exit_code(returncode, answer):
    """An empty answer is a failure: agy exits 0 and prints nothing when it was refused a tool (2026-12-10)."""
    return returncode or (0 if answer.strip() else 1)


def _advisor_tier(provider):
    import json
    cfg = json.loads((HERE.parent / "config" / "ai_model_tiers.json").read_text(encoding="utf-8"))
    return cfg[provider].get("advisor_tier", "hard")


def _advisor_model_effort(provider, mod):
    """Use explicit `advisor` model/effort in config/ai_model_tiers.json when set, else `advisor_tier`."""
    import json
    cfg = json.loads((HERE.parent / "config" / "ai_model_tiers.json").read_text(encoding="utf-8"))
    from limitwatch import model_choice
    adv = model_choice.apply(provider, cfg[provider].get("advisor") or {})
    extra = {"agent": provider} if provider != "codex" else {}
    if adv.get("model"):
        return adv["model"], adv.get("effort") or mod.resolve_model_effort(model=adv["model"], **extra)[1]
    return mod.resolve_model_effort(tier=cfg[provider].get("advisor_tier", "hard"), **extra)


def _provider_choices():
    from limitwatch.agents import AgentRegistry
    cfg_path = HERE.parent / "config" / "ai_agents.json"
    if cfg_path.is_file():
        return tuple(AgentRegistry.load(cfg_path).ids())
    return ("codex", "gemini", "claude", "claude_agy")


def with_tried(question, files=(), error="", raw=False, root=None):
    """The question with what was tried before on these files / this error above it (tools/worked.py).
    Only when --files or --error is given and not --raw (plan/split send exact prompts); never fails the ask."""
    if raw or not (files or error):
        return question
    try:
        sys.path.insert(0, str(HERE))
        import worked
        tried = worked.advice(root or HERE.parent, files, error)
    except Exception:                                                            # noqa: BLE001 - advice is optional
        tried = ""
    return tried + "\n\n" + question if tried else question


def _open_task(cwd):
    """The task file of the branch in `cwd` when failed tries are open there (tools/escalate.py), else None."""
    sys.path.insert(0, str(HERE))
    import escalate
    top = escalate._git(cwd, "rev-parse", "--show-toplevel")
    path = escalate.task_of((escalate._git(cwd, "rev-parse", "--abbrev-ref", "HEAD") or "").strip(), top.strip()) if top else None
    return path if path and escalate.open_tries(path.read_text(encoding="utf-8")) else None


def with_failed(question, tried):
    """The question with the failed tries of this task above it, so that the advisor does not repeat them."""
    tries = ["- " + x[4] for x in tried]
    return "Already tried here and failed, do not repeat it:\n" + "\n".join(tries) + "\n\n" + question


def write_answered(path, tried, provider, registry, cmd, now):
    """The answer is the proof that a stronger AI looked: another vendor, or a stronger model than the one that failed.
    `tried`: the failed tries it was told. One that failed while it was thinking is not answered by it."""
    import escalate
    tier = "architect" if provider == "claude" else _advisor_tier(provider)          # as build_cmd picks it
    how = "%s answered as advisor, model %s" % (provider, cmd[cmd.index("--model" if "--model" in cmd else "-m") + 1])
    try:
        for _ in range(3):
            before = path.read_bytes()
            text = before.decode("utf-8")
            if escalate.open_tries(text) != tried or not escalate.better(text, provider, tier, registry):
                return False
            after = escalate.stronger(text, provider, how, now, tier).encode("utf-8")
            if path.read_bytes() == before:                # else somebody wrote in the task meanwhile: start from theirs
                path.write_bytes(after)
                return True
    except FileNotFoundError:                              # the task was closed while the advisor was thinking
        pass
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=_provider_choices(), required=True)
    ap.add_argument("--ask", required=True)
    ap.add_argument("--cwd", default=str(HERE.parent))
    ap.add_argument("--lines", type=int, default=LINES)
    ap.add_argument("--plan", action="store_true", help="use the read-only split planner, never answer failed tries")
    ap.add_argument("--raw", action="store_true", help="send prompt without the advisor line-budget wrapper (used by plan/split)")
    ap.add_argument("--files", nargs="*", default=[], help="repo files the question is about: what was tried there goes above it")
    ap.add_argument("--error", default="", help="the error text: earlier tries on the same error go above the question")
    a = ap.parse_args()
    # a piped Windows stdout is cp1252: an arrow or Thai in the answer crashed the whole call (2026-12-10)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from limitwatch.agents import AgentRegistry
    from limitwatch.worktrees import main_worktree
    registry = AgentRegistry.load(HERE.parent / "config" / "ai_agents.json",
                                  main_worktree(HERE.parent) / "_out" / "ai_watch" / "provider_disabled")
    if not registry.enabled(a.provider):
        raise SystemExit("%s is disabled by the user; enable it before requesting advice" % a.provider)
    task = None if a.raw or a.plan else _open_task(a.cwd)
    if task:
        import escalate
        tried = escalate.open_tries(task.read_text(encoding="utf-8"))
    question = with_tried(a.ask, a.files, a.error, a.raw or a.plan, a.cwd)
    cmd = build_cmd(a.provider, with_failed(question, tried) if task else question, a.cwd, lines=a.lines, raw=a.raw, plan=a.plan)
    # Never through a shell: cmd.exe ends the command at the first new line, so Gemini got line 1 of every question
    # (found 2026-12-24), and it acts on & | > in the text.
    cmd[0] = shutil.which(cmd[0]) or cmd[0]
    r = subprocess.run(cmd, cwd=a.cwd, env=child_env(os.environ), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    sys.stdout.write(r.stdout)
    code = exit_code(r.returncode, r.stdout)
    if code:
        sys.stderr.write(r.stderr[-500:] or "the advisor gave no answer; ask a narrower question\n")
    elif task and task.is_file():
        import datetime
        if not write_answered(task, tried, a.provider, registry, cmd, datetime.datetime.now().astimezone()):
            sys.stderr.write("the failed tries stay open: this AI is not stronger than the one that failed, or one more try failed meanwhile\n")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
