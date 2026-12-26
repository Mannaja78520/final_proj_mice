#!/usr/bin/env python3
"""Start a GPT Codex job that SHOWS UP in the Codex desktop app (project "mice").

`codex exec` jobs are hidden by the app (thread source "exec"). This wrapper runs the
same command, then flips the new thread to the app's own source ("vscode") in
~/.codex/state_5.sqlite so the app lists it under the project whose folder contains
the job's working directory (project "mice" = the mice folder). After the job ends it
also patches the rollout file's first line. A DB backup goes to ~/.codex/backups_visible.

    python tools/codex_dispatch.py --cwd <repo>/.staging/<task> --log .local/codex-x.log "Read CLAUDE.md ..."

Run it detached (PowerShell: Start-Process python -ArgumentList ... -WindowStyle Hidden).
The app may need a restart (or reopening the project) to refresh its list once.
Standard library only. Never edits the user's config.toml.
"""
import argparse, contextlib, datetime, json, os, shutil, sqlite3, subprocess, sys, time
from pathlib import Path

from limitwatch import model_choice
from limitwatch.agents import managed_provider_enabled
from limitwatch.direct_gate import BUSY_CODE, BUSY_MSG, enter, model_tier, one_at_a_time, tasks_of
from limitwatch.worktrees import dispatch_lock

HOME = os.path.expanduser("~/.codex")
DB = HOME + "/state_5.sqlite"
PFX = chr(92) * 2 + "?" + chr(92)  # Windows long-path prefix
TIERS_PATH = Path(__file__).resolve().parent.parent / "config" / "ai_model_tiers.json"
# Every look at a running command sends the whole conversation again, so it costs quota.
WAIT_NOTE = (
    "\n\nSave quota: wait for a long command (QC, tests, a build) in ONE call with a yield_time_ms of at"
    " least 600000, or with tools/wait_for.py. Never poll it every few seconds. In long work, save the"
    " task file at each finished stage.")


def session_args(config_path=None):
    """`-c key=value` pairs from the "session" block of the codex entry in ai_model_tiers.json."""
    data = json.loads(Path(config_path or TIERS_PATH).read_text(encoding="utf-8"))
    return [arg for key, value in data["codex"].get("session", {}).items() for arg in ("-c", f"{key}={value}")]


def heavy_slot(cwd, tier, read_only, model=None):
    """A lock for one heavy Codex job on this PC, held until this job ends. Yields False when taken."""
    if not tier and model:
        tier = model_tier(Path(__file__).resolve().parents[1], "codex", model)
    if not tier:
        tasks = tasks_of(cwd)[1]
        tier = tasks[0].f.get("Tier", "").strip().lower() if tasks else ""
    if read_only or not one_at_a_time("codex", tier):
        return contextlib.nullcontext(True)
    return dispatch_lock(Path(HOME) / "mice_heavy")


def resolve_model_effort(tier=None, model=None, effort=None, config_path=None):
    cfg_path = Path(config_path) if config_path else TIERS_PATH
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    provider = model_choice.apply("codex", data["codex"])
    chosen_tier = tier or provider["default_tier"]
    tiers = provider["tiers"]
    if chosen_tier not in tiers:
        raise ValueError(f"Unknown codex tier {chosen_tier!r}; expected one of {sorted(tiers)}")
    spec = tiers[chosen_tier]
    # An explicit configured model without a tier should retain that model's
    # configured effort, not silently borrow the cheap default tier's effort.
    if tier is None and model and not effort:
        for candidate in tiers.values():
            if candidate.get("model") == model:
                spec = candidate
                break
    return (model or spec["model"]), (effort or spec["effort"])


def codex_js():
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, shell=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
    return os.path.join(root, "@openai", "codex", "bin", "codex.js")


def norm(p):
    return os.path.normcase(os.path.abspath(p.replace(PFX, "")))


def flip(tid, rollout=False):
    c = sqlite3.connect(DB, timeout=30)
    try:
        row = c.execute("select rollout_path,title from threads where id=?", (tid,)).fetchone()
        c.execute("update threads set source='vscode', originator='codex_work_desktop' where id=? and source='exec'", (tid,))
        c.commit()
        idx = HOME + "/session_index.jsonl"
        existing = ""
        if os.path.exists(idx):
            with open(idx, encoding="utf-8") as f:
                existing = f.read()
        if tid not in existing:
            title = (row[1] or "") if row else ""
            with open(idx, "a", encoding="utf-8") as f:
                f.write(json.dumps({"id": tid, "thread_name": title[:60],
                                    "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}) + "\n")
        if rollout and row:
            p = row[0].replace(PFX, "")
            with open(p, encoding="utf-8") as f:
                lines = f.read().split("\n")
            d = json.loads(lines[0])
            d["payload"]["source"] = "vscode"; d["payload"]["originator"] = "codex_work_desktop"
            shutil.copy(p, p + ".bak")
            lines[0] = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write("\n".join(lines))
    finally:
        c.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", required=True); ap.add_argument("--log", required=True)
    ap.add_argument("--tier", choices=("simple", "normal", "hard", "architect"), default=None)
    ap.add_argument("--model", default=None); ap.add_argument("--effort", default=None)
    ap.add_argument("--read-only", action="store_true", help="a question or review: no lease, no file changes")
    ap.add_argument("prompt")
    a = ap.parse_args()
    if not managed_provider_enabled(Path(__file__).resolve().parents[1], "codex"):
        raise SystemExit("codex is disabled by the user")
    with heavy_slot(a.cwd, a.tier, a.read_only, a.model) as free:
        if not free:            # before the lease is claimed, so a refused start leaves nothing behind
            os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
            with open(a.log + ".err", "a", encoding="utf-8") as err:
                err.write(BUSY_MSG + "\n")
            print(BUSY_MSG, file=sys.stderr)
            return BUSY_CODE
        return run_job(a)


def run_job(a):
    a.tier = enter(Path(__file__).resolve().parents[1], a.cwd, "codex", a.tier, a.read_only, a.model)
    access = ["-s", "read-only"] if a.read_only else ["--dangerously-bypass-approvals-and-sandbox"]
    model, effort = resolve_model_effort(tier=a.tier, model=a.model, effort=a.effort)
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    bk = HOME + "/backups_visible"; os.makedirs(bk, exist_ok=True)
    s = sqlite3.connect(DB); d = sqlite3.connect(f"{bk}/state_5.{int(time.time())}.sqlite"); s.backup(d); d.close(); s.close()
    t0 = time.time()
    env = dict(os.environ, CODEX_INTERNAL_ORIGINATOR_OVERRIDE="codex_work_desktop")
    with open(a.log, "ab") as out, open(a.log + ".err", "ab") as err:
        p = subprocess.Popen(["node", codex_js(), "exec", "-m", model, "-c", f"model_reasoning_effort={effort}",
                              *session_args(),
                              *access, "--skip-git-repo-check", "-C", a.cwd,
                              a.prompt if a.read_only else a.prompt + WAIT_NOTE], env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, cwd=a.cwd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        mine, flipped = norm(a.cwd), set()

        def scan():
            try:
                c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
                rows = c.execute("select id,cwd from threads where source='exec' and thread_source='user' and created_at>=?", (int(t0) - 2,)).fetchall()
                c.close()
                for tid, cwd in rows:
                    if norm(cwd) == mine and tid not in flipped:
                        flip(tid); flipped.add(tid); print("visible:", tid, flush=True)
            except (sqlite3.Error, OSError) as e:
                print("scan retry:", e, flush=True)

        while p.poll() is None:
            scan()
            time.sleep(3)
        scan()
        p.wait()
        for tid in flipped:
            flip(tid, rollout=True)
        return p.returncode


if __name__ == "__main__":
    sys.exit(main())
