"""How many CCTV cameras can this PC's face recognition follow, per device mix?

    python tools/face_ov_cams.py run <mix> [--cams 1,2,4,8] [--det 320] [--seconds 20]
    python tools/face_ov_cams.py table                     merge .local/face/bench/cams_*.json into one table

N simulated cameras send 640x360 frames at 10 fps (what config/cameras.json's ffmpeg gives: scale=640, fps=10).
A camera keeps ONLY its newest unprocessed frame (a late frame is dropped, never queued: a queue would show
old faces). Each pipeline (one det + one embedding engine, like the friend's engine) serves one frame at a time.
A mix is one or more pipelines side by side (spread): cameras are shared between them as they get free.
Reported per N: frame latency p50/p95/p99 (arrival to answer), frames dropped, answered fps.
A mix SUSTAINS N cameras when under 1 % of frames are dropped and p95 latency <= 2 frame periods.
Same rules as tools/face_ov_bench.py (friend's python, openvino on PYTHONPATH, low priority, BENCH_LOCK).
Why: docs/experiments/experiment-records.md "Face on the NPU" (user 2026-12-02: multi-camera CCTV).
"""
import argparse
import json
import queue
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import face_ov_bench as B                                            # noqa: E402

MIXES = {
    "cuda": ["ort_cuda/ort_cuda"],
    "igpu_det_npu_rec": ["ov:GPU.0/ov:NPU"],
    "cuda_det_npu_rec": ["ort_cuda/ov:NPU"],
    "igpu": ["ov:GPU.0/ov:GPU.0"],
    "npu": ["ov:NPU/ov:NPU"],
    "cpu": ["ort_cpu/ort_cpu"],
    "ov_cpu": ["ov:CPU/ov:CPU"],
    "spread_cuda_igpu_npu": ["ort_cuda/ort_cuda", "ov:GPU.0/ov:NPU"],
}
FPS = 10.0


def frames(n=24):
    """640x360 CCTV-like frames: one registered face about 60 px wide (a person a few metres away) in a grey scene."""
    import cv2
    rng = np.random.default_rng(5)
    people = B.gallery()
    app = B.build("ort_cpu", (640, 640))
    out = []
    for pid, emb, path in people:
        img = cv2.imread(str(path)) if path.exists() else None
        if img is None:
            continue
        k = 1024.0 / max(img.shape[:2])
        if k < 1:
            img = cv2.resize(img, None, fx=k, fy=k)
        bb, _ = app.det_model.detect(img, max_num=0, metric="default")
        if len(bb) == 0:
            continue
        x1, y1, x2, y2 = bb[int(np.argmax(bb[:, 4])), :4]
        f = 60.0 / (x2 - x1)
        small = cv2.resize(img, (max(int(img.shape[1] * f), 8), max(int(img.shape[0] * f), 8)), interpolation=cv2.INTER_AREA)[:340, :620]
        fr = np.full((360, 640, 3), 110, np.uint8)
        fr = np.clip(fr + rng.normal(0, 4, fr.shape), 0, 255).astype(np.uint8)
        ox, oy = int(rng.integers(0, 640 - small.shape[1] + 1)), int(rng.integers(0, 360 - small.shape[0] + 1))
        fr[oy:oy + small.shape[0], ox:ox + small.shape[1]] = small
        out.append(fr)
        if len(out) >= n:
            break
    return out


def one_run(apps, frs, cams, seconds):
    slots = [None] * cams                    # newest unprocessed frame of each camera: (frame, arrival time)
    lock = threading.Lock()
    done = []                                # latency ms per answered frame
    stats = {"sent": 0, "dropped": 0}
    stop = threading.Event()
    wake = threading.Event()

    def camera(i):
        t0 = time.perf_counter() + (i / max(cams, 1)) / FPS             # cameras are not in lockstep
        k = 0
        while not stop.is_set():
            t0 += 1.0 / FPS
            time.sleep(max(0.0, t0 - time.perf_counter()))
            with lock:
                if slots[i] is not None:
                    stats["dropped"] += 1
                stats["sent"] += 1
                slots[i] = (frs[(i * 5 + k) % len(frs)], time.perf_counter())
            k += 1
            wake.set()

    def worker(app):
        rr = 0
        while not stop.is_set():
            job = None
            with lock:
                for j in range(cams):
                    c = (rr + j) % cams
                    if slots[c] is not None:
                        job, slots[c], rr = slots[c], None, c + 1
                        break
            if job is None:
                wake.wait(0.01)
                wake.clear()
                continue
            B.step(app, job[0])
            done.append((time.perf_counter() - job[1]) * 1000)

    ths = [threading.Thread(target=camera, args=(i,), daemon=True) for i in range(cams)]
    ths += [threading.Thread(target=worker, args=(a,), daemon=True) for a in apps]
    t0 = time.perf_counter()
    for t in ths:
        t.start()
    time.sleep(seconds)
    stop.set()
    for t in ths:
        t.join(timeout=5)
    el = time.perf_counter() - t0
    lat = done or [0.0]
    sent = max(stats["sent"], 1)
    return {"cams": cams, "p50": B.pct(lat, 50), "p95": B.pct(lat, 95), "p99": B.pct(lat, 99),
            "droppedPct": round(100.0 * (stats["sent"] - len(done)) / sent, 1), "answeredFps": round(len(done) / el, 1),
            "sustains": bool((stats["sent"] - len(done)) / sent < 0.01 and B.pct(lat, 95) <= 2000.0 / FPS)}


def run(mix, cams_list, det, seconds):
    with B.BenchLock():
        B.low_priority()
        B.DET_SIZE = det
        frs = frames()
        apps = [B.build(cfg, (det, det)) for cfg in MIXES[mix]]
        for a in apps:
            for f in frs[:6]:
                B.step(a, f)
        gpu = B.Sampler()
        rows = []
        for n in cams_list:
            gpu.start()
            r = one_run(apps, frs, n, seconds)
            r.update(gpu.stop())
            rows.append(r)
            print(json.dumps(r))
            if not r["sustains"] and r["droppedPct"] > 50:
                break                                                   # far past the limit: bigger N says nothing new
    B.OUT.mkdir(parents=True, exist_ok=True)
    (B.OUT / ("cams_%s_%d.json" % (mix, det))).write_text(json.dumps({"mix": mix, "pipelines": MIXES[mix], "detSize": det, "rows": rows}, indent=1), encoding="utf-8")


def table():
    for p in sorted(B.OUT.glob("cams_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        best = max([r["cams"] for r in d["rows"] if r["sustains"]] or [0])
        print("%-24s det %d  sustains %d cams | " % (d["mix"], d["detSize"], best) + " | ".join(
            "%d: p50 %.0f p95 %.0f drop %.1f%%" % (r["cams"], r["p50"], r["p95"], r["droppedPct"]) for r in d["rows"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "table"])
    ap.add_argument("mix", nargs="?")
    ap.add_argument("--cams", default="1,2,4,8")
    ap.add_argument("--det", type=int, default=320)
    ap.add_argument("--seconds", type=int, default=20)
    a = ap.parse_args()
    if a.cmd == "table":
        table()
    else:
        run(a.mix, [int(x) for x in a.cams.split(",")], a.det, a.seconds)


if __name__ == "__main__":
    main()
