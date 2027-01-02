"""Opt-in NVIDIA answer-LLM runtime registry, Thai rubric, and selector gate.

Verifies:
1. config/llm_nvidia_runtimes.json keeps Ollama llama.cpp CUDA as shipped default and fallback,
   and declares all evaluated NVIDIA runtimes with explicit capability flags.
2. NvidiaBenchDecider rejects faster candidates that drop Thai quality or add invented facts,
   rejects candidates that are not faster, takes a gain of 1%, and selects a faster equal-or-better candidate while
   preserving Ollama as fallback.
3. ThaiRubricScorer grades exact FAQ hits, polite endings, and invented venue facts.
4. bench_lock acquires exclusively and always cleans up on error.
Tested against synthetic inputs; real PC numbers live in docs/experiments/experiment-records.md.
"""
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "Opt-in NVIDIA LLM runtime registry keeps Ollama fallback and gates on Thai quality + speed"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import llm_nvidia_bench as mod

    reg = mod.NvidiaRuntimeRegistry(F.CODE / "config" / "llm_nvidia_runtimes.json")
    t.eq(reg.data.get("shippedDefault"), "ollama_cuda", "shippedDefault stays ollama_cuda")
    t.eq(reg.fallback_runtime, "ollama_cuda", "fallbackRuntime stays ollama_cuda")

    ids = {r["id"] for r in reg.runtimes}
    needed = {"ollama_cuda", "exllamav3", "exllamav2", "ort_cuda_int4", "ort_dml_int4", "tensorrt_llm_wsl2"}
    t.ok(needed.issubset(ids), "all planned NVIDIA runtimes declared", f"got={sorted(ids)}")

    # Verify capability flags are explicit booleans
    for rt in reg.runtimes:
        for flag in ("nativeWindows", "supportsSm120", "supportsQwen3Dense", "supportsQwen3Moe", "supportsMoeCpuOffload"):
            t.ok(isinstance(rt.get(flag), bool), f"{rt['id']} has bool {flag}", f"val={rt.get(flag)!r}")

    # Decision gate tests
    decider = mod.NvidiaBenchDecider(reg)
    base = {"runtime": "ollama_cuda", "ok": True, "total_p50_s": 0.400, "score_30": 26, "ends_khrap_15": 15, "invented": 2}

    # 1) Faster but worse Thai score -> rejected, fallback stays ollama_cuda
    fast_worse = {"runtime": "ort_cuda_int4", "ok": True, "total_p50_s": 0.250, "score_30": 24, "ends_khrap_15": 15, "invented": 2}
    d1 = decider.decide(base, [fast_worse])
    t.ok(not d1.passed and d1.winner == "ollama_cuda", "rejects faster runtime with worse Thai score", d1.reason)

    # 2) Faster with same score but MORE invented facts -> rejected
    fast_inv = {"runtime": "exllamav3", "ok": True, "total_p50_s": 0.220, "score_30": 26, "ends_khrap_15": 15, "invented": 3}
    d2 = decider.decide(base, [fast_inv])
    t.ok(not d2.passed and d2.winner == "ollama_cuda", "rejects faster runtime with more invented facts", d2.reason)

    # 3) Equal quality: the same speed is no gain, 1% faster is taken (user 2027-01-01)
    same_speed = {"runtime": "exllamav3", "ok": True, "total_p50_s": 0.400, "score_30": 26, "ends_khrap_15": 15, "invented": 2}
    d3 = decider.decide(base, [same_speed])
    t.ok(not d3.passed and d3.winner == "ollama_cuda", "the same speed is not a gain", d3.reason)
    small = decider.decide(base, [dict(same_speed, total_p50_s=0.395)])
    t.ok(small.passed and small.winner == "exllamav3", "a 1% gain with equal quality is taken", small.reason)

    # 4) Equal-or-better quality and faster -> selected, Ollama stays fallback
    winner = {"runtime": "exllamav3", "ok": True, "total_p50_s": 0.280, "score_30": 26, "ends_khrap_15": 15, "invented": 2}
    d4 = decider.decide(base, [fast_worse, same_speed, winner])
    t.ok(d4.passed and d4.winner == "exllamav3" and d4.fallback == "ollama_cuda", "selects faster equal-quality runtime", d4.reason)

    # Rubric scorer tests
    scorer = mod.ThaiRubricScorer()
    s_ok = scorer.score_one("th01", "ห้องน้ำเดินตรงไปอยู่ทางซ้ายมือครับ")
    t.ok(s_ok["grade"] == 2 and s_ok["exact"] and s_ok["polite"] and s_ok["invented"] == 0,
         "scores valid FAQ answer as 2", str(s_ok))
    s_inv = scorer.score_one("th09", "บัตรเข้างานราคา 200 บาทครับ")
    t.ok(s_inv["grade"] == 0 and s_inv["invented"] >= 1, "flags invented ticket price as 0", str(s_inv))

    # BENCH_LOCK exclusive acquire + cleanup on exception
    with tempfile.TemporaryDirectory(prefix="qc_nvidiallm_") as td:
        lp = Path(td) / "BENCH_LOCK"
        try:
            with mod.bench_lock(lp, "qc-test", timeout_s=1):
                t.ok(lp.exists(), "bench_lock creates lock file")
                raise RuntimeError("boom")
        except RuntimeError:
            pass
        t.ok(not lp.exists(), "bench_lock removes lock file on exception")
