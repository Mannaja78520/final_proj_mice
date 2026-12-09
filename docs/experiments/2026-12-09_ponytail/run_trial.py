"""Ponytail A/B driver (docs/experiments/2026-12-09_ponytail). Arm A = plain, arm B = + Ponytail 'full' text.
One run per task per arm in its own fresh worktree; arm order per task is shuffled (seed 1209).
Raw JSON + patch + QC result go to raw/. Resumable: skips a finished task/arm."""
import json, pathlib, random, shutil, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
WT = {"A": REPO / ".local/ponytail-trial/base", "B": REPO / ".local/ponytail-trial/pony"}
PONY = HERE / "ponytail_full_instructions.txt"
import os
ROUND = os.environ.get("ROUND", "1")   # round 2 = same tasks again, new arm order, own folder
RAW = HERE / ("raw" if ROUND == "1" else "raw_r" + ROUND); RAW.mkdir(exist_ok=True)
cfg = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
CLAUDE = shutil.which("claude")

def sh(args, cwd, **kw):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)

def reset(wt):
    sh(["git", "checkout", "-f", "--detach", "origin/main"], wt)
    sh(["git", "clean", "-fd"], wt)

def run(task, arm):
    out = RAW / f"{task['id']}.{arm}.json"
    if out.exists():
        return
    wt = WT[arm]; reset(wt)
    prompt = task["prompt"] + "\n\n" + cfg["suffix"] + "\nScoped QC check(s): " + " ".join(task["checks"]) + "."
    cmd = [CLAUDE, "-p", "--model", "sonnet", "--output-format", "json", "--permission-mode", "acceptEdits",
           "--allowedTools", "Bash", "Read", "Edit", "Write", "Glob", "Grep", "--strict-mcp-config",
           "--disable-slash-commands", "--no-session-persistence", "--max-budget-usd", "5"]
    if arm == "B":
        cmd += ["--append-system-prompt-file", str(PONY)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=wt, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500)
        stdout, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        stdout, rc = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), -9
    wall = time.time() - t0
    # post-state: patch (untracked included) and a grading QC run
    sh(["git", "add", "-N", "."], wt)
    patch = sh(["git", "diff"], wt).stdout
    (RAW / f"{task['id']}.{arm}.patch").write_text(patch, encoding="utf-8")
    stat = sh(["git", "diff", "--numstat"], wt).stdout
    qc = sh([sys.executable, "qc/run_qc.py", "--quiet"] + task["checks"], wt, timeout=900)
    (RAW / f"{task['id']}.{arm}.qc.txt").write_text((qc.stdout or "")[-4000:], encoding="utf-8")
    meta = {"task": task["id"], "arm": arm, "rc": rc, "wall_s": round(wall, 1), "numstat": stat}
    (RAW / f"{task['id']}.{arm}.meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    out.write_text(stdout, encoding="utf-8")   # written last = "finished" marker
    reset(wt)
    print(time.strftime("%H:%M:%S"), task["id"], arm, "rc", rc, f"{wall:.0f}s", flush=True)

rnd = random.Random(1209 if ROUND == '1' else 1209 + int(ROUND) * 1000)
order = []
for t in cfg["tasks"]:
    arms = ["A", "B"]; rnd.shuffle(arms)
    order += [(t, a) for a in arms]
for t, a in order:
    run(t, a)
print("ALL DONE", flush=True)
