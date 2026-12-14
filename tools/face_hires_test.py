"""Measure whether cropping the aligned 112x112 face from a 1280/1920 frame helps small/far faces.

    python tools/face_hires_test.py run <engine> [--tag round1] [--jpeg-q6] [--subpixel]
    python tools/face_hires_test.py jpeg [--tag round1] [--samples 125]
    python tools/face_hires_test.py report [--tag round1]

Run with the friend's python (E:/final_proj/MICE/Face_Regonize/backend/.venv/Scripts/python.exe)
and PYTHONPATH=D:/Projects/MICE/backups/mice_tmp/ovpkg (OpenVINO). Uses tools/face_ov_bench.py helpers without editing them.
Registered people are real: only aggregate counts and numbers are ever printed or saved (under
.local/face/hires/, git-ignored). Timing runs acquire E:/final_proj/MICE/mice_system/.local/perf/BENCH_LOCK,
check `python tools/plan.py show` for RUNNING camcaps timing, and run at low priority.
"""
import argparse
import gc
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "faces"))
sys.path.insert(0, str(ROOT / "tools"))

import face_ov_bench as bench  # noqa: E402

OUT = ROOT / ".local" / "face" / "hires"
LOCK = Path(os.environ.get("MICE_BENCH_LOCK", "E:/final_proj/MICE/mice_system/.local/perf/BENCH_LOCK"))
MATCH_THRESHOLD = 0.45
IOU_THRESHOLD = 0.3
FACE_PX = (12, 16, 20, 24, 32)
RES = {640: (640, 360), 1280: (1280, 720), 1920: (1920, 1080)}
ENGINES = ("ort_cuda", "ov_igpu_det_npu_rec")
# Declarative experiment paths: add a new path here without branching evaluator code.
PATHS = (
    {"id": "A_640_d320",  "detSize": 320, "detSrc": 640,  "cropSrc": 640,  "downscaleTo": None, "base": "A_640_d320"},
    {"id": "B_1280_d320", "detSize": 320, "detSrc": 1280, "cropSrc": 1280, "downscaleTo": 640,  "base": "A_640_d320"},
    {"id": "C_1920_d320", "detSize": 320, "detSrc": 1920, "cropSrc": 1920, "downscaleTo": 640,  "base": "A_640_d320"},
    {"id": "A_640_d640",  "detSize": 640, "detSrc": 640,  "cropSrc": 640,  "downscaleTo": None, "base": "A_640_d640"},
    {"id": "B_1280_d640", "detSize": 640, "detSrc": 1280, "cropSrc": 1280, "downscaleTo": 640,  "base": "A_640_d640"},
    {"id": "C_1920_d640", "detSize": 640, "detSrc": 1920, "cropSrc": 1920, "downscaleTo": 640,  "base": "A_640_d640"},
    {"id": "D_1280_d640", "detSize": 640, "detSrc": 1280, "cropSrc": 1280, "downscaleTo": None, "base": "A_640_d640"},
    {"id": "D_1920_d640", "detSize": 640, "detSrc": 1920, "cropSrc": 1920, "downscaleTo": None, "base": "A_640_d640"},
)


class BenchLock:
    """One timing benchmark at a time across the PC: wait for BENCH_LOCK and plan.py camcaps RUNNING."""

    def __init__(self, label="gemini face_hires_test"):
        self.label = label
        self._acquired = False

    def _plan_camcaps_running(self):
        try:
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "plan.py"), "show"],
                               capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for line in (r.stdout or "").splitlines():
                if line.startswith("RUNNING:") and "camcaps" in line.lower():
                    return True
        except Exception:  # noqa: BLE001
            pass
        return False

    def __enter__(self):
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        while True:
            if LOCK.exists():
                age = time.time() - LOCK.stat().st_mtime
                if age < 7200:
                    time.sleep(10)
                    continue
                try:
                    LOCK.unlink()
                except OSError:
                    time.sleep(2)
                    continue
            if self._plan_camcaps_running():
                time.sleep(10)
                continue
            try:
                fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write("%s %s PID %d\n" % (self.label, time.strftime("%Y-%m-%dT%H:%M:%S"), os.getpid()))
                self._acquired = True
                return self
            except FileExistsError:
                time.sleep(2)

    def __exit__(self, *exc):
        if self._acquired:
            try:
                LOCK.unlink()
            except OSError:
                pass
            self._acquired = False


class JpegCodec:
    """Measure and apply the hub's exact ffmpeg MJPEG -q:v 6 encoding (config/faces.json)."""

    def __init__(self, qscale=6):
        self.qscale = int(qscale)

    @staticmethod
    def _split_jpegs(raw):
        out, pos = [], 0
        while True:
            start = raw.find(b"\xff\xd8", pos)
            if start < 0:
                break
            end = raw.find(b"\xff\xd9", start + 2)
            if end < 0:
                break
            out.append(raw[start:end + 2])
            pos = end + 2
        return out

    def encode_batch(self, frames, chunk_size=16):
        """Encode a list of same-size BGR frames with ffmpeg mjpeg -q:v 6; return list of JPEG bytes."""
        if not frames:
            return []
        h, w = frames[0].shape[:2]
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (w, h),
            "-i", "-", "-vcodec", "mjpeg", "-q:v", str(self.qscale),
            "-f", "image2pipe", "-",
        ]
        out = []
        for i in range(0, len(frames), chunk_size):
            batch = frames[i:i + chunk_size]
            payload = b"".join(np.ascontiguousarray(f).tobytes() for f in batch)
            proc = subprocess.run(cmd, input=payload, capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            jpegs = self._split_jpegs(proc.stdout)
            if len(jpegs) != len(batch):
                raise RuntimeError("ffmpeg mjpeg returned %d frames for %d inputs" % (len(jpegs), len(batch)))
            out.extend(jpegs)
        return out

    def measure(self, frames_by_res):
        """Return JPEG q6 byte stats and cv2.imdecode latency per resolution."""
        import cv2
        stats = {}
        for width in sorted(frames_by_res):
            frames = frames_by_res[width]
            jpegs = self.encode_batch(frames)
            sizes = [len(b) for b in jpegs]
            dec_ms = []
            # Warm up imdecode before timing.
            for b in jpegs[:4]:
                cv2.imdecode(np.frombuffer(b, dtype=np.uint8), cv2.IMREAD_COLOR)
            for b in jpegs:
                t0 = time.perf_counter()
                cv2.imdecode(np.frombuffer(b, dtype=np.uint8), cv2.IMREAD_COLOR)
                dec_ms.append((time.perf_counter() - t0) * 1000.0)
            mean_b = float(np.mean(sizes))
            stats[str(width)] = {
                "n": len(sizes),
                "bytesMean": round(mean_b, 0),
                "bytesP50": round(float(np.percentile(sizes, 50)), 0),
                "bytesP95": round(float(np.percentile(sizes, 95)), 0),
                "kbMean": round(mean_b / 1024.0, 1),
                "mbpsAt10Fps": round(mean_b * 10.0 * 8.0 / 1e6, 2),
                "decodeMsP50": bench.pct(dec_ms, 50),
                "decodeMsP95": bench.pct(dec_ms, 95),
            }
        return stats


class SceneBuilder:
    """Build matched 1920x1080 / 1280x720 / 640x360 scenes where the face is px wide at 640."""

    def __init__(self, people, max_source_side=2048):
        self.people = people
        self.max_source_side = max_source_side
        self.sources = self._detect_sources()

    def _detect_sources(self):
        import cv2
        app = bench.build("ort_cpu", (640, 640))
        sources = []
        for idx, (pid, _emb, path) in enumerate(self.people):
            img = cv2.imread(str(path)) if path.exists() else None
            if img is None:
                continue
            h0, w0 = img.shape[:2]
            k_hi = self.max_source_side / float(max(h0, w0))
            hi = cv2.resize(img, (int(w0 * k_hi), int(h0 * k_hi)), interpolation=cv2.INTER_AREA) if k_hi < 1.0 else img
            hh, wh = hi.shape[:2]
            k_det = 1024.0 / float(max(hh, wh))
            det_im = cv2.resize(hi, (int(wh * k_det), int(hh * k_det)), interpolation=cv2.INTER_AREA) if k_det < 1.0 else hi
            bb, _ = app.det_model.detect(det_im, max_num=0, metric="default")
            if len(bb) == 0:
                continue
            top = bb[int(np.argmax(bb[:, 4])), :4]
            inv = 1.0 / k_det if k_det < 1.0 else 1.0
            box = (float(top[0] * inv), float(top[1] * inv), float(top[2] * inv), float(top[3] * inv))
            mean_bgr = hi.reshape(-1, 3).mean(0).astype(np.float32)
            sources.append({"idx": idx, "pid": pid, "img": hi, "box": box, "mean": mean_bgr})
        return sources

    def build_for_px(self, px, jpeg_q6=False):
        """Return list of dicts with matched 640/1280/1920 frames and true face box at 640."""
        import cv2
        rng = np.random.default_rng(11 + int(px) * 100)
        scenes = []
        for s in self.sources:
            img = s["img"]
            x1, y1, x2, y2 = s["box"]
            face_w_src = max(1.0, x2 - x1)
            f1920 = (3.0 * px) / face_w_src
            interp = cv2.INTER_AREA if f1920 < 1.0 else cv2.INTER_CUBIC
            sw = max(24, int(round(img.shape[1] * f1920)))
            sh = max(24, int(round(img.shape[0] * f1920)))
            small = cv2.resize(img, (sw, sh), interpolation=interp)
            fx1, fy1, fx2, fy2 = x1 * f1920, y1 * f1920, x2 * f1920, y2 * f1920

            # Crop centered around face if scaled photo exceeds 1860x1020, so the face is never clipped.
            max_w, max_h = 1860, 1020
            if small.shape[1] > max_w or small.shape[0] > max_h:
                cw = min(small.shape[1], max_w)
                ch = min(small.shape[0], max_h)
                cx = 0.5 * (fx1 + fx2)
                cy = 0.5 * (fy1 + fy2)
                x0 = int(round(min(max(0.0, cx - cw * 0.5), small.shape[1] - cw)))
                y0 = int(round(min(max(0.0, cy - ch * 0.5), small.shape[0] - ch)))
                small = small[y0:y0 + ch, x0:x0 + cw]
                fx1 -= x0
                fy1 -= y0
                fx2 -= x0
                fy2 -= y0

            max_ox640 = max(1, (1920 - small.shape[1]) // 3)
            max_oy640 = max(1, (1080 - small.shape[0]) // 3)
            ox640 = int(rng.integers(0, max_ox640))
            oy640 = int(rng.integers(0, max_oy640))
            ox1920, oy1920 = ox640 * 3, oy640 * 3

            bg = np.full((1080, 1920, 3), s["mean"], dtype=np.float32)
            bg += rng.normal(0.0, 4.0, bg.shape).astype(np.float32)
            frame_1920 = np.clip(bg, 0, 255).astype(np.uint8)
            frame_1920[oy1920:oy1920 + small.shape[0], ox1920:ox1920 + small.shape[1]] = small
            frame_1280 = cv2.resize(frame_1920, RES[1280], interpolation=cv2.INTER_AREA)
            frame_640 = cv2.resize(frame_1920, RES[640], interpolation=cv2.INTER_AREA)

            box640 = np.array([
                ox640 + fx1 / 3.0,
                oy640 + fy1 / 3.0,
                ox640 + fx2 / 3.0,
                oy640 + fy2 / 3.0,
            ], dtype=np.float32)
            scenes.append({
                "idx": s["idx"],
                "pid": s["pid"],
                "px": int(px),
                "frames": {640: frame_640, 1280: frame_1280, 1920: frame_1920},
                "box640": box640,
            })

        if jpeg_q6:
            codec = JpegCodec(qscale=6)
            for width in (640, 1280, 1920):
                jpegs = codec.encode_batch([sc["frames"][width] for sc in scenes])
                for sc, jb in zip(scenes, jpegs):
                    sc["frames"][width] = cv2.imdecode(np.frombuffer(jb, dtype=np.uint8), cv2.IMREAD_COLOR)
        return scenes


class PathEvaluator:
    """Run one declarative path on one prepared engine and collect accuracy + split latency."""

    def __init__(self, gallery_matrix, ids, subpixel=False):
        self.gm = gallery_matrix
        self.ids = ids
        self.index = {pid: i for i, pid in enumerate(ids)}
        self.subpixel = bool(subpixel)

    def _run_frame(self, app, frames, spec):
        import cv2
        from insightface.utils import face_align

        det_frame = frames[spec["detSrc"]]
        crop_frame = frames[spec["cropSrc"]]
        resize_ms = 0.0
        if spec["downscaleTo"] is not None:
            w_dst, h_dst = RES[spec["downscaleTo"]]
            t0 = time.perf_counter()
            det_input = cv2.resize(det_frame, (w_dst, h_dst), interpolation=cv2.INTER_AREA)
            resize_ms = (time.perf_counter() - t0) * 1000.0
            sx = crop_frame.shape[1] / float(w_dst)
            sy = crop_frame.shape[0] / float(h_dst)
        else:
            det_input = det_frame
            sx = 1.0
            sy = 1.0

        t1 = time.perf_counter()
        bboxes, kpss = app.det_model.detect(det_input, max_num=0, metric="default")
        det_ms = (time.perf_counter() - t1) * 1000.0

        rec_model = app.models["recognition"]
        rec_size = int(rec_model.input_size[0])
        warp_ms = 0.0
        rec_ms = 0.0
        out_faces = []
        for i in range(bboxes.shape[0]):
            box = bboxes[i, :4].copy()
            kps = kpss[i].copy()
            if sx != 1.0 or sy != 1.0:
                box[[0, 2]] *= sx
                box[[1, 3]] *= sy
                if self.subpixel:
                    kps[:, 0] = (kps[:, 0] + 0.5) * sx - 0.5
                    kps[:, 1] = (kps[:, 1] + 0.5) * sy - 0.5
                else:
                    kps[:, 0] *= sx
                    kps[:, 1] *= sy
            tw = time.perf_counter()
            aimg = face_align.norm_crop(crop_frame, landmark=kps, image_size=rec_size)
            warp_ms += (time.perf_counter() - tw) * 1000.0
            tr = time.perf_counter()
            emb = rec_model.get_feat(aimg).flatten()
            rec_ms += (time.perf_counter() - tr) * 1000.0
            norm = float(np.linalg.norm(emb))
            normed = emb / norm if norm > 0 else emb
            out_faces.append({"bbox": box, "score": float(bboxes[i, 4]), "normed": normed})

        return out_faces, resize_ms, det_ms, warp_ms, rec_ms

    def evaluate_px(self, app, scenes, spec):
        crop_scale = spec["cropSrc"] / 640.0
        n = found = ok = wrong = lo_wrong = 0
        own_cos = []
        t_resize, t_det, t_warp, t_rec, t_total = [], [], [], [], []
        for sc in scenes:
            faces, r_ms, d_ms, w_ms, rec_ms = self._run_frame(app, sc["frames"], spec)
            t_resize.append(r_ms)
            t_det.append(d_ms)
            t_warp.append(w_ms)
            t_rec.append(rec_ms)
            t_total.append(r_ms + d_ms + w_ms + rec_ms)

            true_box = sc["box640"] * crop_scale
            hit = [f for f in faces if bench.iou(f["bbox"], true_box) > IOU_THRESHOLD]
            n += 1
            if hit:
                found += 1
                sim = self.gm @ hit[0]["normed"]
                own_i = self.index[sc["pid"]]
                own_cos.append(float(sim[own_i]))
                best = int(np.argmax(sim))
                if sim[best] >= MATCH_THRESHOLD:
                    if self.ids[best] == sc["pid"]:
                        ok += 1
                    else:
                        wrong += 1
                s2 = sim.copy()
                s2[own_i] = -1.0
                if float(s2.max()) >= MATCH_THRESHOLD:
                    lo_wrong += 1

        return {
            "n": n,
            "found": found,
            "ok": ok,
            "wrong": wrong,
            "falseAcceptLeaveOut": lo_wrong,
            "foundPct": round(100.0 * found / n, 2) if n else 0.0,
            "okPct": round(100.0 * ok / n, 2) if n else 0.0,
            "ownCosMean": round(float(np.mean(own_cos)), 4) if own_cos else 0.0,
            "ms": {
                "resizeP50": bench.pct(t_resize, 50),
                "detP50": bench.pct(t_det, 50),
                "warpP50": bench.pct(t_warp, 50),
                "recP50": bench.pct(t_rec, 50),
                "totalP50": bench.pct(t_total, 50),
                "totalP95": bench.pct(t_total, 95),
                "resizeMean": round(float(np.mean(t_resize)), 3),
                "warpMean": round(float(np.mean(t_warp)), 3),
                "totalMean": round(float(np.mean(t_total)), 3),
            },
        }


class HiresExperiment:
    """Coordinate engine runs, JPEG q6 byte sizing, and summary reporting."""

    def __init__(self, tag="round1", jpeg_q6=False, subpixel=False):
        self.tag = tag
        self.jpeg_q6 = bool(jpeg_q6)
        self.subpixel = bool(subpixel)
        OUT.mkdir(parents=True, exist_ok=True)

    def _gallery_arrays(self, people):
        ids = [p[0] for p in people]
        gm = np.stack([p[1] / np.linalg.norm(p[1]) for p in people])
        return gm, ids

    def run_jpeg(self, sample_px=20):
        with BenchLock("gemini face_hires_test jpeg"):
            bench.low_priority()
            people = bench.gallery()
            sb = SceneBuilder(people)
            scenes = sb.build_for_px(sample_px, jpeg_q6=False)
            by_res = {w: [sc["frames"][w] for sc in scenes] for w in (640, 1280, 1920)}
            res = {"tag": self.tag, "samplePx": sample_px, "qscale": 6, "measuredAt": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "jpegQ6": JpegCodec(qscale=6).measure(by_res)}
            out_path = OUT / ("%s_jpeg.json" % self.tag)
            out_path.write_text(json.dumps(res, indent=1), encoding="utf-8")
            print(json.dumps(res, indent=1))
            return res

    def run_engine(self, engine):
        with BenchLock("gemini face_hires_test %s %s" % (self.tag, engine)):
            bench.low_priority()
            people = bench.gallery()
            gm, ids = self._gallery_arrays(people)
            sb = SceneBuilder(people)
            evaluator = PathEvaluator(gm, ids, subpixel=self.subpixel)

            # Run one detSize at a time so at most one NPU/CUDA session pair is live (avoids NPU slot contention).
            det_sizes = sorted({p["detSize"] for p in PATHS})
            results = {p["id"]: {"spec": p, "byFacePx": {}} for p in PATHS}

            for sz in det_sizes:
                group = [p for p in PATHS if p["detSize"] == sz]
                app = bench.build(engine, (sz, sz))
                # Warm up SimilarityTransform + recognition kernel once regardless of px=12 detection count.
                from insightface.utils import face_align
                dummy_img = np.zeros((256, 256, 3), dtype=np.uint8)
                dummy_kps = np.array([[90, 100], [160, 100], [125, 135], [100, 175], [150, 175]], dtype=np.float32)
                rec_model = app.models["recognition"]
                dummy_crop = face_align.norm_crop(dummy_img, landmark=dummy_kps, image_size=int(rec_model.input_size[0]))
                rec_model.get_feat(dummy_crop)
                warmed = set()
                for px in FACE_PX:
                    scenes = sb.build_for_px(px, jpeg_q6=self.jpeg_q6)
                    for p in group:
                        if p["id"] not in warmed:
                            for sc in scenes[:8]:
                                evaluator._run_frame(app, sc["frames"], p)
                            warmed.add(p["id"])
                        row = evaluator.evaluate_px(app, scenes, p)
                        results[p["id"]]["byFacePx"][str(px)] = row
                    del scenes
                del app
                gc.collect()

            # Compute extra ms vs matching detSize baseline (A_640_d320 or A_640_d640).
            for pid_key, pdata in results.items():
                base_id = pdata["spec"]["base"]
                base_px = results[base_id]["byFacePx"]
                for px_str, row in pdata["byFacePx"].items():
                    bms = base_px[px_str]["ms"]
                    rms = row["ms"]
                    rms["extraResizeWarpMean"] = round((rms["resizeMean"] + rms["warpMean"]) - bms["warpMean"], 3)
                    rms["extraTotalP50"] = round(rms["totalP50"] - bms["totalP50"], 2)
                    rms["extraTotalMean"] = round(rms["totalMean"] - bms["totalMean"], 2)

            payload = {
                "tag": self.tag,
                "engine": engine,
                "jpegQ6Input": self.jpeg_q6,
                "subpixel": self.subpixel,
                "peopleInDb": len(people),
                "peopleWithFace": len(sb.sources),
                "threshold": MATCH_THRESHOLD,
                "measuredAt": time.strftime("%Y-%m-%d %H:%M:%S"),
                "paths": results,
            }
            out_path = OUT / ("%s_%s.json" % (self.tag, bench.fname(engine)))
            out_path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
            self._print_engine_table(payload)
            return payload

    @staticmethod
    def _print_engine_table(payload):
        print("\n=== %s | %s (n=%d, jpegQ6=%s, subpixel=%s) ===" % (
            payload["tag"], payload["engine"], payload["peopleWithFace"],
            payload["jpegQ6Input"], payload["subpixel"]))
        hdr = "%-13s %3s %5s %5s %6s %5s %6s %7s %7s %7s %7s %7s"
        print(hdr % ("path", "px", "found", "ok", "ok%", "wrong", "cos", "rsz_ms", "wrp_ms", "ext_rw", "tot_p50", "ext_tot"))
        for p in PATHS:
            by_px = payload["paths"][p["id"]]["byFacePx"]
            for px in FACE_PX:
                r = by_px[str(px)]
                m = r["ms"]
                print("%-13s %3d %5d %5d %6.1f %5d %6.3f %7.2f %7.2f %+7.2f %7.2f %+7.2f" % (
                    p["id"], px, r["found"], r["ok"], r["okPct"], r["wrong"],
                    r["ownCosMean"], m["resizeMean"], m["warpMean"], m["extraResizeWarpMean"],
                    m["totalP50"], m["extraTotalP50"]))

    def report(self):
        jp = OUT / ("%s_jpeg.json" % self.tag)
        if jp.exists():
            j = json.loads(jp.read_text(encoding="utf-8"))
            print("=== JPEG q6 sizes (%s, n=%d) ===" % (self.tag, j["jpegQ6"]["640"]["n"]))
            for w in ("640", "1280", "1920"):
                d = j["jpegQ6"][w]
                print("  %4s: mean %5.1f KB (p50 %5.1f KB, p95 %5.1f KB), %.2f Mbps @10fps, imdecode p50 %.2f ms (p95 %.2f ms)" % (
                    w, d["kbMean"], d["bytesP50"] / 1024.0, d["bytesP95"] / 1024.0,
                    d["mbpsAt10Fps"], d["decodeMsP50"], d["decodeMsP95"]))
        for eng in ENGINES:
            p = OUT / ("%s_%s.json" % (self.tag, bench.fname(eng)))
            if p.exists():
                self._print_engine_table(json.loads(p.read_text(encoding="utf-8")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "jpeg", "report"])
    ap.add_argument("engine", nargs="?", choices=list(ENGINES))
    ap.add_argument("--tag", default="round1")
    ap.add_argument("--jpeg-q6", action="store_true")
    ap.add_argument("--subpixel", action="store_true")
    ap.add_argument("--sample-px", type=int, default=20)
    args = ap.parse_args()

    exp = HiresExperiment(tag=args.tag, jpeg_q6=args.jpeg_q6, subpixel=args.subpixel)
    if args.cmd == "jpeg":
        exp.run_jpeg(sample_px=args.sample_px)
    elif args.cmd == "run":
        if not args.engine:
            ap.error("run requires an engine: " + ", ".join(ENGINES))
        exp.run_engine(args.engine)
    else:
        exp.report()


if __name__ == "__main__":
    main()
