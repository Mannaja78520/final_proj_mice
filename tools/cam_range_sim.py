#!/usr/bin/env python3
"""Simulated camera face detection & identification range sweep.

    python tools/cam_range_sim.py --out .local/cam_probe/2026-12-02/range_sim.json

Data lives in config/cam_range_sim.json (cameras, det sizes, tiling, distances, face width).
Detection defaults and matchThreshold come from config/face_openvino.json, and inference
reuses apps/faces/ov_session.py (OVSession + saved OpenVINO verdict; no second device router).
Real photos stay local and anonymous: nothing but counts, distances and latency numbers are
printed or saved.
"""
from dataclasses import dataclass
import argparse
import json
import math
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "cam_range_sim.json"
DEFAULT_OV_CONFIG = ROOT / "config" / "face_openvino.json"
DEFAULT_OUT = ROOT / ".local" / "cam_probe" / "2026-12-02" / "range_sim.json"
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")

sys.path.insert(0, str(ROOT / "tools"))
import bench_lock as _bench_lock  # noqa: E402


def _sibling_repo(name):
    """A friend repo that sits NEXT TO the real repo folder, wherever that is (main tree or a .staging copy)."""
    return _bench_lock.PC_ROOT.parent / name


def _load_jsonc(path):
    tools_dir = str(ROOT / "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    from registry import strip_jsonc
    return json.loads(strip_jsonc(Path(path).read_text(encoding="utf-8")))


class RangeFormula:
    """Pinhole-camera horizontal face width projection (ref_data.js: cam-face-range)."""

    @staticmethod
    def face_px(frame_width_px, distance_m, h_fov_deg, face_width_m=0.15):
        """Projected face width in pixels: W * w_face / (2 * d * tan(hFov / 2))."""
        w = float(frame_width_px)
        d = float(distance_m)
        fov = float(h_fov_deg)
        fw = float(face_width_m)
        if w <= 0 or d <= 0 or fw <= 0 or not (0.0 < fov < 180.0):
            raise ValueError(f"invalid pinhole params: w={w}, d={d}, fov={fov}, fw={fw}")
        return w * fw / (2.0 * d * math.tan(math.radians(fov) / 2.0))

    @staticmethod
    def distance_for_px(frame_width_px, target_face_px, h_fov_deg, face_width_m=0.15):
        """Inverse pinhole projection: distance in metres where a face spans target_face_px."""
        w = float(frame_width_px)
        px = float(target_face_px)
        fov = float(h_fov_deg)
        fw = float(face_width_m)
        if w <= 0 or px <= 0 or fw <= 0 or not (0.0 < fov < 180.0):
            raise ValueError(f"invalid inverse pinhole params: w={w}, px={px}, fov={fov}, fw={fw}")
        return w * fw / (2.0 * px * math.tan(math.radians(fov) / 2.0))


@dataclass(frozen=True)
class CameraSpec:
    name: str
    width: int
    height: int
    h_fov_deg: float


@dataclass(frozen=True)
class TilingSpec:
    name: str
    cols: int
    rows: int
    overlap: float


@dataclass(frozen=True)
class DetectedFace:
    bbox: tuple
    score: float
    embedding: object  # 1-D normalized float32 numpy array or None


@dataclass
class EnrolledPhoto:
    person_id: str
    image: object      # HxWx3 uint8 BGR numpy array
    face_bbox: tuple   # (x1, y1, x2, y2) in image
    embedding: object  # 1-D normalized float32 numpy array


class SimConfig:
    """Data-driven simulation config merged with config/face_openvino.json."""

    def __init__(self, data, ov_data):
        self.face_width_m = float(data["faceWidthM"])
        self.cameras = [
            CameraSpec(c["name"], int(c["width"]), int(c["height"]), float(c["hFovDeg"]))
            for c in data["cameras"]
        ]
        self.det_sizes = [int(x) for x in data["detSizes"]]
        self.tiling_modes = [
            TilingSpec(t["name"], int(t["cols"]), int(t["rows"]), float(t.get("overlap", 0.0)))
            for t in data["tilingModes"]
        ]
        self.distances_m = [float(d) for d in data["distancesM"]]
        synth = data.get("frameSynthesis", {})
        self.neutral_bg_rgb = tuple(int(v) for v in synth.get("neutralBgRgb", [128, 128, 128]))
        self.bg_noise_std = float(synth.get("bgNoiseStd", 4.0))
        self.min_face_px = float(synth.get("minFacePx", 6.0))
        self.seed = int(synth.get("seed", 17))
        ev = data.get("eval", {})
        self.iou_threshold = float(ev.get("iouThreshold", 0.3))
        self.min_success_rate = float(ev.get("minSuccessRate", 0.8))
        self.max_photos = int(ev.get("maxPhotos", 12))
        self.warmup_frames = int(ev.get("warmupFrames", 3))
        self.exposure_variants = list(data.get("exposureVariants", [{"name": "normal", "brightness": 1.0}]))
        self.photo_search_paths = list(data.get("photoSearchPaths", []))
        self.excluded_tokens = [t.lower() for t in data.get("excludedTokens", [])]
        self.verdict_search_paths = list(data.get("verdictSearchPaths", []))
        self.bench_lock_path = Path(os.environ.get("MICE_BENCH_LOCK") or data.get("benchLockPath")
                                    or _bench_lock.PC_ROOT / ".local" / "perf" / "BENCH_LOCK")
        self.bench_lock_stale_sec = float(data.get("benchLockStaleSec", 7200))
        self.bench_lock_retry_sec = float(data.get("benchLockRetrySec", 10))
        self.plan_running_label = str(data.get("planRunningLabel", "camcaps range sim"))
        # Single source of truth from config/face_openvino.json
        self.default_det_size = int(ov_data.get("detSize", 320))
        self.match_threshold = float(ov_data.get("matchThreshold", 0.45))
        self.ov_cache_folder = str(ov_data.get("cacheFolder", ".local/face/cache"))

    @classmethod
    def load(cls, path=DEFAULT_CONFIG, ov_path=DEFAULT_OV_CONFIG):
        return cls(_load_jsonc(path), _load_jsonc(ov_path))


class TileGrid:
    """Splits frames into overlapping ROI tiles and merges tile detections into full-frame space."""

    @staticmethod
    def _axis_spans(length, count, overlap):
        if count <= 1:
            return [(0, int(length))]
        if not (0.0 <= overlap < 1.0):
            raise ValueError(f"overlap must be in [0, 1), got {overlap}")
        tile_len = max(1, min(int(length), int(math.ceil(length / (count - (count - 1) * overlap)))))
        step = (length - tile_len) / float(count - 1)
        spans = []
        for i in range(count):
            start = int(round(i * step))
            end = int(length) if i == count - 1 else min(int(length), start + tile_len)
            spans.append((start, end))
        return spans

    @classmethod
    def tiles(cls, width, height, spec):
        xs = cls._axis_spans(width, spec.cols, spec.overlap)
        ys = cls._axis_spans(height, spec.rows, spec.overlap)
        return [(x1, y1, x2, y2) for y1, y2 in ys for x1, x2 in xs]

    @staticmethod
    def iou(box_a, box_b):
        ix1 = max(float(box_a[0]), float(box_b[0]))
        iy1 = max(float(box_a[1]), float(box_b[1]))
        ix2 = min(float(box_a[2]), float(box_b[2]))
        iy2 = min(float(box_a[3]), float(box_b[3]))
        inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        if inter <= 0.0:
            return 0.0
        area_a = max(0.0, float(box_a[2]) - float(box_a[0])) * max(0.0, float(box_a[3]) - float(box_a[1]))
        area_b = max(0.0, float(box_b[2]) - float(box_b[0])) * max(0.0, float(box_b[3]) - float(box_b[1]))
        denom = area_a + area_b - inter
        return inter / denom if denom > 0.0 else 0.0

    @classmethod
    def merge_detections(cls, detections, iou_threshold=0.45):
        ranked = sorted(detections, key=lambda d: d.score, reverse=True)
        kept = []
        for cand in ranked:
            if not any(cls.iou(cand.bbox, prev.bbox) >= iou_threshold for prev in kept):
                kept.append(cand)
        return kept


class BenchLockGuard:
    """Holds BENCH_LOCK and plan.py RUNNING, and lowers process priority while timing runs."""

    def __init__(self, lock_path, session_name, running_label, stale_sec=7200, retry_sec=10,
                 plan_runner=None, root=ROOT):
        self.lock_path = Path(lock_path)
        self.session_name = session_name
        self.running_label = running_label
        self.stale_sec = float(stale_sec)
        self.retry_sec = float(retry_sec)
        self.root = Path(root)
        self._plan_runner = plan_runner or self._default_plan_runner
        self._acquired_plan = False

    def _default_plan_runner(self, args):
        cmd = [sys.executable, str(self.root / "tools" / "plan.py")] + list(args)
        r = subprocess.run(cmd, cwd=str(self.root), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout or "") + (r.stderr or "")

    def _plan_is_busy(self):
        rc, out = self._plan_runner(["show"])
        if rc != 0:
            return False
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("RUNNING:"):
                val = s.split(":", 1)[1].strip().lower()
                if val in ("", "nothing right now", "none", "(no running line)") or val.startswith("qc finished:"):
                    return False
                return True
        return False

    def _lock_is_busy(self):
        if not self.lock_path.exists():
            return False
        age = time.time() - self.lock_path.stat().st_mtime
        return age < self.stale_sec

    @staticmethod
    def set_low_priority():
        try:
            import psutil
            psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        except Exception:  # noqa: BLE001
            pass

    def __enter__(self):
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        while self._lock_is_busy() or self._plan_is_busy():
            time.sleep(self.retry_sec)
        self.lock_path.write_text(
            f"{self.session_name} {time.strftime('%Y-%m-%d %H:%M:%S')}\n",
            encoding="utf-8",
            newline="\n",
        )
        rc, _ = self._plan_runner(["running", self.running_label])
        self._acquired_plan = (rc == 0)
        self.set_low_priority()
        return self

    def __exit__(self, *exc):
        if self._acquired_plan:
            try:
                self._plan_runner(["running", "--clear"])
            except Exception:  # noqa: BLE001
                pass
        try:
            self.lock_path.unlink()
        except OSError:
            pass


class FrameSynthesizer:
    """Scales a real face photo so face width == face_px and pastes it on a neutral frame."""

    def __init__(self, neutral_bg_rgb=(128, 128, 128), bg_noise_std=4.0, seed=17):
        self.neutral_bg_bgr = (int(neutral_bg_rgb[2]), int(neutral_bg_rgb[1]), int(neutral_bg_rgb[0]))
        self.bg_noise_std = float(bg_noise_std)
        self.seed = int(seed)
        self._bg_cache = {}

    def _background(self, width, height):
        key = (int(width), int(height))
        if key not in self._bg_cache:
            rng = np.random.default_rng(self.seed + width * 31 + height)
            base = np.empty((height, width, 3), dtype=np.float32)
            base[:, :, 0] = self.neutral_bg_bgr[0]
            base[:, :, 1] = self.neutral_bg_bgr[1]
            base[:, :, 2] = self.neutral_bg_bgr[2]
            if self.bg_noise_std > 0.0:
                base += rng.normal(0.0, self.bg_noise_std, base.shape).astype(np.float32)
            self._bg_cache[key] = np.clip(base, 0, 255).astype(np.uint8)
        return self._bg_cache[key]

    @staticmethod
    def _resize(img, new_w, new_h):
        try:
            import cv2
            interp = cv2.INTER_AREA if new_w < img.shape[1] or new_h < img.shape[0] else cv2.INTER_LINEAR
            return cv2.resize(img, (new_w, new_h), interpolation=interp)
        except ImportError:
            from PIL import Image
            pil = Image.fromarray(img)
            resample = Image.Resampling.BOX if new_w < img.shape[1] else Image.Resampling.BILINEAR
            return np.asarray(pil.resize((new_w, new_h), resample=resample))

    def build_patch(self, photo, frame_w, frame_h, target_face_px, brightness=1.0, slot_seed=0):
        """Return (patch_bgr, ox, oy, gt_bbox) for pasting onto a (frame_h, frame_w, 3) frame."""
        x1, y1, x2, y2 = photo.face_bbox
        bw = max(1.0, float(x2 - x1))
        scale = float(target_face_px) / bw
        src_h, src_w = photo.image.shape[:2]
        sw = max(2, int(round(src_w * scale)))
        sh = max(2, int(round(src_h * scale)))
        scaled = self._resize(photo.image, sw, sh)
        if brightness != 1.0:
            scaled = np.clip(scaled.astype(np.float32) * float(brightness), 0, 255).astype(np.uint8)
        fx1, fy1, fx2, fy2 = x1 * scale, y1 * scale, x2 * scale, y2 * scale
        # Crop around the face if the scaled portrait is larger than the target frame.
        if sw > frame_w or sh > frame_h:
            cx, cy = (fx1 + fx2) * 0.5, (fy1 + fy2) * 0.5
            cw, ch = min(sw, frame_w), min(sh, frame_h)
            left = int(round(max(0.0, min(sw - cw, cx - cw * 0.5))))
            top = int(round(max(0.0, min(sh - ch, cy - ch * 0.5))))
            scaled = scaled[top:top + ch, left:left + cw]
            fx1, fy1, fx2, fy2 = fx1 - left, fy1 - top, fx2 - left, fy2 - top
            sh, sw = scaled.shape[:2]
        rng = np.random.default_rng(self.seed + int(slot_seed))
        max_ox = max(0, frame_w - sw)
        max_oy = max(0, frame_h - sh)
        ox = int(rng.integers(0, max_ox + 1)) if max_ox > 0 else 0
        oy = int(rng.integers(0, max_oy + 1)) if max_oy > 0 else 0
        gt = (ox + fx1, oy + fy1, ox + fx2, oy + fy2)
        return scaled, ox, oy, gt

    def render(self, photo, frame_w, frame_h, target_face_px, brightness=1.0, slot_seed=0):
        """Return a fresh synthetic frame (HxWx3 uint8) and ground-truth bbox."""
        frame = self._background(frame_w, frame_h).copy()
        patch, ox, oy, gt = self.build_patch(photo, frame_w, frame_h, target_face_px, brightness, slot_seed)
        frame[oy:oy + patch.shape[0], ox:ox + patch.shape[1]] = patch
        return frame, gt

    def render_reused(self, canvas, prev_rect, photo, frame_w, frame_h, target_face_px,
                      brightness=1.0, slot_seed=0):
        """Fast path for 4K loops: restore only the prior patch before pasting the next face."""
        bg = self._background(frame_w, frame_h)
        if canvas is None or canvas.shape[:2] != (frame_h, frame_w):
            canvas = bg.copy()
        elif prev_rect is not None:
            px1, py1, px2, py2 = prev_rect
            canvas[py1:py2, px1:px2] = bg[py1:py2, px1:px2]
        patch, ox, oy, gt = self.build_patch(photo, frame_w, frame_h, target_face_px, brightness, slot_seed)
        ph, pw = patch.shape[:2]
        canvas[oy:oy + ph, ox:ox + pw] = patch
        return canvas, (ox, oy, ox + pw, oy + ph), gt


class FacePhotoSource:
    """Finds real face photos while strictly excluding APOE / Kittifirst paths and records."""

    def __init__(self, search_paths, excluded_tokens, root=ROOT):
        self.search_paths = [self._resolve(p, root) for p in search_paths]
        self.excluded_tokens = [t.lower() for t in excluded_tokens]

    @staticmethod
    def _resolve(raw, root):
        p = Path(raw)
        return p if p.is_absolute() else (Path(root) / p).resolve()

    def is_excluded(self, text):
        low = str(text or "").lower()
        return any(tok in low for tok in self.excluded_tokens)

    def _safe_photo_files(self, folder):
        out = []
        if not folder.is_dir() or self.is_excluded(folder):
            return out
        for p in sorted(folder.iterdir()):
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS and not self.is_excluded(p):
                if p.stem.lower() == "noface":
                    continue
                out.append(p)
        return out

    def _load_friend_gallery(self, friend_dir, max_photos):
        db = friend_dir / "database" / "app.db"
        if not db.is_file() or self.is_excluded(friend_dir):
            return None
        c = sqlite3.connect(str(db))
        try:
            cols = [r[1] for r in c.execute("pragma table_info(person)").fetchall()]
            name_cols = [col for col in ("first_name", "last_name", "email", "participant_id", "image_path") if col in cols]
            sel = ", ".join(["id", "image_path", "embedding"] + [col for col in name_cols if col != "image_path"])
            rows = c.execute(f"select {sel} from person where embedding is not null order by id").fetchall()
        finally:
            c.close()
        gallery = {}
        candidates = []
        for idx, row in enumerate(rows):
            pid, rel_path, emb_blob = row[0], row[1], row[2]
            meta = " ".join(str(x or "") for x in row[3:]) + " " + str(rel_path or "")
            if self.is_excluded(meta):
                continue
            emb = np.frombuffer(emb_blob, np.float32).copy()
            norm = float(np.linalg.norm(emb))
            if norm <= 0.0:
                continue
            emb = emb / norm
            anon_id = f"p{idx:04d}"
            gallery[anon_id] = emb
            img_path = friend_dir / "storage" / str(rel_path).replace("\\", "/")
            if img_path.is_file() and not self.is_excluded(img_path):
                candidates.append((anon_id, img_path, emb))
        if not candidates:
            return None
        # Evenly sample across enrolled people so the subset is representative and deterministic.
        if len(candidates) > max_photos:
            picks = np.linspace(0, len(candidates) - 1, max_photos, dtype=int)
            candidates = [candidates[int(i)] for i in picks]
        return {"kind": "friend_db", "gallery": gallery, "candidates": candidates, "source": "Face_Regonize"}

    def discover(self, max_photos=12, fetch_unknown=False, fetch_dir=None):
        """Return {'kind', 'gallery', 'candidates', 'source', 'note'} or None when no photos exist."""
        for base in self.search_paths:
            if not base.exists() or self.is_excluded(base):
                continue
            if (base / "database" / "app.db").is_file():
                found = self._load_friend_gallery(base, max_photos)
                if found:
                    found["note"] = f"{len(found['candidates'])} sampled of {len(found['gallery'])} enrolled"
                    return found
            files = self._safe_photo_files(base)
            if files:
                chosen = files[:max_photos]
                cands = [(f"photo{i:03d}", p, None) for i, p in enumerate(chosen)]
                return {"kind": "folder", "gallery": {}, "candidates": cands,
                        "source": base.name, "note": f"{len(cands)} local photos"}
        if fetch_unknown:
            tools_dir = str(ROOT / "tools")
            if tools_dir not in sys.path:
                sys.path.insert(0, tools_dir)
            import face_photo_test
            target = Path(fetch_dir or (ROOT / ".local" / "cam_probe" / "2026-12-02" / "_fetched"))
            target.mkdir(parents=True, exist_ok=True)
            got, why = face_photo_test.fetch_stranger(target)
            if got is not None:
                return {"kind": "fetched", "gallery": {}, "candidates": [("stranger000", got, None)],
                        "source": "fetched_stranger", "note": "1 generated stranger (single-photo self-match)"}
            return {"kind": "none", "gallery": {}, "candidates": [], "source": "none", "note": why}
        return {"kind": "none", "gallery": {}, "candidates": [], "source": "none",
                "note": "no test face photos found in configured paths"}


class OvFaceDetector:
    """InsightFace buffalo_l wrapped with apps/faces/ov_session.OVSession (reused; no second router)."""

    def __init__(self, det_size, config, friend_dir=None, shared_core=None, shared_rec=None):
        self.det_size = int(det_size)
        self.config = config
        self.friend_dir = Path(friend_dir or os.environ.get("FACE_REGONIZE") or _sibling_repo("Face_Regonize"))
        self.runtime = "ort_cpu"
        self.verdict_source = "none"
        self._app = None
        self._core = shared_core
        self._rec_session = shared_rec
        self._prepare()

    def _read_verdict(self):
        faces_dir = str(ROOT / "apps" / "faces")
        if faces_dir not in sys.path:
            sys.path.insert(0, faces_dir)
        import ov_session
        # First honor apps/faces/ov_session.chosen (FACE_OV_FORCE or ROOT/.local/face/face_openvino.json).
        exact = ov_session.chosen(self.det_size)
        if exact:
            return exact, "ov_session.chosen"
        hw = ov_session.hardware_key(self.det_size)
        for raw in self.config.verdict_search_paths:
            p = Path(raw)
            if not p.is_absolute():
                p = (ROOT / p).resolve()
            if not p.is_file():
                continue
            try:
                state = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            key = state.get("key") or {}
            # Same OpenVINO build and devices on this PC; detSize varies because this sweep tests 320/480/640/960.
            if hw and key.get("openvino") == hw.get("openvino") and key.get("devices") == hw.get("devices"):
                use = dict(state.get("use") or {})
                if use:
                    return use, str(p.name)
        return {}, "none"

    def _prepare(self):
        from insightface.app import FaceAnalysis
        faces_dir = str(ROOT / "apps" / "faces")
        if faces_dir not in sys.path:
            sys.path.insert(0, faces_dir)
        import ov_session

        use, source = self._read_verdict()
        self.verdict_source = source
        need_cuda = not use or "det" not in use or "rec" not in use
        if need_cuda and (self.friend_dir / "backend").is_dir():
            backend_str = str(self.friend_dir / "backend")
            if backend_str not in sys.path:
                sys.path.insert(0, backend_str)
            try:
                from app.face_recognition import cuda_dlls
                cuda_dlls.enable()
            except Exception:  # noqa: BLE001
                pass
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if need_cuda else ["CPUExecutionProvider"]
        app = FaceAnalysis(name="buffalo_l", providers=providers, allowed_modules=["detection", "recognition"])
        app.prepare(ctx_id=0 if need_cuda else -1, det_size=(self.det_size, self.det_size))

        det_label = "ort_cuda" if "CUDAExecutionProvider" in app.det_model.session.get_providers() else "ort_cpu"
        rec_label = "ort_cuda" if "CUDAExecutionProvider" in app.models["recognition"].session.get_providers() else "ort_cpu"
        if use:
            import openvino as ov
            self._core = self._core or ov.Core()
            cache = ROOT / self.config.ov_cache_folder
            files = ov_session.model_files(app)
            if "det" in use:
                app.det_model.session = ov_session.OVSession(
                    files["det"], use["det"], cache, size=(self.det_size, self.det_size), core=self._core
                )
                det_label = "ov:" + use["det"]
            if "rec" in use:
                if self._rec_session is None:
                    rec_m = app.models["recognition"]
                    self._rec_session = ov_session.OVSession(
                        files["rec"], use["rec"], cache, size=tuple(rec_m.input_size), core=self._core
                    )
                app.models["recognition"].session = self._rec_session
                rec_label = "ov:" + use["rec"]
        self._app = app
        self.runtime = f"{det_label}+{rec_label}"

    @property
    def shared_handles(self):
        return self._core, self._rec_session

    def detect_and_embed(self, img):
        from insightface.app.common import Face
        bboxes, kpss = self._app.det_model.detect(img, max_num=0, metric="default")
        out = []
        for i in range(bboxes.shape[0]):
            f = Face(bbox=bboxes[i, :4], kps=kpss[i], det_score=float(bboxes[i, 4]))
            self._app.models["recognition"].get(img, f)
            emb = f.normed_embedding
            if emb is not None:
                emb = np.asarray(emb, dtype=np.float32)
            out.append(DetectedFace(tuple(float(v) for v in bboxes[i, :4]), float(bboxes[i, 4]), emb))
        return out


class RangeSimulator:
    """Runs the camera x detSize x tiling x distance matrix and summarizes max range + latency."""

    def __init__(self, config, detector_factory, synthesizer=None):
        self.config = config
        self.detector_factory = detector_factory
        self.synth = synthesizer or FrameSynthesizer(
            config.neutral_bg_rgb, config.bg_noise_std, config.seed
        )

    @staticmethod
    def _percentile(values, q):
        if not values:
            return 0.0
        return round(float(np.percentile(np.asarray(values, dtype=np.float64), q)), 2)

    @staticmethod
    def _detect_tiled(detector, frame, tiling):
        h, w = frame.shape[:2]
        tiles = TileGrid.tiles(w, h, tiling)
        if len(tiles) == 1:
            return detector.detect_and_embed(frame)
        all_dets = []
        for x1, y1, x2, y2 in tiles:
            crop = frame[y1:y2, x1:x2]
            for d in detector.detect_and_embed(crop):
                bx1, by1, bx2, by2 = d.bbox
                all_dets.append(DetectedFace((bx1 + x1, by1 + y1, bx2 + x1, by2 + y1), d.score, d.embedding))
        return TileGrid.merge_detections(all_dets, iou_threshold=0.45)

    def _identify(self, face, gallery_ids, gallery_matrix, expected_id):
        if face.embedding is None or len(gallery_ids) == 0:
            return False, False
        vec = np.asarray(face.embedding, dtype=np.float32)
        n = float(np.linalg.norm(vec))
        if n <= 0.0:
            return False, False
        sims = gallery_matrix @ (vec / n)
        best = int(np.argmax(sims))
        if float(sims[best]) < self.config.match_threshold:
            return False, False
        if gallery_ids[best] == expected_id:
            return True, False
        return False, True

    def run(self, photos, gallery, cameras=None, det_sizes=None, tiling_modes=None,
            distances_m=None, brightness=1.0, exposure_name="normal"):
        """Evaluate every (detSize, camera, tiling) combo; returns structured report dict."""
        cams = list(cameras if cameras is not None else self.config.cameras)
        dets = list(det_sizes if det_sizes is not None else self.config.det_sizes)
        tilings = list(tiling_modes if tiling_modes is not None else self.config.tiling_modes)
        dists = sorted(float(d) for d in (distances_m if distances_m is not None else self.config.distances_m))

        gal_ids = list(gallery.keys())
        gal_mat = np.stack([gallery[k] / max(1e-12, float(np.linalg.norm(gallery[k]))) for k in gal_ids]).astype(np.float32) if gal_ids else np.zeros((0, 1), np.float32)

        rows = []
        runtimes = {}
        for det_size in dets:
            detector = self.detector_factory(det_size)
            runtimes[str(det_size)] = getattr(detector, "runtime", "custom")
            # Warmup compiled kernels so p50/p95 measure steady-state frames.
            if photos and cams and self.config.warmup_frames > 0:
                wc = cams[0]
                wpx = RangeFormula.face_px(wc.width, dists[0], wc.h_fov_deg, self.config.face_width_m)
                wf, _ = self.synth.render(photos[0], wc.width, wc.height, wpx, brightness, slot_seed=0)
                for _ in range(self.config.warmup_frames):
                    detector.detect_and_embed(wf)

            for cam in cams:
                canvas = None
                prev_rect = None
                for tiling in tilings:
                    latencies = []
                    per_dist = []
                    for d_idx, dist_m in enumerate(dists):
                        fpx = RangeFormula.face_px(cam.width, dist_m, cam.h_fov_deg, self.config.face_width_m)
                        n_total = len(photos)
                        n_det = 0
                        n_ok = 0
                        n_wrong = 0
                        for p_idx, photo in enumerate(photos):
                            if fpx < self.config.min_face_px:
                                continue
                            slot_seed = p_idx * 997 + d_idx * 37
                            canvas, prev_rect, gt_box = self.synth.render_reused(
                                canvas, prev_rect, photo, cam.width, cam.height, fpx, brightness, slot_seed
                            )
                            t0 = time.perf_counter()
                            faces = self._detect_tiled(detector, canvas, tiling)
                            latencies.append((time.perf_counter() - t0) * 1000.0)
                            hits = [f for f in faces if TileGrid.iou(f.bbox, gt_box) >= self.config.iou_threshold]
                            if hits:
                                hits.sort(key=lambda f: f.score, reverse=True)
                                n_det += 1
                                ok, wrong = self._identify(hits[0], gal_ids, gal_mat, photo.person_id)
                                if ok:
                                    n_ok += 1
                                elif wrong:
                                    n_wrong += 1
                        det_rate = round(n_det / n_total, 4) if n_total else 0.0
                        id_rate = round(n_ok / n_total, 4) if n_total else 0.0
                        per_dist.append({
                            "distanceM": dist_m,
                            "facePx": round(fpx, 2),
                            "n": n_total,
                            "detected": n_det,
                            "identified": n_ok,
                            "wrong": n_wrong,
                            "detectRate": det_rate,
                            "idRate": id_rate,
                        })
                    thr = self.config.min_success_rate
                    det_ok_dists = [r["distanceM"] for r in per_dist if r["detectRate"] >= thr]
                    id_ok_dists = [r["distanceM"] for r in per_dist if r["idRate"] >= thr]
                    rows.append({
                        "camera": cam.name,
                        "width": cam.width,
                        "height": cam.height,
                        "hFovDeg": cam.h_fov_deg,
                        "detSize": det_size,
                        "tiling": tiling.name,
                        "exposure": exposure_name,
                        "brightness": brightness,
                        "runtime": runtimes[str(det_size)],
                        "maxDetectedM": max(det_ok_dists) if det_ok_dists else 0.0,
                        "maxIdentifiedM": max(id_ok_dists) if id_ok_dists else 0.0,
                        "latencyMs": {
                            "p50": self._percentile(latencies, 50),
                            "p95": self._percentile(latencies, 95),
                            "mean": round(float(np.mean(latencies)), 2) if latencies else 0.0,
                            "frames": len(latencies),
                        },
                        "distances": per_dist,
                    })
        return {
            "measuredAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "faceWidthM": self.config.face_width_m,
            "defaultDetSize": self.config.default_det_size,
            "matchThreshold": self.config.match_threshold,
            "minSuccessRate": self.config.min_success_rate,
            "iouThreshold": self.config.iou_threshold,
            "photosUsed": len(photos),
            "gallerySize": len(gal_ids),
            "runtimes": runtimes,
            "rows": rows,
        }


def _enroll_photos(discovered, config, friend_dir=None):
    """Load local photos and detect each source face box (plus embedding when not pre-stored)."""
    import cv2
    enroll_det = OvFaceDetector(max(640, config.default_det_size), config, friend_dir=friend_dir)
    gallery = dict(discovered["gallery"])
    photos = []
    for anon_id, path, stored_emb in discovered["candidates"]:
        img = cv2.imread(str(path))
        if img is None:
            continue
        h, w = img.shape[:2]
        k = 1024.0 / max(h, w)
        if k < 1.0:
            img = cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
        faces = enroll_det.detect_and_embed(img)
        if not faces:
            continue
        best = max(faces, key=lambda f: f.score)
        emb = stored_emb if stored_emb is not None else best.embedding
        if emb is None:
            continue
        norm = float(np.linalg.norm(emb))
        if norm <= 0.0:
            continue
        emb = np.asarray(emb, dtype=np.float32) / norm
        if anon_id not in gallery:
            gallery[anon_id] = emb
        photos.append(EnrolledPhoto(anon_id, img, best.bbox, emb))
    return photos, gallery, enroll_det.shared_handles


def main(argv=None):
    ap = argparse.ArgumentParser(description="Simulated camera face detection & identification range sweep.")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--ov-config", default=str(DEFAULT_OV_CONFIG))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--max-photos", type=int, default=0, help="override eval.maxPhotos")
    ap.add_argument("--cameras", default="", help="comma-separated camera names to run")
    ap.add_argument("--det-sizes", default="", help="comma-separated det sizes to run")
    ap.add_argument("--tiling", default="", help="comma-separated tiling names to run")
    ap.add_argument("--exposure", default="normal", help="exposure variant name from config (or 'all')")
    ap.add_argument("--fetch-unknown", action="store_true", help="fallback to tools/face_photo_test.py stranger")
    ap.add_argument("--no-lock", action="store_true", help="skip BENCH_LOCK and plan.py RUNNING (dry tests)")
    args = ap.parse_args(argv)

    cfg = SimConfig.load(args.config, args.ov_config)
    max_photos = args.max_photos if args.max_photos > 0 else cfg.max_photos
    source = FacePhotoSource(cfg.photo_search_paths, cfg.excluded_tokens, root=ROOT)
    discovered = source.discover(max_photos=max_photos, fetch_unknown=args.fetch_unknown)
    if not discovered["candidates"]:
        print(json.dumps({"ok": False, "reason": discovered["note"]}, indent=1))
        return 2

    cams = cfg.cameras
    if args.cameras:
        want = {c.strip() for c in args.cameras.split(",") if c.strip()}
        cams = [c for c in cfg.cameras if c.name in want]
    dets = cfg.det_sizes
    if args.det_sizes:
        dets = [int(x.strip()) for x in args.det_sizes.split(",") if x.strip()]
    tilings = cfg.tiling_modes
    if args.tiling:
        want = {t.strip() for t in args.tiling.split(",") if t.strip()}
        tilings = [t for t in cfg.tiling_modes if t.name in want]
    variants = cfg.exposure_variants
    if args.exposure != "all":
        variants = [v for v in cfg.exposure_variants if v["name"] == args.exposure]

    def _run_locked():
        photos, gallery, shared = _enroll_photos(discovered, cfg)
        if not photos:
            return {"ok": False, "reason": "no faces detected in discovered photos"}
        core_box = [shared[0], shared[1]]

        def make_det(sz):
            det = OvFaceDetector(sz, cfg, shared_core=core_box[0], shared_rec=core_box[1])
            core_box[0], core_box[1] = det.shared_handles
            return det

        sim = RangeSimulator(cfg, make_det)
        merged = None
        for v in variants:
            part = sim.run(
                photos, gallery, cameras=cams, det_sizes=dets, tiling_modes=tilings,
                brightness=float(v["brightness"]), exposure_name=str(v["name"]),
            )
            if merged is None:
                merged = part
            else:
                merged["rows"].extend(part["rows"])
        merged["ok"] = True
        merged["photoSource"] = discovered["source"]
        merged["photoNote"] = discovered["note"]
        return merged

    if args.no_lock:
        BenchLockGuard.set_low_priority()
        report = _run_locked()
    else:
        with BenchLockGuard(
            cfg.bench_lock_path,
            session_name="gemini:camcaps-range-sim",
            running_label=cfg.plan_running_label,
            stale_sec=cfg.bench_lock_stale_sec,
            retry_sec=cfg.bench_lock_retry_sec,
            root=ROOT,
        ):
            report = _run_locked()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, indent=1) + "\n"
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"wrote {out_path} ({len(report.get('rows', []))} rows, photos={report.get('photosUsed', 0)})")
    return 0 if report.get("ok") else 2


if __name__ == "__main__":
    sys.exit(main())
