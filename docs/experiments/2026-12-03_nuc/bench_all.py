"""Every model on every chip of this PC: average / min / p50 / p95 / max. Same script on every PC.

    BENCH_LABEL=nuc|laptop <python> bench_all.py <MICE folder> [face|stt|llm ...]  -> bench_<label>.json
Chips are found by themselves: OpenVINO CPU/GPU/NPU, onnxruntime CPU/CUDA/DirectML, faster-whisper
CUDA, Ollama GPU/CPU (OLLAMA_URL, default 11435 then 11434; BENCH_LLM names the model). A part may be
run with another python (the one that has CUDA): results merge into the same file.
Run alone (nothing else heavy), Voice and Ollama idle."""
import json, os, platform, subprocess, sys, time, urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1])
LABEL = os.environ.get("BENCH_LABEL", "nuc")
OUT = HERE / ("bench_%s.json" % LABEL)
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


def ov_devices():
    """{device: full name}; empty without OpenVINO."""
    try:
        import openvino as ov
    except ImportError:
        return {}
    core = ov.Core()
    return {d: core.get_property(d, "FULL_DEVICE_NAME") for d in core.available_devices}


def info():
    def ask(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    got = dict(out.get("pc") or {})
    got.update(label=LABEL, date=time.strftime("%Y-%m-%d"), cpu=platform.processor(), cores=os.cpu_count())
    got["openvino"] = ov_devices() or got.get("openvino", {})
    got["nvidia"] = ask(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"])
    save("pc", got)


def face():
    import onnxruntime as ort
    if hasattr(ort, "preload_dlls"):
        ort.preload_dlls()
    base = Path.home() / ".insightface" / "models" / "buffalo_l"
    models = {"detect 320": ("det_10g.onnx", (1, 3, 320, 320)), "detect 640": ("det_10g.onnx", (1, 3, 640, 640)),
              "recognise 112": ("w600k_r50.onnx", (1, 3, 112, 112))}
    eps = {"CPU onnxruntime": "CPUExecutionProvider", "CUDA onnxruntime": "CUDAExecutionProvider",
           "DirectML onnxruntime": "DmlExecutionProvider"}
    devs = [k for k, v in eps.items() if v in ort.get_available_providers()] + list(ov_devices())
    got, step, bad = {}, {}, {}
    for name, (f, shape) in models.items():
        x = np.random.default_rng(1).standard_normal(shape).astype(np.float32)
        for dev in devs:
            try:
                if dev in eps:
                    s = ort.InferenceSession(str(base / f), providers=[eps[dev]])
                    if s.get_providers()[0] != eps[dev]:
                        raise RuntimeError("fell back to " + s.get_providers()[0])
                    n = s.get_inputs()[0].name
                    run = lambda s=s, n=n, x=x: s.run(None, {n: x})
                else:
                    import openvino as ov
                    core = ov.Core()
                    m = core.read_model(str(base / f))
                    m.reshape({m.inputs[0]: list(shape)})
                    r = core.compile_model(m, dev, {"PERFORMANCE_HINT": "LATENCY"}).create_infer_request()
                    run = lambda r=r, x=x: r.infer({0: x})
                got["%s | %s" % (name, dev)] = timed(run)
                step[(name, dev)] = run
                print(name, dev, got["%s | %s" % (name, dev)], flush=True)
            except Exception as e:                              # noqa: BLE001 - a chip that cannot is a result
                bad["%s | %s" % (name, dev)] = str(e)[:200]
                print(name, dev, "FAILED", str(e)[:200], flush=True)
    save("face_model_ms", got)
    save("face_failed", bad)
    for size, key in (("detect 320", "face_step_ms"), ("detect 640", "face_step640_ms")):
        pairs = {}
        for det in devs:
            for rec in devs:
                if (size, det) in step and ("recognise 112", rec) in step:
                    a, b = step[(size, det)], step[("recognise 112", rec)]
                    pairs["%s + %s" % (det, rec)] = timed(lambda: (a(), b()), seconds=6)
        save(key, pairs)


def stt():
    sys.path[:0] = [str(ROOT / "apps" / "voice"), str(ROOT / "tools")]
    import ov_whisper as ovw
    import stt_ov_bench as b
    from faster_whisper import WhisperModel
    cfg = ovw.load_config()
    mid, row = next(iter(cfg["models"].items()))
    lang = row.get("language")
    paths = b.clips(cfg)
    kept = ROOT / ".local/voice/stt_openvino.json"
    ref = json.loads(kept.read_text(encoding="utf-8"))[mid]["referenceTexts"] if kept.is_file() else []
    got = dict(out.get("stt_ms") or {})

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

    import ctranslate2
    plain = [("CPU int8 (without OpenVINO)", "cpu", "int8")]
    if ctranslate2.get_cuda_device_count():
        plain += [("CUDA float16", "cuda", "float16"), ("CUDA int8_float16", "cuda", "int8_float16")]
    shipped = b._ShippedListener()
    for name, device, kind in plain:
        try:
            t = time.perf_counter()
            m = WhisperModel(mid, device=device, compute_type=kind)
            measure(name, lambda p: shipped.text(m, p, lang), time.perf_counter() - t)
            del m
        except Exception as e:                                  # noqa: BLE001
            got[name] = {"error": str(e)[:200]}
            save("stt_ms", got)
    chips = ov_devices()
    for dev, beams in (("CPU", 5), ("CPU", 1), ("GPU", 5), ("GPU", 1), ("NPU", 5), ("NPU", 1)):
        if dev not in chips and not any(c.startswith(dev + ".") for c in chips):
            continue
        name = "%s OpenVINO beam %d" % (dev, beams)
        try:
            t = time.perf_counter()
            m = ovw.OvWhisper(mid, dev, beams, cfg=cfg)
            measure(name, lambda p: "".join(s.text for s in m.transcribe(p, language=lang)[0]).strip(), time.perf_counter() - t)
            del m
        except Exception as e:                                  # noqa: BLE001
            got[name] = {"error": str(e)[:200]}
            save("stt_ms", got)


def llm():
    ask = ["ห้องน้ำอยู่ที่ไหน", "ที่จอดรถอยู่ไหน", "เปิดกี่โมง", "แนะนำของกินหนึ่งอย่าง", "เล่าเรื่องช้างไทยสั้นๆ"]
    system = "You are a short, polite museum robot. " + "ห้องน้ำอยู่ทางซ้าย ที่จอดรถอยู่ด้านหลัง เปิดจันทร์ถึงศุกร์ 8 ถึง 17 นาฬิกา. " * 8
    model = os.environ.get("BENCH_LLM", "typhoon25-4b")
    urls = [os.environ["OLLAMA_URL"]] if os.environ.get("OLLAMA_URL") else ["http://127.0.0.1:11435", "http://127.0.0.1:11434"]
    for url in urls:
        try:
            tags = json.load(urllib.request.urlopen(url + "/api/tags", timeout=5))
            if any(m["name"].split(":")[0] == model.split(":")[0] for m in tags["models"]):
                break
        except OSError:
            pass
    got = {}
    for name, opt in (("GPU", {}), ("CPU", {"num_gpu": 0})):
        rows = []
        for i, q in enumerate([ask[0]] + ask * 3):
            body = {"model": model, "system": system, "prompt": q, "stream": False,
                    "options": dict({"num_predict": 60, "num_ctx": 2048}, **opt)}
            t = time.perf_counter()
            d = json.load(urllib.request.urlopen(urllib.request.Request(
                url + "/api/generate", json.dumps(body).encode()), timeout=300))
            if i:                                   # the first call loads the model
                rows.append(((time.perf_counter() - t) * 1000, d["eval_count"] / d["eval_duration"] * 1e9,
                             d["prompt_eval_duration"] / 1e6))
            else:
                first = round(time.perf_counter() - t, 2)
        loaded = json.load(urllib.request.urlopen(url + "/api/ps", timeout=30)).get("models", [])
        got[name] = {"model": model, "in_gpu_memory_share": round(loaded[0].get("size_vram", 0) / loaded[0]["size"], 2) if loaded else None,
                     "first_load_and_answer_s": first, "answer_ms": stats([r[0] for r in rows]),
                     "write_tok_s": stats([r[1] for r in rows]), "prompt_ms": stats([r[2] for r in rows])}
        save("llm", got)


if __name__ == "__main__":
    info()
    for part in sys.argv[2:] or ["face", "stt", "llm"]:
        {"face": face, "stt": stt, "llm": llm}[part]()
