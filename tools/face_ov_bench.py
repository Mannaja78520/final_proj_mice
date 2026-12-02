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
FRIEND = Path(os.environ.get("FACE_REGONIZE", "E:/final_proj/mice/Face_Regonize"))
DET = (320, 320)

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


def low_priority():
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:                                           # noqa: BLE001
        pass


def gallery():
    """[(person id, 512 float32 embedding, photo path)] of every registered person."""
    c = sqlite3.connect(str(FRIEND / "database" / "app.db"))
    rows = c.execute("select id, image_path, embedding from person where embedding is not null order by id").fetchall()
    return [(r[0], np.frombuffer(r[2], np.float32).copy(), FRIEND / "storage" / r[1].replace("\\", "/")) for r in rows]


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


def build(cfg):
    from insightface.app import FaceAnalysis
    det, rec = CONFIGS[cfg]
    cuda = "ort_cuda" in (det, rec)
    if cuda:
        sys.path.insert(0, str(FRIEND / "backend"))
        from app.face_recognition import cuda_dlls
        cuda_dlls.enable()
    prov = ["CUDAExecutionProvider", "CPUExecutionProvider"] if cuda else ["CPUExecutionProvider"]
    app = FaceAnalysis(name="buffalo_l", providers=prov, allowed_modules=["detection", "recognition"])
    app.prepare(ctx_id=0 if cuda else -1, det_size=DET)
    import ov_session
    for key, eng in (("det", det), ("rec", rec)):
        if eng.startswith("ov:"):
            files = ov_session.model_files(app)
            m = app.det_model if key == "det" else app.models["recognition"]
            size = DET if key == "det" else tuple(m.input_size)
            m.session = ov_session.OVSession(files[key], eng[3:], str(OUT / "cache"), size=size)
    if cfg == "ort_cuda":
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
        self.pkg, self.gpu, self.vram = [], [], []
        self._procs = []

    def start(self):
        self._procs = [
            subprocess.Popen(["typeperf", r"\Energy Meter(RAPL_Package0_PKG)\Power", "-si", "1"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True),
            subprocess.Popen(["nvidia-smi", "--query-gpu=power.draw,memory.used", "--format=csv,noheader,nounits", "-lms", "500"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)]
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
                w, m = line.split(",")
                self.gpu.append(float(w))
                self.vram.append(float(m))
            except ValueError:
                pass

    def stop(self):
        for p in self._procs:
            p.kill()
        return {"pkgW": round(float(np.mean(self.pkg)), 2) if self.pkg else None,
                "gpuW": round(float(np.mean(self.gpu)), 2) if self.gpu else None,
                "vramMB": round(float(np.max(self.vram)), 0) if self.vram else None}


def pct(a, q):
    return round(float(np.percentile(a, q)), 2)


def run(cfg, photos=None, seconds=20):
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
    res = {"config": cfg, "engines": CONFIGS[cfg], "queries": len(queries), "loadS": round(load_s, 1),
           "ms": {"p50": pct(ms, 50), "p95": pct(ms, 95), "p99": pct(ms, 99), "mean": round(float(np.mean(ms)), 2)},
           "rssMB": round(proc.memory_info().rss / 1e6 - rss0, 0), "idle": base, "run": s, "burst": b,
           "burstPerS": round(n / el, 2),
           "burstJoulesPerStepPkg": round(b["pkgW"] * el / n, 3) if b["pkgW"] else None,
           "burstJoulesPerStepPkgAboveIdle": round(max(b["pkgW"] - base["pkgW"], 0) * el / n, 3) if b["pkgW"] and base["pkgW"] else None,
           "burstJoulesPerStepGpu": round(b["gpuW"] * el / n, 3) if b["gpuW"] else None,
           "burstJoulesPerStepGpuAboveIdle": round(max(b["gpuW"] - base["gpuW"], 0) * el / n, 3) if b["gpuW"] and base["gpuW"] else None}
    (OUT / (cfg + ".json")).write_text(json.dumps(res, indent=1), encoding="utf-8")
    np.savez_compressed(OUT / (cfg + ".npz"), ms=np.array(ms), found=np.array(found), boxes=np.array(boxes), embs=np.array(embs),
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
    d, r = np.load(OUT / (cfg + ".npz")), np.load(OUT / (ref + ".npz"))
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


def report(write=False):
    import ov_session
    cfgj = ov_session.load_config()
    tol = cfgj["tolerance"]
    people = gallery()
    ref = "ort_cuda" if (OUT / "ort_cuda.npz").exists() else "ort_cpu"
    rows = []
    for p in sorted(OUT.glob("*.json")):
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
        a["passes"] = (a["identityRate"] >= bar["acc"]["identityRate"] - tol["identityPoints"]
                       and a["wrongPerson"] <= bar["acc"]["wrongPerson"] and a["falseAcceptLeaveOut"] <= bar["acc"]["falseAcceptLeaveOut"]
                       and a["facesPer100Lost"] <= tol["facesLostPer100"] and a["cosMean"] >= tol["cosineMean"])
    return rows, bar


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report", "configs"])
    ap.add_argument("config", nargs="?")
    ap.add_argument("--seconds", type=int, default=20)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.cmd == "configs":
        print("\n".join(CONFIGS))
    elif a.cmd == "run":
        run(a.config, seconds=a.seconds)
    else:
        report(a.write)


if __name__ == "__main__":
    main()
