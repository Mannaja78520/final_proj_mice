"""Table of tokens/cost/turns/time/diff size per task and arm from raw/*.json (+meta, qc)."""
import json, pathlib, re, sys
RAW = pathlib.Path(__file__).resolve().parent / (sys.argv[1] if len(sys.argv) > 1 else "raw")
NOISE = ("apps/", "main_python/web/", "nong/main_python_set_nong/web/", "docs/PLAN.html", "docs/plan_state.js", "qc/last_run.log", "reports/")
rows = []
for f in sorted(RAW.glob("*.meta.json")):
    m = json.loads(f.read_text(encoding="utf-8")); tid, arm = m["task"], m["arm"]
    j = json.loads((RAW / f"{tid}.{arm}.json").read_text(encoding="utf-8"))
    u = j["usage"]; add = rem = 0; files = []
    for ln in m["numstat"].splitlines():
        a, r, p = ln.split("\t")
        if p.startswith(NOISE) or "_qcdriver_" in p: continue
        add += int(a) if a != "-" else 0; rem += int(r) if r != "-" else 0; files.append(p)
    qc = (RAW / f"{tid}.{arm}.qc.txt").read_text(encoding="utf-8")
    mm = re.search(r"(\d+) passed, (\d+) failed", qc)
    rows.append(dict(task=tid, arm=arm, inp=u["input_tokens"], out=u["output_tokens"], cc=u["cache_creation_input_tokens"],
                     cr=u["cache_read_input_tokens"], cost=j["total_cost_usd"], turns=j["num_turns"], dur=round(j["duration_ms"]/1000),
                     add=add, rem=rem, nfiles=len(files), qc=("%s/%s" % (mm.group(1), mm.group(2))) if mm else "?", files=",".join(files)))
print("task|arm|in|out|cache_create|cache_read|cost$|turns|sec|+|-|files|qc pass/fail")
for r in rows:
    print("|".join(str(r[k]) for k in ("task","arm","inp","out","cc","cr","cost","turns","dur","add","rem","nfiles","qc")), r["files"], sep="|")
tot = {a: {k: sum(r[k] for r in rows if r["arm"] == a) for k in ("inp","out","cc","cr","cost","turns","dur","add","rem")} for a in "AB"}
print(json.dumps(tot))
for k in ("out","cc","cr","cost","turns","dur","add"):
    print(k, "B vs A %+.1f%%" % (100*(tot["B"][k]-tot["A"][k])/max(tot["A"][k],1e-9)))
tokA = tot["A"]["inp"]+tot["A"]["out"]+tot["A"]["cc"]+tot["A"]["cr"]; tokB = tot["B"]["inp"]+tot["B"]["out"]+tot["B"]["cc"]+tot["B"]["cr"]
print("all tokens", tokA, tokB, "%+.1f%%" % (100*(tokB-tokA)/tokA))
