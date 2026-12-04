"""What each face chip pair costs (RAM, CPU, GPU, NPU at one work rate, alone and while speech uses the GPU)
and how many cameras it can serve.

    BENCH_LABEL=nuc <python> bench_res.py <MICE folder>  -> res_<label>.json   (Windows; needs psutil, openvino)
Each pair runs in its own process at FPS face steps a second. Run alone."""
import json, os, subprocess, sys, threading, time
from pathlib import Path

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1])
FPS, SECONDS = 15, 20
CHIPS = ["ORT", "CPU", "GPU", "NPU"]          # ORT = onnxruntime on CPU, what the app does without OpenVINO


def build(det, rec):
    """[(run one inference)] for detect then recognise. CUDA = onnxruntime on the NVIDIA card, others OpenVINO."""
    base = Path.home() / ".insightface" / "models" / "buffalo_l"
    runs = []
    for dev, f, shape in ((det, "det_10g.onnx", [1, 3, 320, 320]), (rec, "w600k_r50.onnx", [1, 3, 112, 112])):
        x = np.random.default_rng(1).standard_normal(shape).astype(np.float32)
        if dev in ("CUDA", "ORT"):
            ep = "CUDAExecutionProvider" if dev == "CUDA" else "CPUExecutionProvider"
            import onnxruntime as ort
            if hasattr(ort, "preload_dlls"):
                ort.preload_dlls()
            q = ort.InferenceSession(str(base / f), providers=[ep])
            if q.get_providers()[0] != ep:
                raise RuntimeError("no " + dev)
            run = lambda q=q, n=q.get_inputs()[0].name, x=x: q.run(None, {n: x})
        else:
            import openvino as ov
            core = ov.Core()
            m = core.read_model(str(base / f))
            m.reshape({m.inputs[0]: shape})
            r = core.compile_model(m, dev, {"PERFORMANCE_HINT": "LATENCY"}).create_infer_request()
            run = lambda r=r, x=x: r.infer({0: x})
        run()
        runs.append(run)
    return runs


def child(det, rec):
    """One face pipeline; prints ready, then its step times once told to stop by the clock."""
    runs = build(det, rec)
    print("ready %d" % os.getpid(), flush=True)
    sys.stdin.readline()
    ms, end, due = [], time.perf_counter() + SECONDS, time.perf_counter()
    while time.perf_counter() < end:
        t = time.perf_counter()
        for run in runs:
            run()
        ms.append((time.perf_counter() - t) * 1000)
        due = max(due + 1 / FPS, time.perf_counter())
        time.sleep(max(0, due - time.perf_counter()))
    a = np.array(ms)
    print(json.dumps({"steps_per_s": round(len(ms) / SECONDS, 1), "mean": round(float(a.mean()), 2),
                      "min": round(float(a.min()), 2), "p95": round(float(np.percentile(a, 95)), 2),
                      "max": round(float(a.max()), 2)}), flush=True)


def capacity(det, rec):
    """Most face steps a second with N pipelines side by side, flat out: what the cameras share."""
    got = {}
    for n in (1, 2, 4, 8):
        pipes = [build(det, rec) for _ in range(n)]
        done, end = [0] * n, time.perf_counter() + 8

        def work(i):
            while time.perf_counter() < end:
                for run in pipes[i]:
                    run()
                done[i] += 1

        threads = [threading.Thread(target=work, args=(i,)) for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        got[n] = round(sum(done) / 8, 1)
    best = max(got.values())
    print(json.dumps({"steps_per_s_by_parallel": got, "cameras_at_5fps": int(best // 5), "cameras_at_15fps": int(best // 15)}))


def hog():
    """Thai speech on the GPU, one clip after another, until killed."""
    sys.path[:0] = [str(ROOT / "apps" / "voice"), str(ROOT / "tools")]
    import ov_whisper as ovw
    import stt_ov_bench as b
    cfg = ovw.load_config()
    mid, row = next(iter(cfg["models"].items()))
    m, paths = ovw.OvWhisper(mid, "GPU", 5, cfg=cfg), b.clips(cfg)
    first = True
    while True:
        for p in paths:
            "".join(s.text for s in m.transcribe(p, language=row.get("language"))[0])
            if first:
                print("ready %d" % os.getpid(), flush=True)
                first = False


def counters(pid):
    """Windows GPU/NPU counters of one process: busiest-engine percent and memory MB, per adapter."""
    script = ("$s=Get-Counter -Counter '\\GPU Engine(pid_%d_*)\\Utilization Percentage',"
              "'\\GPU Process Memory(pid_%d_*)\\Total Committed' -SampleInterval 1 -MaxSamples 10 -ErrorAction SilentlyContinue;"
              "$s | %%{ $t=$_.Timestamp.Ticks; $_.CounterSamples | %%{ \"$t|$($_.Path)|$($_.CookedValue)\" } }") % (pid, pid)
    text = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, timeout=90).stdout
    use, mem = {}, {}
    for line in text.splitlines():
        if line.count("|") != 2:
            continue
        t, path, v = line.split("|")
        luid = path.split("_luid_")[1].split("_phys")[0] if "_luid_" in path else "?"
        v = float(v.replace(",", "."))
        if "utilization" in path.lower():
            eng = path.split("_eng_")[1].split(")")[0]
            use.setdefault((luid, eng), {}).setdefault(t, 0)
            use[(luid, eng)][t] += v
        else:
            mem[luid] = max(mem.get(luid, 0), v / 1e6)
    busy = {}
    for (luid, _), by in use.items():
        busy[luid] = max(busy.get(luid, 0), round(sum(by.values()) / len(by), 1))
    return {"busy_percent": busy, "memory_mb": {k: round(v) for k, v in mem.items()}}


def start(*args):
    p = subprocess.Popen([sys.executable, __file__, str(ROOT), *args], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    for line in p.stdout:
        if line.startswith("ready "):
            p.real = int(line.split()[1])
            return p
    raise RuntimeError("did not start: " + " ".join(args))


def one(pair):
    free = psutil.virtual_memory().available
    p = start("child", *pair.split("+"))
    proc = psutil.Process(p.real)
    time.sleep(2)
    got = {"ram_private_mb": round(proc.memory_info().private / 1e6),
           "system_ram_taken_mb": round((free - psutil.virtual_memory().available) / 1e6)}
    p.stdin.write("go\n")
    p.stdin.flush()
    time.sleep(3)
    box = {}
    t = threading.Thread(target=lambda: box.update(counters(p.real)))
    cpu0, t0 = sum(proc.cpu_times()[:2]), time.perf_counter()
    t.start()
    time.sleep(12)
    got["cpu_percent_of_pc"] = round((sum(proc.cpu_times()[:2]) - cpu0) / (time.perf_counter() - t0) / os.cpu_count() * 100, 1)
    t.join()
    got.update(box)
    got["step_ms"] = json.loads(p.stdout.readline())
    p.wait()
    return got


def main():
    out = {"setup": {"fps": FPS, "seconds": SECONDS, "date": time.strftime("%Y-%m-%d")}, "alone": {}, "gpu_busy": {}}
    chips = list(CHIPS)
    try:
        build("CUDA", "CUDA")
        chips.append("CUDA")
    except Exception:                                           # noqa: BLE001 - no NVIDIA card
        pass
    pairs = ["%s+%s" % (d, r) for d in chips for r in chips]
    path = HERE / ("res_%s.json" % os.environ.get("BENCH_LABEL", "nuc"))
    out["capacity"] = json.loads(path.read_text(encoding="utf-8")).get("capacity", {}) if path.is_file() else {}
    for case in ("alone", "gpu_busy"):
        other = start("hog") if case == "gpu_busy" else None
        try:
            for pair in pairs:
                try:
                    out[case][pair] = one(pair)
                except Exception as e:                          # noqa: BLE001
                    out[case][pair] = {"error": str(e)[:200]}
                print(case, pair, out[case][pair], flush=True)
                path.write_bytes(json.dumps(out, indent=1).encode())
        finally:
            if other:
                other.kill()
    for pair in [] if os.environ.get("SKIP_CAPACITY") else pairs:
        r = subprocess.run([sys.executable, __file__, str(ROOT), "capacity", *pair.split("+")],
                           capture_output=True, text=True, timeout=600)
        try:
            out["capacity"][pair] = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            out["capacity"][pair] = {"error": r.stderr[-200:]}
        print("capacity", pair, out["capacity"][pair], flush=True)
        path.write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    kind = sys.argv[2] if len(sys.argv) > 2 else ""
    if kind == "child":
        child(sys.argv[3], sys.argv[4])
    elif kind == "capacity":
        capacity(sys.argv[3], sys.argv[4])
    elif kind == "hog":
        hog()
    else:
        main()
