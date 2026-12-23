#!/usr/bin/env python3
"""Start a Gemini (Antigravity `agy`) job that is saved as a named conversation in project "mice".

    python tools/gemini_dispatch.py --tier hard --cwd <repo>/.staging/<task> --log .local/gemini-x.log "Read CLAUDE.md ..."
    python tools/gemini_dispatch.py --tier simple --cwd <repo>/.staging/<task> --log .local/gemini-x.log "Check log ..."

Headless jobs default to accept-edits mode; unapproved commands fail closed.
Authorized managed jobs may pass --skip-permissions to enable agy's permission
bypass. MICE_GEMINI_SETTINGS accepts an absolute JSON settings file in either mode.
  --project mice   the conversation is saved in the agy project "mice"; `agy conversations list`, `agy -r <id>` or
                   `agy --continue` resume it (the Gemini counterpart of the Codex app list)
  --add-dir <cwd>  scopes the workspace to the task worktree
  --tier simple|hard  reads model/effort from config/ai_model_tiers.json (simple=gemini-helium-low, hard=gemini-4-neon-medium)
The prompt may not hold a double quote (agy truncates it silently): they are turned into single quotes here.
Run it detached. Standard library only. Safety rules stay in the prompt text (CLAUDE.md).
"""
# agy's background updater re-runs itself with no console, which opens a visible window (caught 2026-12-18).
__import__("os").environ.setdefault("AGY_CLI_DISABLE_AUTO_UPDATE", "true")
import argparse
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

from limitwatch import model_choice
from limitwatch.agents import managed_provider_enabled
from limitwatch.direct_gate import enter

TIERS_PATH = Path(__file__).resolve().parent.parent / "config" / "ai_model_tiers.json"

RULES = ("Safety (CLAUDE.md): work only in your worktree and your own temp folders; never edit friend repos beyond what the task file allows, "
         "never touch Kittifirst or APOE, never delete outside your own files, never URDF/SolidWorks originals; one timing benchmark at a time "
         "through .local/perf/BENCH_LOCK in the main repo folder; keep your handoff task file current at every step. ")

DENIAL_MARKERS = (
    "headless mode cannot prompt for",
    "auto-denied",
    "permissions.allow in settings.json",
)


def is_permission_denied(text):
    low = (text or "").lower()
    return any(marker in low for marker in DENIAL_MARKERS)


def _pump(src, dst, denied_flag):
    try:
        for line in src:
            if is_permission_denied(line):
                denied_flag[0] = True
            dst.write(line)
            dst.flush()
    finally:
        src.close()


def run_agy(cmd, cwd, out_stream=None, err_stream=None):
    """Run agy while streaming stdout/stderr and failing closed if a headless tool is denied."""
    out_dst = out_stream or sys.stdout
    err_dst = err_stream or sys.stderr
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    denied = [False]
    t_out = threading.Thread(target=_pump, args=(proc.stdout, out_dst, denied), daemon=True)
    t_err = threading.Thread(target=_pump, args=(proc.stderr, err_dst, denied), daemon=True)
    t_out.start()
    t_err.start()
    rc = proc.wait()
    t_out.join()
    t_err.join()
    if rc == 0 and denied[0]:
        return 1
    return rc


def resolve_model_effort(tier=None, model=None, effort=None, config_path=None):
    cfg_path = Path(config_path) if config_path else TIERS_PATH
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    provider = model_choice.apply("gemini", data["gemini"])
    chosen_tier = tier or provider["default_tier"]
    tiers = provider["tiers"]
    if chosen_tier not in tiers:
        raise ValueError(f"Unknown gemini tier {chosen_tier!r}; expected one of {sorted(tiers)}")
    spec = tiers[chosen_tier]
    resolved_model = model or spec["model"]
    resolved_effort = effort
    if not resolved_effort and model:
        for suffix in ("low", "medium", "high"):
            if model.endswith("-" + suffix):
                resolved_effort = suffix
                break
    return resolved_model, (resolved_effort or spec["effort"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", required=True)
    ap.add_argument("--log", default="")
    ap.add_argument("--tier", choices=("simple", "normal", "hard", "architect"), default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--project", default="mice")
    ap.add_argument("--skip-permissions", action="store_true",
                    help="allow agy to run managed headless tools without interactive approval")
    ap.add_argument("--read-only", action="store_true", help="a question or review: no lease, no file changes")
    ap.add_argument("prompt")
    a = ap.parse_args()
    if a.read_only and a.skip_permissions:
        ap.error("--read-only cannot be used with --skip-permissions")
    if not managed_provider_enabled(Path(__file__).resolve().parents[1], "gemini"):
        raise SystemExit("gemini is disabled by the user")
    a.tier = enter(Path(__file__).resolve().parents[1], a.cwd, "gemini", a.tier, a.read_only, a.model)
    settings = os.environ.get("MICE_GEMINI_SETTINGS", "").strip()
    if settings and (not Path(settings).is_absolute() or not Path(settings).is_file()):
        ap.error("MICE_GEMINI_SETTINGS must name an existing absolute settings file")
    if a.prompt == "-":                      # long hand-over briefs come on stdin
        a.prompt = " ".join(sys.stdin.buffer.read().decode("utf-8").split())
    model, effort = resolve_model_effort(tier=a.tier, model=a.model, effort=a.effort)
    # no --log: the caller already captures this process (the watcher's own job log)
    out, err = None, None
    if a.log:
        Path(a.log).parent.mkdir(parents=True, exist_ok=True)
        out = open(a.log, "w", encoding="utf-8")
        try:
            err = open(a.log + ".err", "w", encoding="utf-8")
        except Exception:
            out.close()
            raise
    cmd = ["agy", "--mode", "plan" if a.read_only else "accept-edits", "--project", a.project, "--add-dir", a.cwd, "--model", model, "--effort", effort]
    if a.skip_permissions:
        cmd.append("--dangerously-skip-permissions")
    if settings:
        cmd.extend(["--settings", settings])
    cmd += ["-p",
           RULES + a.prompt.replace('"', "'")]
    try:
        rc = run_agy(cmd, a.cwd, out_stream=out, err_stream=err)
    finally:
        if out:
            out.close()
        if err:
            err.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
