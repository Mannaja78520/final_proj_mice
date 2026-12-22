"""Benchmark the staged multi-camera face pipeline (detect -> align -> embed -> match) on this PC.

    python tools/face_ov_pipeline_bench.py sweep [--det 320] [--seconds 8]
    python tools/face_ov_pipeline_bench.py run [--det 320] [--cams 1,2,4,8,16] [--seconds 15] [--name staged_spread]
    python tools/face_ov_pipeline_bench.py router [--det 320] [--cams 1,2,4,8,16]
    python tools/face_ov_pipeline_bench.py table

Runs with the friend's python (Face_Regonize/backend/.venv/Scripts/python.exe) and
PYTHONPATH=<your openvino package folder> (openvino), low priority, and BENCH_LOCK (one timing benchmark at a time).
Compares staged pipeline against single pipeline (cuda) and 2-lane spread (spread_cuda_igpu_npu)
at det 320 and 640 on 1/2/4/8/16 simulated 10 fps cameras.
Why: handoff/tasks/staged-pipeline-1202.md (2026-12-02).
"""
import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "apps" / "faces"))

import face_ov_bench as B                                            # noqa: E402
import face_ov_cams as C                                             # noqa: E402
import ov_pipeline as ovp                                            # noqa: E402
import ov_session as ovs                                             # noqa: E402

FPS = 10.0
BASELINE_DIR = Path(os.environ.get("MICE_FACE_BASELINE_DIR") or ROOT / ".local" / "face" / "raw" / "bench")   # per-PC data folder
MODEL_DIR = Path.home() / ".insightface" / "models" / "buffalo_l"


class PipelineBenchLock:
    """Exclusive BENCH_LOCK in the main repo folder; always cleaned up on exit or failure."""

    def __init__(self, tag="gemini staged-pipeline-1202"):
        self.tag = tag
        self.lock = B.LOCK

    def __enter__(self):
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        while self.lock.exists() and time.time() - self.lock.stat().st_mtime < 7200:
            time.sleep(10)
        self.lock.write_text("%s %s\n" % (self.tag, time.strftime("%Y-%m-%d %H:%M:%S")), encoding="utf-8")
        return self

    def __exit__(self, *a):
        try:
            self.lock.unlink()
        except OSError:
            pass


def _enable_cuda():
    try:
        sys.path.insert(0, str(B.FRIEND / "backend"))
        from app.face_recognition import cuda_dlls
        cuda_dlls.enable()
    except Exception:                                                # noqa: BLE001
        pass


def _model_files():
    return {"det": str(MODEL_DIR / "det_10g.onnx"), "rec": str(MODEL_DIR / "w600k_r50.onnx")}


def _gallery_arrays():
    people = B.gallery()
    ids = [p[0] for p in people]
    mat = np.stack([p[1] for p in people]).astype(np.float32) if people else np.empty((0, 512), np.float32)
    return ids, mat


def _bench_lane(stage, spec, samples, det_size, cache_dir, seconds, core):
    files = _model_files()
    mfile = files["det"] if stage == "detect" else files["rec"]
    lane = ovp.DeviceLane(stage, spec, model_file=mfile, det_size=(det_size, det_size),
                          cache_dir=cache_dir, core=core)
    bs = lane.batch_size
    for i in range(min(4, len(samples))):
        if stage == "detect":
            lane.run_detect(samples[i])
        else:
            lane.run_embed_batch([samples[(i + k) % len(samples)] for k in range(bs)])

    stop = threading.Event()
    lats = []
    lat_lock = threading.Lock()
    done_items = [0]

    def worker(wid):
        k = wid
        n = len(samples)
        while not stop.is_set():
            t0 = time.perf_counter()
            if stage == "detect":
                lane.run_detect(samples[k % n])
                items = 1
            else:
                batch = [samples[(k + j) % n] for j in range(bs)]
                lane.run_embed_batch(batch)
                items = bs
            ms = (time.perf_counter() - t0) * 1000.0
            with lat_lock:
                lats.append(ms)
                done_items[0] += items
            k += 1

    ths = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(lane.requests)]
    t0 = time.perf_counter()
    for th in ths:
        th.start()
    time.sleep(seconds)
    stop.set()
    for th in ths:
        th.join(timeout=5.0)
    el = max(1e-6, time.perf_counter() - t0)
    return {
        "engine": lane.engine,
        "requests": lane.requests,
        "batchSize": lane.batch_size,
        "hint": lane.hint,
        "fps": round(done_items[0] / el, 1),
        "p50": B.pct(lats, 50) if lats else 0.0,
        "p95": B.pct(lats, 95) if lats else 0.0,
        "p99": B.pct(lats, 99) if lats else 0.0,
        "ok": True,
    }


def _make_crops(frs, det_size):
    from insightface.utils import face_align
    app = B.build("ort_cpu", (det_size, det_size))
    crops = []
    for fr in frs:
        bb, kpss = app.det_model.detect(fr, max_num=0, metric="default")
        if len(bb) > 0:
            crops.append(face_align.norm_crop(fr, landmark=kpss[0], image_size=112))
    return crops


def sweep(det_size, seconds):
    """Per-PC sweep: try requestCounts (1/2/4) and embedBatchSizes (1/2/4) per device, stop when p95 gets worse."""
    cfg = ovs.load_config()
    pcfg = cfg.get("pipeline", {})
    req_counts = [int(x) for x in pcfg.get("requestCounts", [1, 2, 4])]
    emb_batches = [int(x) for x in pcfg.get("embedBatchSizes", [1, 2, 4])]
    det_engines = [l["engine"] for l in pcfg.get("stages", {}).get("detect", {}).get("lanes", [])]
    emb_engines = [l["engine"] for l in pcfg.get("stages", {}).get("embed", {}).get("lanes", [])]

    with PipelineBenchLock():
        B.low_priority()
        _enable_cuda()
        import openvino as ov
        core = ov.Core()
        cache = ROOT / cfg.get("cacheFolder", ".local/face/cache")
        frs = C.frames(24)
        crops = _make_crops(frs, det_size)

        det_all, det_best = [], []
        for eng in det_engines:
            rows = []
            prev_best_p95 = None
            for reqs in req_counts:
                spec = {"engine": eng, "requests": reqs, "batchSize": 1,
                        "hint": "THROUGHPUT" if reqs > 1 else "LATENCY"}
                try:
                    r = _bench_lane("detect", spec, frs, det_size, cache, seconds, core)
                except Exception as exc:                                 # noqa: BLE001
                    r = {**spec, "fps": 0.0, "p50": 0.0, "p95": 0.0, "p99": 0.0, "ok": False,
                         "error": str(exc).splitlines()[-1][:160]}
                    det_all.append(r)
                    print("SWEEP detect", json.dumps(r), flush=True)
                    break
                rows.append(r)
                det_all.append(r)
                print("SWEEP detect", json.dumps(r), flush=True)
                if prev_best_p95 is not None and r["p95"] > prev_best_p95:
                    break                                            # stop when p95 gets worse
                prev_best_p95 = r["p95"] if prev_best_p95 is None else min(prev_best_p95, r["p95"])
            best = ovp.select_best_requests(rows)
            if best:
                det_best.append(best)

        emb_all, emb_best = [], []
        for eng in emb_engines:
            best_for_eng = None
            for bs in emb_batches:
                rows = []
                prev_best_p95 = None
                for reqs in req_counts:
                    spec = {"engine": eng, "requests": reqs, "batchSize": bs,
                            "hint": "THROUGHPUT" if reqs > 1 else "LATENCY"}
                    try:
                        r = _bench_lane("embed", spec, crops, det_size, cache, seconds, core)
                    except Exception as exc:                             # noqa: BLE001
                        r = {**spec, "fps": 0.0, "p50": 0.0, "p95": 0.0, "p99": 0.0, "ok": False,
                             "error": str(exc).splitlines()[-1][:160]}
                        emb_all.append(r)
                        print("SWEEP embed", json.dumps(r), flush=True)
                        break
                    rows.append(r)
                    emb_all.append(r)
                    print("SWEEP embed", json.dumps(r), flush=True)
                    if prev_best_p95 is not None and r["p95"] > prev_best_p95:
                        break
                    prev_best_p95 = r["p95"] if prev_best_p95 is None else min(prev_best_p95, r["p95"])
                cand = ovp.select_best_requests(rows)
                if cand and (best_for_eng is None or (cand["fps"] > best_for_eng["fps"] and cand["p95"] <= best_for_eng["p95"] * 1.25)):
                    best_for_eng = cand
            if best_for_eng:
                emb_best.append(best_for_eng)

    out = {
        "detSize": det_size,
        "seconds": seconds,
        "all": {"detect": det_all, "embed": emb_all},
        "best": {"detect": det_best, "embed": emb_best},
    }
    B.OUT.mkdir(parents=True, exist_ok=True)
    p = B.OUT / ("pipeline_sweep_%d.json" % det_size)
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("SAVED", p, flush=True)
    return out


def _one_cam_run(det_lanes, emb_lanes, frs, cams, seconds, cfg, gallery_ids, gallery_mat):
    pipe = ovp.StagedPipeline(
        cams, det_lanes, emb_lanes, cfg=cfg,
        gallery_ids=gallery_ids, gallery_matrix=gallery_mat)
    stop = threading.Event()

    def camera(i):
        t0 = time.perf_counter() + (i / max(cams, 1)) / FPS
        k = 0
        while not stop.is_set():
            t0 += 1.0 / FPS
            rem = t0 - time.perf_counter()
            if rem > 0:
                time.sleep(rem)
            if stop.is_set():
                break
            pipe.submit(i, frs[(i * 5 + k) % len(frs)], now=time.perf_counter())
            k += 1

    pipe.start()
    t0 = time.perf_counter()
    ths = [threading.Thread(target=camera, args=(i,), daemon=True) for i in range(cams)]
    for th in ths:
        th.start()
    time.sleep(seconds)
    stop.set()
    for th in ths:
        th.join(timeout=5.0)
    el = time.perf_counter() - t0
    pipe.stop(timeout=5.0)
    st = pipe.stats(elapsed=el)
    st["cams"] = cams
    st["sustains"] = bool(st["droppedPct"] < 1.0 and st["p95"] <= 2000.0 / FPS)
    return st


def run_bench(det_size, cams_list, seconds, name, profile_path=None):
    """Run staged multi-camera benchmark across `cams_list` at `det_size`."""
    cfg = ovs.load_config()
    pcfg = cfg.get("pipeline", {})
    if profile_path and Path(profile_path).exists():
        prof = json.loads(Path(profile_path).read_text(encoding="utf-8"))
        det_specs = prof["best"]["detect"]
        emb_specs = prof["best"]["embed"]
    else:
        det_specs = pcfg.get("stages", {}).get("detect", {}).get("lanes", [])
        emb_specs = pcfg.get("stages", {}).get("embed", {}).get("lanes", [])

    with PipelineBenchLock():
        B.low_priority()
        _enable_cuda()
        import openvino as ov
        core = ov.Core()
        cache = ROOT / cfg.get("cacheFolder", ".local/face/cache")
        files = _model_files()
        frs = C.frames(24)
        g_ids, g_mat = _gallery_arrays()
        det_lanes = [
            ovp.DeviceLane("detect", sp, model_file=files["det"], det_size=(det_size, det_size),
                           cache_dir=cache, core=core)
            for sp in det_specs
        ]
        emb_lanes = [
            ovp.DeviceLane("embed", sp, model_file=files["rec"], cache_dir=cache, core=core)
            for sp in emb_specs
        ]
        # Warmup every lane before timing
        dummy_crop = np.zeros((112, 112, 3), dtype=np.uint8)
        for dl in det_lanes:
            for f in frs[:4]:
                dl.run_detect(f)
        for el in emb_lanes:
            for _ in range(4):
                el.run_embed_batch([dummy_crop] * el.batch_size)

        rows = []
        for n in cams_list:
            gpu = B.Sampler()
            gpu.start()
            r = _one_cam_run(det_lanes, emb_lanes, frs, n, seconds, cfg, g_ids, g_mat)
            r.update(gpu.stop())
            rows.append(r)
            print(json.dumps({k: r[k] for k in ("cams", "p50", "p95", "p99", "droppedPct", "answeredFps",
                                                "sustains", "pkgW", "gpuW", "vramMB", "gpuUtilPct")}), flush=True)
            if not r["sustains"] and r["droppedPct"] > 50:
                break

    B.OUT.mkdir(parents=True, exist_ok=True)
    out = {
        "name": name,
        "detSize": det_size,
        "detectLanes": det_specs,
        "embedLanes": emb_specs,
        "rows": rows,
    }
    p = B.OUT / ("pipeline_%s_%d.json" % (name, det_size))
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("SAVED", p, flush=True)
    return out


def router_cmd(det_size, cams_list):
    cfg = ovs.load_config()
    p = B.OUT / ("pipeline_sweep_%d.json" % det_size)
    prof = json.loads(p.read_text(encoding="utf-8"))["best"]
    for c in cams_list:
        v = ovp.decide_pipeline(c, FPS, prof, cfg)
        print("%2d cams (det %d): %s | sustains=%s" % (c, det_size, v["reason"], v["sustains"]))


def table():
    for folder, pat in ((BASELINE_DIR, "cams_*.json"), (B.OUT, "pipeline_*.json")):
        if not folder.exists():
            continue
        for p in sorted(folder.glob(pat)):
            if "sweep_" in p.name:
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            label = d.get("name") or d.get("mix") or p.stem
            best = max([r["cams"] for r in d["rows"] if r["sustains"]] or [0])
            print("%-26s det %d  sustains %2d cams | " % (label, d["detSize"], best) + " | ".join(
                "%d: p50=%.0f p95=%.0f drop=%.1f%% fps=%.0f pkgW=%s gpuW=%s" % (
                    r["cams"], r["p50"], r["p95"], r["droppedPct"], r["answeredFps"],
                    r.get("pkgW"), r.get("gpuW")) for r in d["rows"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sweep", "run", "router", "table"])
    ap.add_argument("--det", type=int, default=320)
    ap.add_argument("--cams", default="1,2,4,8,16")
    ap.add_argument("--seconds", type=int, default=15)
    ap.add_argument("--name", default="staged_spread")
    ap.add_argument("--profile", default=None)
    a = ap.parse_args()
    cams_list = [int(x) for x in a.cams.split(",")]
    if a.cmd == "sweep":
        sweep(a.det, a.seconds)
    elif a.cmd == "run":
        run_bench(a.det, cams_list, a.seconds, a.name, a.profile)
    elif a.cmd == "router":
        router_cmd(a.det, cams_list)
    else:
        table()


if __name__ == "__main__":
    main()
