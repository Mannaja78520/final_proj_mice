"""Every model on every chip of this PC: min / p50 / p95 / max. Raw -> nuc_bench.json.

    <MICE venv python> bench_all.py <MICE folder> [face|stt|llm ...]
Run alone (nothing else heavy), Voice and Ollama idle."""
import json, os, sys, time, urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1])
OUT = HERE / "nuc_bench.json"
out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {}


def stats(ms):
    a = np.array(ms)
    return {"n": len(ms), "mean": round(float(a.mean()), 2), "min": round(float(a.min()), 2), "p50": round(float(np.percentile(a, 50)), 2),
            "p95": round(float(np.percentile(a, 95)), 2), "max": round(float(a.max()), 2)}


def save(key, val):
    out[key] = val
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(key, "done", flush=True)


def timed(fn, seconds=15, most=200, least=8):
    for _ in range(3):
        fn()
    ms, end = [], time.perf_counter() + seconds
    while len(ms) < most and (len(ms) < least or time.perf_counter() < end):
        t = time.perf_counter()
        fn()
        ms.append((time.perf_counter() - t) * 1000)
    return stats(ms)


def face():
    import onnxruntime as ort
    import openvino as ov
    base = Path.home() / ".insightface" / "models" / "buffalo_l"
    models = {"detect 320": ("det_10g.onnx", (1, 3, 320, 320)), "detect 640": ("det_10g.onnx", (1, 3, 640, 640)),
              "recognise 112": ("w600k_r50.onnx", (1, 3, 112, 112))}
    core, got, step = ov.Core(), {}, {}
    for name, (f, shape) in models.items():
        x = np.random.default_rng(1).standard_normal(shape).astype(np.float32)
        for dev in ("CPU onnxruntime", "CPU", "GPU", "NPU"):
            if dev == "CPU onnxruntime":
                s = ort.InferenceSession(str(base / f), providers=["CPUExecutionProvider"])
                n = s.get_inputs()[0].name
                run = lambda s=s, n=n, x=x: s.run(None, {n: x})
            else:
                m = core.read_model(str(base / f))
                m.reshape({m.inputs[0]: list(shape)})
                r = core.compile_model(m, dev, {"PERFORMANCE_HINT": "LATENCY"}).create_infer_request()
                run = lambda r=r, x=x: r.infer({0: x})
            got["%s | %s" % (name, dev)] = timed(run)
            step[(name, dev)] = run
            print(name, dev, got["%s | %s" % (name, dev)], flush=True)
    save("face_model_ms", got)
    pairs = {}
    for det in ("CPU onnxruntime", "CPU", "GPU", "NPU"):
        for rec in ("CPU onnxruntime", "CPU", "GPU", "NPU"):
            a, b = step[("detect 320", det)], step[("recognise 112", rec)]
            pairs["%s + %s" % (det, rec)] = timed(lambda: (a(), b()), seconds=6)
    save("face_step_ms", pairs)


def stt():
    sys.path[:0] = [str(ROOT / "apps" / "voice"), str(ROOT / "tools")]
    import ov_whisper as ovw
    import stt_ov_bench as b
    from faster_whisper import WhisperModel
    cfg = ovw.load_config()
    mid, row = next(iter(cfg["models"].items()))
    lang = row.get("language")
    paths = b.clips(cfg)
    ref = json.loads((ROOT / ".local/voice/stt_openvino.json").read_text(encoding="utf-8"))[mid]["referenceTexts"]
    got = {}

    def measure(name, text, load):
        text(paths[0])
        ms, texts = [], []
        for rep in range(3):
            for p in paths:
                t = time.perf_counter()
                s = text(p)
                ms.append((time.perf_counter() - t) * 1000)
                if not rep:
                    texts.append(s)
        got[name] = dict(stats(ms), load_s=round(load, 1), **b.score(texts, ref))
        print(name, got[name], flush=True)
        save("stt_ms", got)

    t = time.perf_counter()
    cpu = WhisperModel(mid, device="cpu", compute_type="int8")
    shipped = b._ShippedListener()
    measure("CPU int8 (without OpenVINO)", lambda p: shipped.text(cpu, p, lang), time.perf_counter() - t)
    del cpu
    for dev, beams in (("CPU", 5), ("GPU", 5), ("GPU", 1), ("NPU", 1)):
        t = time.perf_counter()
        try:
            m = ovw.OvWhisper(mid, dev, beams, cfg=cfg)
            measure("%s OpenVINO beam %d" % (dev, beams),
                    lambda p: "".join(s.text for s in m.transcribe(p, language=lang)[0]).strip(), time.perf_counter() - t)
            del m
        except Exception as e:                                  # noqa: BLE001
            got["%s OpenVINO beam %d" % (dev, beams)] = {"error": str(e)[:200]}
            save("stt_ms", got)


def llm():
    ask = ["ห้องน้ำอยู่ที่ไหน", "ที่จอดรถอยู่ไหน", "เปิดกี่โมง", "แนะนำของกินหนึ่งอย่าง", "เล่าเรื่องช้างไทยสั้นๆ"]
    system = "You are a short, polite museum robot. " + "ห้องน้ำอยู่ทางซ้าย ที่จอดรถอยู่ด้านหลัง เปิดจันทร์ถึงศุกร์ 8 ถึง 17 นาฬิกา. " * 8
    got = {}
    for name, opt in (("iGPU", {}), ("CPU", {"num_gpu": 0})):
        rows = []
        for i, q in enumerate([ask[0]] + ask * 3):
            body = {"model": "typhoon25-4b", "system": system, "prompt": q, "stream": False,
                    "options": dict({"num_predict": 60, "num_ctx": 2048}, **opt)}
            t = time.perf_counter()
            d = json.load(urllib.request.urlopen(urllib.request.Request(
                "http://127.0.0.1:11435/api/generate", json.dumps(body).encode()), timeout=300))
            if i:                                   # the first call loads the model
                rows.append(((time.perf_counter() - t) * 1000, d["eval_count"] / d["eval_duration"] * 1e9,
                             d["prompt_eval_duration"] / 1e6))
            else:
                first = round(time.perf_counter() - t, 2)
        got[name] = {"first_load_and_answer_s": first, "answer_ms": stats([r[0] for r in rows]),
                     "write_tok_s": stats([r[1] for r in rows]), "prompt_ms": stats([r[2] for r in rows])}
        save("llm", got)


if __name__ == "__main__":
    for part in sys.argv[2:] or ["face", "stt", "llm"]:
        {"face": face, "stt": stt, "llm": llm}[part]()
