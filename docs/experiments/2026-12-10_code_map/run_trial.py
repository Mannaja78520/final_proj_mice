"""Code-map A/B (user 2026-12-10). Arm A = checkout of main (no map), arm B = this PR's branch.
Both run `claude -p --model haiku` on the same find-the-file questions; tokens/cost from the JSON,
quality = answer contains the right path. Run on the laptop PC (not the NUC). Resumable; raw in raw/.
Usage: python run_trial.py <worktreeA> <worktreeB> [rounds=3]"""
import json, pathlib, shutil, subprocess, sys, time, random
HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"; RAW.mkdir(exist_ok=True)
WT = {"A": pathlib.Path(sys.argv[1]), "B": pathlib.Path(sys.argv[2])}
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 3
cfg = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
CLAUDE = shutil.which("claude")
rnd = random.Random(1210)
for r in range(1, ROUNDS + 1):
    for t in cfg["tasks"]:
        arms = ["A", "B"]; rnd.shuffle(arms)
        for a in arms:
            out = RAW / f"r{r}.{t['id']}.{a}.json"
            if out.exists():
                continue
            cmd = [CLAUDE, "-p", "--model", "haiku", "--output-format", "json", "--permission-mode", "acceptEdits",
                   "--allowedTools", "Bash", "Read", "Glob", "Grep", "--strict-mcp-config", "--disable-slash-commands",
                   "--no-session-persistence", "--max-budget-usd", "2"]
            t0 = time.time()
            p = subprocess.run(cmd, cwd=WT[a], input=t["q"] + "\n\n" + cfg["suffix"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=600)
            try:
                j = json.loads(p.stdout)
            except Exception:
                j = {"raw": p.stdout[-2000:]}
            j["_wall_s"] = round(time.time() - t0, 1)
            j["_ok"] = t["want"] in (j.get("result") or "")
            out.write_text(json.dumps(j, indent=1), encoding="utf-8")
            print(r, t["id"], a, j["_ok"], j.get("total_cost_usd"), flush=True)
rows = {}
for f in RAW.glob("*.json"):
    j = json.loads(f.read_text(encoding="utf-8")); arm = f.stem.split(".")[-1]
    u = j.get("usage") or {}
    toks = sum(u.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    d = rows.setdefault(arm, {"n": 0, "ok": 0, "cost": 0.0, "toks": 0, "turns": 0})
    d["n"] += 1; d["ok"] += bool(j.get("_ok")); d["cost"] += j.get("total_cost_usd") or 0; d["toks"] += toks; d["turns"] += j.get("num_turns") or 0
summary = {a: {"runs": d["n"], "correct": d["ok"], "avg_cost_usd": round(d["cost"] / d["n"], 4), "avg_tokens": round(d["toks"] / d["n"]), "avg_turns": round(d["turns"] / d["n"], 1)} for a, d in rows.items()}
(HERE / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print(json.dumps(summary, indent=1))
