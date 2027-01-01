"""A PC whose only GPU is built in runs Ollama on whichever measured faster, and says so.

NUC test 2026-12-01 (docs/experiments/experiment-records.md): config/gpu_vendors.json
gave an Intel-only PC OLLAMA_VULKAN=1 alone; Ollama 0.34 then logs "dropping
integrated GPU" and runs on the CPU without a word. With OLLAMA_IGPU_ENABLE=1 a
4 Xe iGPU wrote 5 tok/s, the CPU 15. So tools/ollama_backend.Backend: built-in
GPU = CPU until measured, one background bench (built-in GPU vs CPU, one timed
answer each), the faster is saved per adapter set + Ollama version and logged.
A separate GPU (Arc A770, Radeon RX) and NVIDIA keep their old path.
Pure parts only (no Ollama in QC): adapter names, saved results, the decision.
Tested against fakes.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "built-in GPU or CPU for Ollama is measured per PC, logged, never silent"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    sys.path.insert(0, str(F.CODE / "tools"))
    import resource_hardware as hw
    import ollama_backend as ob
    table = hw.load_vendors()
    kinds = {a["name"]: a["integrated"] for a in hw.classify_adapters(
        ["Intel(R) Arc(TM) Graphics", "Intel(R) Graphics", "Intel(R) UHD Graphics 770", "AMD Radeon 780M Graphics",
         "Intel(R) Arc(TM) A770 Graphics", "AMD Radeon RX 7800 XT", "NVIDIA GeForce RTX 4060"], table)}
    t.ok(kinds["Intel(R) Arc(TM) Graphics"] and kinds["Intel(R) Graphics"] and kinds["AMD Radeon 780M Graphics"]
         and kinds["Intel(R) UHD Graphics 770"], "155H / Arrow Lake / UHD / 780M are built-in GPUs", repr(kinds))
    t.ok(not kinds["Intel(R) Arc(TM) A770 Graphics"] and not kinds["AMD Radeon RX 7800 XT"]
         and not kinds["NVIDIA GeForce RTX 4060"], "separate cards are not", repr(kinds))
    tmp = Path(tempfile.mkdtemp(prefix="qc_obk_"))
    try:
        def be(names, version="0.34.2"):
            return ob.Backend(table, hw.classify_adapters(names, table), tmp / "state.json", tmp / "log.txt", version)
        nuc = be(["Intel(R) Arc(TM) Graphics"])
        got = nuc.choose()
        t.ok(got["choice"] == "cpu" and got["bench"] and got["env"].get("OLLAMA_LLM_LIBRARY") == "cpu"
             and "OLLAMA_IGPU_ENABLE" not in got["env"],
             "Intel-only, not measured: CPU now (said explicitly), measuring asked", repr(got))
        res = nuc.decide({"ok": True, "seconds": 9.0, "onGpu": True}, {"ok": True, "seconds": 6.0})
        nuc.save(res)
        got = nuc.choose()
        t.ok(got["choice"] == "cpu" and not got["bench"] and "CPU 6.0 s" in got["why"],
             "CPU measured faster: CPU, with the numbers as the reason", repr(got))
        nuc.save(nuc.decide({"ok": True, "seconds": 4.0, "onGpu": True}, {"ok": True, "seconds": 6.0}))
        got = nuc.choose()
        t.ok(got["choice"] == "gpu" and got["env"].get("OLLAMA_IGPU_ENABLE") == "1"
             and got["env"].get("OLLAMA_VULKAN") == "1" and "OLLAMA_LLM_LIBRARY" not in got["env"],
             "built-in GPU measured faster: Vulkan + OLLAMA_IGPU_ENABLE", repr(got))
        bad = nuc.decide({"ok": True, "seconds": 2.0, "onGpu": False}, {"ok": True, "seconds": 6.0})
        t.ok(bad["choice"] == "cpu", "a GPU run that never reached the GPU (Ollama fell back) does not win", repr(bad))
        t.ok(nuc.decide({"ok": False, "error": "x"}, {"ok": True, "seconds": 6.0})["choice"] == "cpu",
             "a failed GPU run does not win", "")
        for gpu, cpu, want, label in (((5.9, 5.9), (6.0, 6.1), "gpu", "a small gain that shows in every round is taken"),
                                      ((5.94, 6.138), (6.0, 6.2), "gpu", "a 1% gain in both rounds counts when the PC itself got slower"),
                                      ((6.0, 6.0), (6.0, 6.0), "cpu", "equal speed is not a gain"),
                                      ((5.9, 6.2), (6.0, 6.1), "cpu", "one faster GPU run of two is noise, not a gain")):
            with patch.object(ob, "measure", side_effect=[dict(ok=True, seconds=s, onGpu=i == 0)
                                                          for pair in zip(gpu, cpu) for i, s in enumerate(pair)]):
                got = nuc.decide(*ob.measure_both({}, {}, "m"))
            t.ok(got["choice"] == want, label, repr(got))
        kept = json.loads((tmp / "state.json").read_text(encoding="utf-8")).get("earlier") or []
        t.ok(len(kept) == 1 and kept[0]["cpu"]["seconds"] == 6.0,
             "a new measurement keeps the one before it", repr(kept))
        gpu_ok, cpu_bad = {"ok": True, "seconds": 5.0, "onGpu": True}, {"ok": False, "error": "x"}
        with patch.object(ob, "measure", side_effect=[gpu_ok, cpu_bad, gpu_ok, dict(ok=True, seconds=4.0)]):
            got = nuc.decide(*ob.measure_both({}, {}, "m"))
        t.ok(got["choice"] == "cpu", "one failed CPU run does not hide that the CPU was faster", repr(got))
        t.ok(be(["Intel(R) Arc(TM) Graphics"], version="0.40.0").choose()["bench"],
             "a new Ollama version measures again", "")
        got = be(["Intel(R) Arc(TM) Graphics", "NVIDIA GeForce RTX 4060"]).choose()
        t.ok(got["choice"] == "cuda" and got["env"] == {}, "NVIDIA present: CUDA path unchanged", repr(got))
        got = be(["Intel(R) Arc(TM) A770 Graphics"]).choose()
        t.ok(got["choice"] == "gpu" and got["env"] == {"OLLAMA_VULKAN": "1"} and not got["bench"],
             "a separate Arc card: Vulkan as before, no bench", repr(got))
        t.ok(be(["Intel(R) Arc(TM) Graphics"]).choose("off")["env"] == {}, "gpuBackend off leaves Ollama alone", "")
        import ollama_serve
        (tmp / "local.json").write_text('{"modelsDir": "C:/mice/.local/ollama-models"}', encoding="utf-8")
        cfg = ollama_serve.load(local=tmp / "local.json")
        t.ok(cfg["modelsDir"] == "C:/mice/.local/ollama-models" and cfg.get("kvCache") == "q8_0",
             "this PC's .local/local_ai.json overrides config (installer: no D: drive)", repr(cfg))
        real_root = ob.ROOT
        try:
            ob.ROOT = tmp
            t.ok(ob.exe() == "ollama", "no portable Ollama: the one on PATH", ob.exe())
            (tmp / ".local" / "ollama").mkdir(parents=True)
            (tmp / ".local" / "ollama" / "ollama.exe").write_bytes(b"")
            env = ob.with_exe_path({"PATH": "X"})
            t.ok(ob.exe().endswith("ollama.exe") and env["PATH"].startswith(str(tmp / ".local" / "ollama")),
                 "the installer's portable Ollama is used, its folder first on PATH", repr(env))
        finally:
            ob.ROOT = real_root
        nuc.log("start: test line")
        t.ok("start: test line" in (tmp / "log.txt").read_text(encoding="utf-8"), "the choice is written to the log", "")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
