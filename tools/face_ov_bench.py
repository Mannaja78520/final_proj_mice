"""Measure once per PC: may face recognition run on the Intel NPU / iGPU instead of CUDA / CPU?

    python tools/face_ov_bench.py run <config> [--photos DIR] [--seconds N]    one config, own process
    python tools/face_ov_bench.py report [--write]                              merge, judge, save verdict
    python tools/face_ov_bench.py configs                                       list the config names

Must run with the friend's python (insightface + onnxruntime; Face_Regonize/backend/.venv) and
openvino importable (PYTHONPATH). A config = which engine runs det_10g and w600k_r50:
ort_cpu (onnxruntime CPU, the bar on a PC with no NVIDIA), ort_cuda (what the friend ships), and the
OpenVINO devices CPU / GPU.0 (iGPU) / NPU, also split (det on one, rec on another).
Each `run` is its own process (clean RSS / VRAM numbers), low priority, writes
.local/face/bench/<config>.json + .npz (raw: per query ms, faces, box, embedding).
Queries: every registered person's profile photo (their stored embedding is the gallery) in 4 camera-like
variants (clean, jpeg+downscale, dark+noise, blur). The registered photos are real people:
nothing but counts and numbers is ever printed or saved to git.
`report` judges with config/face_openvino.json tolerances (user 2026-12-02): identity rate -0.5 points,
wrong-person matches never more, faces found -1 per 100, embedding cosine mean >= 0.98.
Why: docs/experiments/experiment-records.md "Face on the NPU".
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "faces"))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / ".local" / "face" / "bench"
# The friend's folder sits beside our tree (any drive, any install root).
FRIEND = Path(os.environ.get("FACE_REGONIZE") or next(
    (p / "Face_Regonize" for p in ROOT.parents if (p / "Face_Regonize").is_dir()), ROOT.parent / "Face_Regonize"))
DET = (320, 320)
DET_SIZE = 320

# config name -> (det engine, rec engine); engine = ort_cpu | ort_cuda | ov:<DEVICE>
CONFIGS = {
    "ort_cuda": ("ort_cuda", "ort_cuda"),
    "ort_cpu": ("ort_cpu", "ort_cpu"),
    "ov_cpu": ("ov:CPU", "ov:CPU"),
    "ov_igpu": ("ov:GPU.0", "ov:GPU.0"),
    "ov_npu": ("ov:NPU", "ov:NPU"),
    "ov_igpu_det_npu_rec": ("ov:GPU.0", "ov:NPU"),
    "ov_cpu_det_npu_rec": ("ov:CPU", "ov:NPU"),
    "ort_cuda_det_npu_rec": ("ort_cuda", "ov:NPU"),
}


LOCK = os.environ.get("MICE_BENCH_LOCK")     # None = bench_lock's own default under this tree


class BenchLock:
    """One timing benchmark at a time on this PC: delegates to the shared atomic BENCH_LOCK."""

    def __enter__(self):
        from bench_lock import timing_lock
        self._ctx = timing_lock("face_ov_bench", path=LOCK)
        return self._ctx.__enter__()

    def __exit__(self, *a):
        return self._ctx.__exit__(*a)


def engines(cfg):
    """(det engine, rec engine) of a config name: a row of CONFIGS, or "det/rec" (e.g. ov:GPU.0/ov:NPU)."""
    if cfg in CONFIGS:
        return CONFIGS[cfg]
    det, rec = cfg.split("/")
    return det, rec


def fname(cfg):
    return cfg.replace(":", "-").replace("/", "__")


def low_priority():
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:                                           # noqa: BLE001
        pass


def gallery():
    """[(person id, 512 float32 embedding, photo path)] of every registered person."""
    base = FRIEND / "backend" if (FRIEND / "backend/database/app.db").is_file() else FRIEND
    c = sqlite3.connect(str(base / "database" / "app.db"))
    rows = c.execute("select id, image_path, embedding from person where embedding is not null order by id").fetchall()
    return [(r[0], np.frombuffer(r[2], np.float32).copy(), base / "storage" / r[1].replace("\\", "/")) for r in rows]


def variants(img):
    import cv2
    rng = np.random.default_rng(7)
    h, w = img.shape[:2]
    s = 640.0 / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)))
    ok, buf = cv2.imencode(".jpg", cv2.resize(img, None, fx=0.5, fy=0.5), [cv2.IMWRITE_JPEG_QUALITY, 35])
    low = cv2.resize(cv2.imdecode(buf, 1), (img.shape[1], img.shape[0]))
    dark = np.clip(img.astype(np.float32) * 0.5 + rng.normal(0, 6, img.shape), 0, 255).astype(np.uint8)
    return {"clean": img, "lowres": low, "dark": dark, "blur": cv2.GaussianBlur(img, (0, 0), 3)}


def build(cfg, det_size=DET):
    from insightface.app import FaceAnalysis
    det, rec = engines(cfg)
    cuda = "ort_cuda" in (det, rec)
    if cuda:
        sys.path.insert(0, str(FRIEND / "backend"))
        from app.face_recognition import cuda_dlls
        cuda_dlls.enable()
    prov = ["CUDAExecutionProvider", "CPUExecutionProvider"] if cuda else ["CPUExecutionProvider"]
    app = FaceAnalysis(name="buffalo_l", providers=prov, allowed_modules=["detection", "recognition"])
    app.prepare(ctx_id=0 if cuda else -1, det_size=det_size)
    import ov_session
    for key, eng in (("det", det), ("rec", rec)):
        if eng.startswith("ov:"):
            files = ov_session.model_files(app)
            m = app.det_model if key == "det" else app.models["recognition"]
            size = det_size if key == "det" else tuple(m.input_size)
            m.session = ov_session.OVSession(files[key], eng[3:], str(OUT / "cache"), size=size)
    if (det, rec) == ("ort_cuda", "ort_cuda"):
        assert "CUDAExecutionProvider" in app.models["recognition"].session.get_providers(), "CUDA did not start"
    return app


def step(app, img):
    from insightface.app.common import Face
    bboxes, kpss = app.det_model.detect(img, max_num=0, metric="default")
    faces = [Face(bbox=bboxes[i, :4], kps=kpss[i], det_score=bboxes[i, 4]) for i in range(bboxes.shape[0])]
    for f in faces:
        app.models["recognition"].get(img, f)
    return faces


class Sampler:
    """Package power (Windows Energy Meter, RAPL, mW) and GPU power / memory (nvidia-smi) while a block runs."""

    def __init__(self):
        self.pkg, self.gpu, self.vram, self.util = [], [], [], []
        self._procs = []

    def start(self):
        self._procs = [
            subprocess.Popen(["typeperf", r"\Energy Meter(RAPL_Package0_PKG)\Power", "-si", "1"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)),
            subprocess.Popen(["nvidia-smi", "--query-gpu=power.draw,memory.used,utilization.gpu", "--format=csv,noheader,nounits", "-lms", "500"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))]
        for p, fn in zip(self._procs, (self._read_pkg, self._read_gpu)):
            threading.Thread(target=fn, args=(p,), daemon=True).start()

    def _read_pkg(self, p):
        for line in p.stdout:
            try:
                self.pkg.append(float(line.split(",")[1].strip('"\n ')) / 1000.0)
            except (IndexError, ValueError):
                pass

    def _read_gpu(self, p):
        for line in p.stdout:
            try:
                w, m, u = line.split(",")
                self.gpu.append(float(w))
                self.vram.append(float(m))
                self.util.append(float(u))
            except ValueError:
                pass

    def stop(self):
        for p in self._procs:
            p.kill()
        return {"pkgW": round(float(np.mean(self.pkg)), 2) if self.pkg else None,
                "gpuW": round(float(np.mean(self.gpu)), 2) if self.gpu else None,
                "vramMB": round(float(np.max(self.vram)), 0) if self.vram else None,
                "gpuUtilPct": round(float(np.mean(self.util)), 1) if self.util else None}


FACE_PX = (12, 16, 20, 24, 32, 48, 80)


def scenes(people):
    """[(person id, face px, 640x360 frame, true box)]: each registered photo shrunk so the face is
    `px` wide and dropped at a random spot in a frame like the hub's (ffmpeg scale=640, 10 fps)."""
    import cv2
    rng = np.random.default_rng(11)
    app = build("ort_cpu", (640, 640))
    out = []
    for pid, emb, path in people:
        img = cv2.imread(str(path)) if path.exists() else None
        if img is None:
            continue
        h, w = img.shape[:2]
        k = 1024.0 / max(h, w)
        if k < 1:
            img = cv2.resize(img, (int(w * k), int(h * k)))
        bb, _ = app.det_model.detect(img, max_num=0, metric="default")
        if len(bb) == 0:
            continue
        x1, y1, x2, y2 = bb[int(np.argmax(bb[:, 4])), :4]
        for px in FACE_PX:
            f = px / float(x2 - x1)
            small = cv2.resize(img, (max(int(img.shape[1] * f), 8), max(int(img.shape[0] * f), 8)), interpolation=cv2.INTER_AREA)
            if small.shape[0] > 340 or small.shape[1] > 620:
                small = small[:340, :620]
            frame = np.full((360, 640, 3), img.reshape(-1, 3).mean(0), np.uint8)
            frame = np.clip(frame + rng.normal(0, 4, frame.shape), 0, 255).astype(np.uint8)
            fx1, fy1 = int(x1 * f), int(y1 * f)
            ox = int(rng.integers(0, max(1, 640 - small.shape[1])))
            oy = int(rng.integers(0, max(1, 360 - small.shape[0])))
            frame[oy:oy + small.shape[0], ox:ox + small.shape[1]] = small
            out.append((pid, px, frame, np.array([ox + fx1, oy + fy1, ox + fx1 + px, oy + fy1 + (y2 - y1) * f], np.float32)))
    return out


def size_test(cfg, sizes):
    """Recall / identity / time per detection size and face width, on the frames above (low priority, locked)."""
    import cv2
    with BenchLock():
        low_priority()
        people = gallery()
        G = {p[0]: p[1] / np.linalg.norm(p[1]) for p in people}
        Gm = np.stack(list(G.values()))
        ids = list(G.keys())
        sc = scenes(people)
        rows = []
        for sz in sizes:
            app = build(cfg, (sz, sz))
            for _, _, f, _ in sc[:8]:
                step(app, f)
            stat = {}
            ms = []
            for pid, px, frame, box in sc:
                t = time.perf_counter()
                faces = step(app, frame)
                ms.append((time.perf_counter() - t) * 1000)
                hit = [f for f in faces if iou(f.bbox, box) > 0.3]
                d = stat.setdefault(px, {"n": 0, "found": 0, "ok": 0, "wrong": 0})
                d["n"] += 1
                if hit:
                    d["found"] += 1
                    sim = Gm @ hit[0].normed_embedding
                    b = int(np.argmax(sim))
                    if sim[b] >= 0.45:
                        d["ok" if ids[b] == pid else "wrong"] += 1
            rows.append({"config": cfg, "detSize": sz, "ms": {"p50": pct(ms, 50), "p95": pct(ms, 95)},
                         "byFacePx": {str(k): v for k, v in sorted(stat.items())}})
            print(json.dumps(rows[-1]))
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / ("size_" + fname(cfg) + ".json")).write_text(json.dumps(rows, indent=1), encoding="utf-8")


def burn_cpu():
    """Busy loop (the Voice's and Ollama's CPU work stands in as this)."""
    x = np.random.rand(256, 256).astype(np.float32)
    while True:
        x = (x @ x) % 1.0 + 0.1


def burn_gpu(kind):
    """Saturate one GPU with the detector at 640: kind cuda = the RTX (Ollama / Whisper CUDA stand-in),
    igpu = the Intel iGPU (the Voice's OpenVINO Whisper stand-in)."""
    import ov_session
    sys.path.insert(0, str(FRIEND / "backend"))
    m = Path.home() / ".insightface" / "models" / "buffalo_l" / "det_10g.onnx"
    x = np.random.rand(1, 3, 640, 640).astype(np.float32)
    if kind == "cuda":
        import onnxruntime as ort
        from app.face_recognition import cuda_dlls
        cuda_dlls.enable()
        s = ort.InferenceSession(str(m), providers=["CUDAExecutionProvider"])
        name = s.get_inputs()[0].name
        names = [o.name for o in s.get_outputs()]
        while True:
            s.run(names, {name: np.repeat(x, 4, axis=0)[:1]})
    else:
        s = ov_session.OVSession(m, "GPU.0", str(OUT / "cache"), size=(640, 640))
        while True:
            s.run(None, {"x": x})


# scenario -> (load generators, CPU cores the face loop and the CPU burners may use)
SCENARIOS = {
    "this_pc": ({"gen": ["cuda", "cuda"], "cpu": 2}, None),               # RTX shared with LLM + hearing, a little CPU
    "nuc_like": ({"gen": ["igpu"], "cpu": 8}, list(range(14))),           # no NVIDIA: iGPU hearing + CPU LLM, 6P+8E mask
}


def load_test(cfg, scenario, seconds=60, hz=10.0):
    """The face loop paced at `hz` (the hub's 10 fps) beside synthetic load, per stage latency p50/p95/p99."""
    import cv2
    import psutil
    spec, mask = SCENARIOS[scenario]
    with BenchLock():
        low_priority()
        gens = []
        me = [sys.executable, str(Path(__file__).resolve())]
        env = dict(os.environ)
        for kind in spec["gen"]:
            gens.append(subprocess.Popen(me + ["gen", kind], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        for _ in range(spec["cpu"]):
            gens.append(subprocess.Popen(me + ["gen", "cpu"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        try:
            for g in gens:
                try:
                    psutil.Process(g.pid).nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                    if mask:
                        psutil.Process(g.pid).cpu_affinity(mask)
                except Exception:                                  # noqa: BLE001
                    pass
            if mask:
                psutil.Process().cpu_affinity(mask)
            people = gallery()
            frames = []
            for pid, emb, path in people[:40]:
                img = cv2.imread(str(path))
                if img is not None:
                    frames.append(variants(img)["clean"])
            app = build(cfg, (DET_SIZE, DET_SIZE))
            from insightface.app.common import Face
            for f in frames[:10]:
                step(app, f)
            time.sleep(3)
            sam = Sampler()
            sam.start()
            det_ms, rec_ms, tot_ms, late = [], [], [], 0
            t_end = time.perf_counter() + seconds
            tick = time.perf_counter()
            i = 0
            while time.perf_counter() < t_end:
                tick += 1.0 / hz
                im = frames[i % len(frames)]
                i += 1
                a = time.perf_counter()
                bb, kk = app.det_model.detect(im, max_num=0, metric="default")
                b = time.perf_counter()
                for j in range(bb.shape[0]):
                    app.models["recognition"].get(im, Face(bbox=bb[j, :4], kps=kk[j], det_score=bb[j, 4]))
                c = time.perf_counter()
                det_ms.append((b - a) * 1000)
                rec_ms.append((c - b) * 1000 / max(bb.shape[0], 1))
                tot_ms.append((c - a) * 1000)
                wait = tick - time.perf_counter()
                if wait > 0:
                    time.sleep(wait)
                else:
                    late += 1
            pw = sam.stop()
        finally:
            for g in gens:
                g.kill()
    res = {"config": cfg, "scenario": scenario, "detSize": DET_SIZE, "steps": len(tot_ms), "late": late, "power": pw,
           "det": {"p50": pct(det_ms, 50), "p95": pct(det_ms, 95), "p99": pct(det_ms, 99)},
           "rec": {"p50": pct(rec_ms, 50), "p95": pct(rec_ms, 95), "p99": pct(rec_ms, 99)},
           "step": {"p50": pct(tot_ms, 50), "p95": pct(tot_ms, 95), "p99": pct(tot_ms, 99)}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / ("load_%s_%s_%d.json" % (scenario, fname(cfg), DET_SIZE))).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res))


def pct(a, q):
    return round(float(np.percentile(a, q)), 2)


def run(cfg, photos=None, seconds=20):
    with BenchLock():
        return _run(cfg, seconds)


def _run(cfg, seconds):
    import cv2
    import psutil
    low_priority()
    OUT.mkdir(parents=True, exist_ok=True)
    people = gallery()
    queries = []
    for pid, emb, path in people:
        img = cv2.imread(str(path)) if path.exists() else None
        if img is None:
            continue
        for kind, v in variants(img).items():
            queries.append((pid, kind, v))
    proc = psutil.Process()
    idle = Sampler()
    idle.start()
    time.sleep(6)
    base = idle.stop()
    rss0 = proc.memory_info().rss / 1e6
    t0 = time.perf_counter()
    app = build(cfg)
    load_s = time.perf_counter() - t0
    for _, _, v in queries[:6]:                                  # warm-up: kernel pick, NPU first call
        step(app, v)
    sam = Sampler()
    sam.start()
    ms, found, boxes, embs = [], [], [], []
    for pid, kind, v in queries:
        t = time.perf_counter()
        faces = step(app, v)
        ms.append((time.perf_counter() - t) * 1000)
        found.append(len(faces))
        top = max(faces, key=lambda f: f.det_score) if faces else None
        boxes.append(top.bbox.astype(np.float32) if top else np.zeros(4, np.float32))
        embs.append(top.normed_embedding.astype(np.float32) if top else np.zeros(512, np.float32))
    # steady burst: how many steps per second and joules per step, same image over and over
    n, t_end, img = 0, time.perf_counter() + seconds, queries[0][2]
    burst = Sampler()
    burst.start()
    tb = time.perf_counter()
    while time.perf_counter() < t_end:
        step(app, img)
        n += 1
    el = time.perf_counter() - tb
    b = burst.stop()
    s = sam.stop()
    res = {"config": cfg, "engines": engines(cfg), "queries": len(queries), "loadS": round(load_s, 1),
           "ms": {"p50": pct(ms, 50), "p95": pct(ms, 95), "p99": pct(ms, 99), "mean": round(float(np.mean(ms)), 2)},
           "rssMB": round(proc.memory_info().rss / 1e6 - rss0, 0), "idle": base, "run": s, "burst": b,
           "burstPerS": round(n / el, 2),
           "burstJoulesPerStepPkg": round(b["pkgW"] * el / n, 3) if b["pkgW"] else None,
           "burstJoulesPerStepPkgAboveIdle": round(max(b["pkgW"] - base["pkgW"], 0) * el / n, 3) if b["pkgW"] and base["pkgW"] else None,
           "burstJoulesPerStepGpu": round(b["gpuW"] * el / n, 3) if b["gpuW"] else None,
           "burstJoulesPerStepGpuAboveIdle": round(max(b["gpuW"] - base["gpuW"], 0) * el / n, 3) if b["gpuW"] and base["gpuW"] else None}
    (OUT / (fname(cfg) + ".json")).write_text(json.dumps(res, indent=1), encoding="utf-8")
    np.savez_compressed(OUT / (fname(cfg) + ".npz"), ms=np.array(ms), found=np.array(found), boxes=np.array(boxes), embs=np.array(embs),
                        pid=np.array([q[0] for q in queries]), kind=np.array([q[1] for q in queries]))
    print(json.dumps(res))
    return res


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0, x2 - x1) * max(0, y2 - y1)
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def accuracy(cfg, ref, people, threshold):
    """Identity numbers of one config against the gallery (the stored embeddings), and vs `ref` (ort_cuda)."""
    d, r = np.load(OUT / (fname(cfg) + ".npz")), np.load(OUT / (fname(ref) + ".npz"))
    ids = [p[0] for p in people]
    G = np.stack([p[1] / np.linalg.norm(p[1]) for p in people])
    index = {p: i for i, p in enumerate(ids)}
    ok = wrong = unk_acc = unk_n = n = 0
    for k in range(len(d["pid"])):
        if d["found"][k] == 0:
            n += 1
            continue
        s = G @ d["embs"][k]
        own = index[str(d["pid"][k])]
        best = int(np.argmax(s))
        n += 1
        if s[best] >= threshold:
            if best == own:
                ok += 1
            else:
                wrong += 1
        s2 = s.copy()
        s2[own] = -1                                             # person left out of the gallery: any match is a wrong greeting
        unk_n += 1
        unk_acc += int(s2.max() >= threshold)
    both = (d["found"] > 0) & (r["found"] > 0)
    cos = np.sum(d["embs"][both] * r["embs"][both], axis=1)
    ious = [iou(d["boxes"][k], r["boxes"][k]) for k in np.where(both)[0]]
    return {"identityRate": round(100.0 * ok / n, 2), "wrongPerson": int(wrong), "falseAcceptLeaveOut": int(unk_acc),
            "facesFound": int((d["found"] > 0).sum()), "queries": int(n),
            "facesPer100Lost": round(100.0 * (int((r["found"] > 0).sum()) - int((d["found"] > 0).sum())) / n, 2),
            "extraFaces": int((d["found"] > 1).sum()),
            "cosMean": round(float(cos.mean()), 5), "cosMin": round(float(cos.min()), 4), "iouMean": round(float(np.mean(ious)), 4)}


def judge(a, bar, tol):
    """(inside the tolerance?, why not) of one config's accuracy numbers against today's path (user 2026-12-02)."""
    why = []
    if a["identityRate"] < bar["identityRate"] - tol["identityPoints"]:
        why.append("identity %.2f vs %.2f" % (a["identityRate"], bar["identityRate"]))
    if a["wrongPerson"] > bar["wrongPerson"] or a["falseAcceptLeaveOut"] > bar["falseAcceptLeaveOut"]:
        why.append("wrong-person matches %d/%d vs %d/%d" % (a["wrongPerson"], a["falseAcceptLeaveOut"], bar["wrongPerson"], bar["falseAcceptLeaveOut"]))
    if a["facesPer100Lost"] > tol["facesLostPer100"]:
        why.append("faces lost %.2f per 100" % a["facesPer100Lost"])
    if a["cosMean"] < tol["cosineMean"]:
        why.append("cosine %.4f" % a["cosMean"])
    return not why, "; ".join(why)


def available_engines():
    """Engines this PC can try: onnxruntime CPU always, CUDA when the NVIDIA card answers, OpenVINO devices that are not NVIDIA."""
    out = ["ort_cpu"]
    try:
        subprocess.run(["nvidia-smi", "-L"], check=True, capture_output=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out.insert(0, "ort_cuda")
    except Exception:                                            # noqa: BLE001
        pass
    import openvino as ov
    core = ov.Core()
    for d in core.available_devices:
        name = str(core.get_property(d, "FULL_DEVICE_NAME"))
        if "NVIDIA" not in name.upper():
            out.append("ov:" + d)
    return out


def foreign_gpu_pct(seconds=8):
    """Mean NVIDIA GPU use over a few seconds while none of OUR programs run (a game, a render, a video call)."""
    sam = Sampler()
    sam.start()
    time.sleep(seconds)
    return sam.stop().get("gpuUtilPct") or 0.0


def sub(*args):
    """One step of `auto` as its own process (clean memory numbers, own lock turn)."""
    subprocess.run([sys.executable, str(Path(__file__).resolve())] + [str(x) for x in args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def auto(seconds=40, reuse=False):
    """Measure this PC once and save the verdict (.local/face/face_openvino.json); the reason goes to the log.
    1) every engine alone: accuracy; 2) the accuracy-passing ones under load; 3) per stage the one with the
    lowest p95 under load, then that pair verified the same way; 4) ov_session.decide()."""
    import ov_session
    cfgj = ov_session.load_config()
    tol, people = cfgj["tolerance"], gallery()
    engs = available_engines()
    bar_e = engs[0]
    busy = foreign_gpu_pct() if bar_e == "ort_cuda" else 0.0
    if busy > cfgj["foreignGpuMaxPct"]:
        why = "not measured: another program uses %.0f %% of the NVIDIA GPU (limit %d %%); numbers taken now would be wrong. Run again when it is free" % (
            busy, cfgj["foreignGpuMaxPct"])
        ov_session.log(why)
        print(why)
        return None
    scen = "this_pc" if bar_e == "ort_cuda" else "nuc_like"
    stats = {}

    def measure(det, rec):
        cfg = "%s/%s" % (det, rec)
        if cfg not in stats:
            lf = OUT / ("load_%s_%s_%d.json" % (scen, fname(cfg), DET_SIZE))
            if not (reuse and lf.exists() and (OUT / (fname(cfg) + ".npz")).exists()):   # --reuse: measured already this session
                sub("run", cfg, "--seconds", 5)
                sub("load", cfg, "--scenario", scen, "--seconds", seconds, "--det", DET_SIZE)
            acc = accuracy(cfg, "%s/%s" % (bar_e, bar_e), people, cfgj["matchThreshold"])
            ld = json.loads((OUT / ("load_%s_%s_%d.json" % (scen, fname(cfg), DET_SIZE))).read_text(encoding="utf-8"))
            stats[cfg] = {"det": det, "rec": rec, "acc": acc, "load": ld, "p95": ld["step"]["p95"]}
        return stats[cfg]
    bar = measure(bar_e, bar_e)
    for e in engs[1:]:
        measure(e, e)
    for c in list(stats.values()):
        c["ok"], c["why"] = judge(c["acc"], bar["acc"], tol)
    good = [c for c in stats.values() if c["ok"] and c["det"] == c["rec"]]
    tie = cfgj.get("stageTie", 0.1)

    def best_stage(stage):
        """Fastest p95 under load; devices within `stageTie` of it count as equal and the one that frees most wins."""
        fastest = min(c["load"][stage]["p95"] for c in good)
        near = [c for c in good if c["load"][stage]["p95"] <= fastest * (1.0 + tie)]
        return min(near, key=lambda c: (ov_session.rank(c[stage], cfgj["freeOrder"]), c["load"][stage]["p95"]))
    best_det, best_rec = best_stage("det"), best_stage("rec")
    if best_det["det"] != best_rec["rec"]:
        mix = measure(best_det["det"], best_rec["rec"])
        mix["ok"], mix["why"] = judge(mix["acc"], bar["acc"], tol)
    best, why = ov_session.decide({"det": bar_e, "rec": bar_e, "p95": bar["p95"]}, list(stats.values()), tol, cfgj["freeOrder"],
                                  cfgj.get("p95Slack", 0.0))
    use = {}
    if best:
        use = {"det": best["det"][3:], "rec": best["rec"][3:]} if best["det"].startswith("ov:") and best["rec"].startswith("ov:") else {}
        if not use and best:
            why += " (a pair that keeps an onnxruntime stage is not switched by this adapter yet: path kept)"
    seen = max([v["load"]["power"].get("gpuUtilPct") or 0 for v in stats.values() if v["det"] != "ort_cuda" and v["rec"] != "ort_cuda"] or [0])
    verdict = {"foreignGpuPctBefore": busy, "gpuUtilPctWhileOnlyOpenVINORan": seen, "key": ov_session.hardware_key(DET_SIZE), "use": use, "reason": why, "scenario": scen, "detSize": DET_SIZE,
               "bar": {"engine": bar_e, "p95": bar["p95"]},
               "tried": {k: {"p95": v["p95"], "ok": v["ok"], "why": v["why"], "acc": v["acc"]} for k, v in stats.items()},
               "measuredAt": time.strftime("%Y-%m-%d %H:%M:%S")}
    ov_session.STATE.parent.mkdir(parents=True, exist_ok=True)
    ov_session.STATE.write_text(json.dumps(verdict, indent=1), encoding="utf-8")
    ov_session.log("verdict: " + why)
    print(why)
    return verdict


def report(write=False):
    import ov_session
    cfgj = ov_session.load_config()
    tol = cfgj["tolerance"]
    people = gallery()
    ref = "ort_cuda" if (OUT / "ort_cuda.npz").exists() else "ort_cpu"
    rows = []
    for p in sorted(q for q in OUT.glob("*.json") if not q.name.startswith(("size_", "load_"))):
        res = json.loads(p.read_text(encoding="utf-8"))
        res["acc"] = accuracy(res["config"], ref, people, cfgj["matchThreshold"])
        rows.append(res)
    bar = next((r for r in rows if r["config"] == ref), None)
    print("%-22s %6s %6s %6s %7s %8s %7s %6s %6s %6s %7s" % ("config", "p50", "p95", "p99", "id%", "wrong/lo", "found", "cos", "pkgW", "gpuW", "RSSMB"))
    for r in rows:
        a = r["acc"]
        print("%-22s %6.1f %6.1f %6.1f %7.2f %4d/%-4d %7d %6.4f %6s %6s %7.0f" % (
            r["config"], r["ms"]["p50"], r["ms"]["p95"], r["ms"]["p99"], a["identityRate"], a["wrongPerson"], a["falseAcceptLeaveOut"],
            a["facesFound"], a["cosMean"], r["burst"]["pkgW"], r["burst"]["gpuW"], r["rssMB"]))
        a["passes"], a["why"] = judge(a, bar["acc"], tol)
    return rows, bar


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report", "configs", "size", "load", "gen", "auto"])
    ap.add_argument("config", nargs="?")
    ap.add_argument("--seconds", type=int, default=20)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--sizes", default="320,480,640")
    ap.add_argument("--scenario", default="this_pc", choices=list(SCENARIOS))
    ap.add_argument("--det", type=int, default=320)
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    global DET_SIZE
    DET_SIZE = a.det
    if a.cmd == "configs":
        print("\n".join(CONFIGS))
    elif a.cmd == "auto":
        auto(a.seconds, a.reuse)
    elif a.cmd == "gen":
        burn_cpu() if a.config == "cpu" else burn_gpu(a.config)
    elif a.cmd == "load":
        load_test(a.config, a.scenario, a.seconds)
    elif a.cmd == "size":
        size_test(a.config, [int(x) for x in a.sizes.split(",")])
    elif a.cmd == "run":
        run(a.config, seconds=a.seconds)
    else:
        report(a.write)


if __name__ == "__main__":
    main()
