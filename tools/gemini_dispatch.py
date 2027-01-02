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
  --tier simple|normal|hard|architect  reads model/effort from config/ai_model_tiers.json
agy runs with --output-format stream-json. The log still holds only the plain answer text; the model and token
counts agy reports go to <log>.usage.json (no file = agy reported none).
The prompt may not hold a double quote (agy truncates it silently): they are turned into single quotes here.
Run it detached. Standard library only. Safety rules stay in the prompt text (CLAUDE.md).
"""
# agy's background updater re-runs itself with no console, which opens a visible window (caught 2026-12-18).
__import__("os").environ.setdefault("AGY_CLI_DISABLE_AUTO_UPDATE", "true")
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

from limitwatch import model_choice
from limitwatch.activity import ActivityTracker, write_atomic_json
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


class AgyStream:
    """Turn agy's stream-json events into the plain answer text, and keep what agy reports about the run."""

    def __init__(self, dst, err, usage_path=None, activity_path=None, started_at=None):
        self.dst, self.err = dst, err
        self.usage_path, self.activity_path = usage_path, activity_path
        self.started_at = started_at
        self.tracker = ActivityTracker(fmt="agy_stream", started_at=started_at)
        self.model = self.usage = self.final_usage = self.status = None
        self.step_usage = {}
        self.denied, self.step, self.at_line_start = [], None, True
        self.answered = False       # answer text arrived; a stray line agy prints does not count

    def _write(self, text):
        if text:
            self.dst.write(text)
            self.dst.flush()
            self.at_line_start = text.endswith("\n")

    def _end_line(self):
        if not self.at_line_start:
            self._write("\n")

    def _sum_step_usage(self):
        if not self.step_usage:
            return None
        keys = ("input_tokens", "output_tokens", "thinking_tokens", "cache_read_tokens", "total_tokens")
        summed = {}
        for k in keys:
            if any(k in u for u in self.step_usage.values()):
                summed[k] = sum(int(u.get(k) or 0) for u in self.step_usage.values())
        return summed or None

    def _flush_sidecars(self):
        if self.activity_path:
            try:
                write_atomic_json(self.activity_path, self.tracker.to_public_dict())
            except OSError:
                pass
        if self.usage_path and (self.model or self.usage):
            try:
                self.save(self.usage_path)
            except OSError:
                pass

    def feed(self, line):
        """True when the line was an agy event; any other line is the caller's to pass on."""
        if not line.lstrip().startswith("{"):
            return False
        try:
            row = json.loads(line)
        except ValueError:
            return False
        kind = row.get("event") if isinstance(row, dict) else None
        body = row.get(kind) if isinstance(kind, str) else None
        if not isinstance(body, dict):
            return False
        self.tracker.feed_obj(row)
        if kind == "init":
            self.model = body.get("model") or self.model
        elif kind == "step_update":
            if isinstance(body.get("usage"), dict):
                self.step_usage[body.get("step_index")] = body["usage"]
                self.usage = self.final_usage or self._sum_step_usage()
            if body.get("step_type") == "agent_response" and body.get("text_delta"):
                if self.step not in (None, body.get("step_index")):
                    self._end_line()
                self.step = body.get("step_index")
                self._write(body["text_delta"])
                self.answered = True
        elif kind == "result":
            self.status = body.get("status")
            self.final_usage = body.get("usage") if isinstance(body.get("usage"), dict) else None
            self.usage = self.final_usage or self._sum_step_usage()
            self.denied = body.get("denied_actions") or []
            if not self.answered and body.get("response"):
                self._end_line()
                self._write(body["response"])
                self.answered = True
            self._end_line()
            if body.get("error"):
                self.err.write("agy error: %s\n" % body["error"])
            if self.denied:
                self.err.write("agy refused: %s\n" % json.dumps(self.denied, ensure_ascii=False))
            self.err.flush()
        self._flush_sidecars()
        return True

    def save(self, path):
        if path and (self.model or self.usage):
            payload = {"model": self.model, "usage": self.usage}
            if self.started_at:
                payload["started_at"] = self.started_at
            write_atomic_json(path, payload)


def _pump_events(src, stream, denied_flag):
    try:
        for line in src:
            if stream.feed(line):
                continue
            if is_permission_denied(line):
                denied_flag[0] = True
            stream._write(line)
    finally:
        src.close()


def _pump(src, dst, denied_flag):
    try:
        for line in src:
            if is_permission_denied(line):
                denied_flag[0] = True
            dst.write(line)
            dst.flush()
    finally:
        src.close()


def run_agy(cmd, cwd, out_stream=None, err_stream=None, usage_path=None, read_only=False,
            activity_path=None, started_at=None):
    """Run agy while streaming stdout/stderr and failing closed if a headless tool is denied.

    A read-only question may still answer after one refused command, so there only a refusal with no answer fails."""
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
    stream = AgyStream(out_dst, err_dst, usage_path=usage_path, activity_path=activity_path, started_at=started_at)
    t_out = threading.Thread(target=_pump_events, args=(proc.stdout, stream, denied), daemon=True)
    t_err = threading.Thread(target=_pump, args=(proc.stderr, err_dst, denied), daemon=True)
    t_out.start()
    t_err.start()
    rc = proc.wait()
    t_out.join()
    t_err.join()
    stream.save(usage_path)
    if activity_path:
        try:
            write_atomic_json(activity_path, stream.tracker.to_public_dict())
        except OSError:
            pass
    refused = denied[0] or (stream.denied and not (read_only and stream.answered))
    if rc == 0 and (refused or stream.status == "ERROR"):
        return 1
    return rc


def resolve_model_effort(tier=None, model=None, effort=None, config_path=None, agent="gemini"):
    cfg_path = Path(config_path) if config_path else TIERS_PATH
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    provider = model_choice.apply(agent, data[agent])
    chosen_tier = tier or provider["default_tier"]
    tiers = provider["tiers"]
    if chosen_tier not in tiers:
        raise ValueError(f"Unknown {agent} tier {chosen_tier!r}; expected one of {sorted(tiers)}")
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
    ap.add_argument("--agent", default="gemini")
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
    if not managed_provider_enabled(Path(__file__).resolve().parents[1], a.agent):
        raise SystemExit(f"{a.agent} is disabled by the user")
    if a.model:
        # Check before enter() can take a lease. Only the explicit read-only planner uses this model.
        config = json.loads(TIERS_PATH.read_text(encoding="utf-8"))
        for provider, settings in config.items():
            planner = (settings.get("planner") or {}).get("model")
            if planner and a.model in (planner, model_choice.apply(provider, planner)):
                ap.error("planning model reserved for ai_advisor.py --plan")
    a.tier = enter(Path(__file__).resolve().parents[1], a.cwd, a.agent, a.tier, a.read_only, a.model)
    settings = os.environ.get("MICE_GEMINI_SETTINGS", "").strip()
    if settings and (not Path(settings).is_absolute() or not Path(settings).is_file()):
        ap.error("MICE_GEMINI_SETTINGS must name an existing absolute settings file")
    if a.prompt == "-":                      # long hand-over briefs come on stdin
        a.prompt = " ".join(sys.stdin.buffer.read().decode("utf-8").split())
    model, effort = resolve_model_effort(tier=a.tier, model=a.model, effort=a.effort, agent=a.agent)
    # no --log: the caller already captures this process (the watcher's own job log)
    out, err, usage_path, activity_path = None, None, None, None
    started_at = os.environ.get("MICE_AI_ATTEMPT_STARTED_AT") or dt.datetime.now(dt.timezone.utc).isoformat()
    if a.log:
        Path(a.log).parent.mkdir(parents=True, exist_ok=True)
        usage_path = Path(a.log + ".usage.json")
        activity_path = Path(a.log + ".activity.json")
        usage_path.unlink(missing_ok=True)     # never report the last run's numbers for this one
        activity_path.unlink(missing_ok=True)
        out = open(a.log, "w", encoding="utf-8")
        try:
            err = open(a.log + ".err", "w", encoding="utf-8")
        except Exception:
            out.close()
            raise
    cmd = ["agy", "--mode", "plan" if a.read_only else "accept-edits", "--project", a.project, "--add-dir", a.cwd, "--model", model, "--effort", effort,
           "--output-format", "stream-json"]
    if a.skip_permissions:
        cmd.append("--dangerously-skip-permissions")
    if settings:
        cmd.extend(["--settings", settings])
    cmd += ["-p",
           RULES + a.prompt.replace('"', "'")]
    try:
        rc = run_agy(cmd, a.cwd, out_stream=out, err_stream=err, usage_path=usage_path, read_only=a.read_only,
                     activity_path=activity_path, started_at=started_at)
    finally:
        if out:
            out.close()
        if err:
            err.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
