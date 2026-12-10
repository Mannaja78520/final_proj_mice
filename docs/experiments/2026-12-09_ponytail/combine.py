"""Combine round 1 (raw/) and round 2 (raw_r2/): totals, paired per-run cost/token deltas, median, no-outlier view."""
import json, pathlib, statistics as st
H = pathlib.Path(__file__).resolve().parent
def load(d):
    out = {}
    for f in sorted((H / d).glob("*.meta.json")):
        m = json.loads(f.read_text(encoding="utf-8")); j = json.loads((H / d / f"{m['task']}.{m['arm']}.json").read_text(encoding="utf-8")); u = j["usage"]
        out[(m["task"], m["arm"])] = dict(cost=j["total_cost_usd"], out=u["output_tokens"], new=u["input_tokens"]+u["cache_creation_input_tokens"]+u["output_tokens"],
                                          allt=u["input_tokens"]+u["output_tokens"]+u["cache_creation_input_tokens"]+u["cache_read_input_tokens"], turns=j["num_turns"], sec=j["duration_ms"]/1000)
    return out
runs = {"r1": load("raw"), "r2": load("raw_r2"), "r3": load("raw_r3")}
def pct(b, a): return 100 * (b - a) / a
print("metric | R1 A | R1 B | R1 d% | R2 A | R2 B | R2 d% | R3 A | R3 B | R3 d% | all d% | paired median d% | paired mean d%")
for k in ("cost", "out", "new", "allt", "turns", "sec"):
    cells, A, B, pairs = [], 0, 0, []
    for r, d in runs.items():
        a = sum(v[k] for (t, x), v in d.items() if x == "A"); b = sum(v[k] for (t, x), v in d.items() if x == "B")
        cells += ["%.4g" % a, "%.4g" % b, "%+.1f" % pct(b, a)]; A += a; B += b
        pairs += [pct(d[(t, "B")][k], d[(t, "A")][k]) for t in sorted({t for t, _ in d})]
    print(k, "|", " | ".join(cells), "| %+.1f" % pct(B, A), "| %+.1f" % st.median(pairs), "| %+.1f" % st.mean(pairs))
# cost without task T2 in every round (T2 alone is -36% cost; the other five tasks are the robustness view)
for skip in (None, "T2-memory-add-guard"):
    s = lambda arm: sum(v["cost"] for d in runs.values() for (t, x), v in d.items() if x == arm and t != skip)
    print("cost all rounds, skip %s: A %.3f B %.3f -> %+.1f%%" % (skip, s("A"), s("B"), pct(s("B"), s("A"))))
q = {}
for r in ("scores_round1.json", "scores_round2.json"):
    s = json.loads((H / r).read_text())["scores_by_arm"]
    for t, v in s.items():
        for a, x in v.items(): q.setdefault(a, []).append(x)
print("quality sum A %.1f B %.1f (of %d) -> B vs A %+.1f%%" % (sum(q["A"]), sum(q["B"]), 5 * len(q["A"]), pct(sum(q["B"]), sum(q["A"]))))
n = sum(1 for r, d in runs.items() for t in {t for t, _ in d} if d[(t, "B")]["cost"] < d[(t, "A")]["cost"]); print("pairs where B cheaper:", n, "of", sum(len({t for t, _ in d}) for d in runs.values()))
