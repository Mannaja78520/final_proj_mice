"""IR plus colour real-person check (liveness / anti-spoof).

Links an IR-camera face to a colour-camera face box via a per-camera affine
mapping (scale + offset) learned automatically from the first N single-face
frame pairs and cached under `.local/cam_liveness/<camera key>.json`.
Re-learns automatically when the camera key or RGB/IR resolution changes.

Per-app / per-task selectable via `config/liveness.json`:
  - `off` (default for every app = exact existing behaviour)
  - `always` (continuous watching)
  - `enroll` (only at enroll / consent stages)

No IR stream, no IR face, or uncalibrated -> `LivenessResult(state="unknown", ...)`.
Reuses a passed-in face detector callable or wrapper (e.g. `apps/faces/ov_session.py`
or an existing face detector object) without building a second device router.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np


def _repo_root():
    return Path(__file__).resolve().parents[1]


def _load_jsonc(path):
    p = Path(path)
    tools_dir = str(_repo_root() / "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    try:
        import registry
        return registry.load(p, {})
    except Exception:                                        # noqa: BLE001
        if not p.is_file():
            return {}
        raw = p.read_text(encoding="utf-8")
        cleaned = re.sub(r'(^|\s)//.*$', "", raw, flags=re.M)
        cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
        return json.loads(cleaned)


def _clamp01(val):
    if val <= 0.0:
        return 0.0
    if val >= 1.0:
        return 1.0
    return float(val)


@dataclass(frozen=True)
class LivenessResult:
    """Outcome of one IR + colour liveness check."""

    state: str       # "real" | "fake" | "unknown"
    score: float
    reason: str

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class LivenessConfig:
    """Data-driven configuration loaded exclusively from config/liveness.json."""

    default_mode: str
    valid_modes: tuple
    enroll_stages: tuple
    apps: dict
    tasks: dict
    cal_min_frames: int
    cal_max_samples: int
    cal_min_scale: float
    cal_max_scale: float
    cal_min_span_ratio: float
    cal_cache_dir: str
    center_tolerance_ratio: float
    min_box_px: int
    lit_grab_frames: int
    roi_inset_ratio: float
    pixel_max: float
    pixel16_max: float
    brightness_min: float
    brightness_max: float
    texture_std_min: float
    texture_std_ideal: float
    dynamic_range_min: float
    dynamic_range_low_pct: float
    dynamic_range_high_pct: float
    brightness_edge_score: float
    fake_score_max: float
    weight_alignment: float
    weight_brightness: float
    weight_texture: float
    embedding_enabled: bool
    embedding_min_cosine: float
    source_path: str = ""

    @classmethod
    def default_path(cls):
        env = os.environ.get("MICE_LIVENESS_CONFIG", "").strip()
        if env:
            return Path(env)
        return _repo_root() / "config" / "liveness.json"

    @classmethod
    def from_dict(cls, data, source_path=""):
        if not isinstance(data, dict):
            raise ValueError("liveness config must be a JSON object")
        valid_modes = tuple(str(m).strip().lower() for m in data["validModes"])
        default_mode = str(data["defaultMode"]).strip().lower()
        if default_mode not in valid_modes:
            raise ValueError("defaultMode %r not in validModes" % (default_mode,))
        enroll_stages = tuple(str(s).strip().lower() for s in data["enrollStages"])
        apps = {str(k): str(v).strip().lower() for k, v in (data.get("apps") or {}).items()}
        tasks = {str(k): str(v).strip().lower() for k, v in (data.get("tasks") or {}).items()}
        for scope, mapping in (("apps", apps), ("tasks", tasks)):
            for key, mode in mapping.items():
                if mode not in valid_modes:
                    raise ValueError("%s.%s has invalid mode %r" % (scope, key, mode))

        cal = data["calibration"]
        mp = data["mapping"]
        cues = data["irCues"]
        weights = cues["weights"]
        emb = data["embeddingHook"]

        cal_min_frames = int(cal["minFrames"])
        cal_max_samples = max(cal_min_frames, int(cal["maxSamples"]))
        if cal_min_frames < 1:
            raise ValueError("calibration.minFrames must be >= 1")
        b_min = float(cues["brightnessMin"])
        b_max = float(cues["brightnessMax"])
        if b_min >= b_max:
            raise ValueError("irCues.brightnessMin must be < brightnessMax")

        return cls(
            default_mode=default_mode,
            valid_modes=valid_modes,
            enroll_stages=enroll_stages,
            apps=apps,
            tasks=tasks,
            cal_min_frames=cal_min_frames,
            cal_max_samples=cal_max_samples,
            cal_min_scale=float(cal["minScale"]),
            cal_max_scale=float(cal["maxScale"]),
            cal_min_span_ratio=float(cal["minSpanRatio"]),
            cal_cache_dir=str(cal["cacheDir"]),
            center_tolerance_ratio=float(mp["centerToleranceRatio"]),
            min_box_px=int(mp["minBoxPx"]),
            lit_grab_frames=max(1, int(cues["litGrabFrames"])),
            roi_inset_ratio=float(cues["roiInsetRatio"]),
            pixel_max=float(cues["pixelMax"]),
            pixel16_max=float(cues["pixel16Max"]),
            brightness_min=b_min,
            brightness_max=b_max,
            texture_std_min=float(cues["textureStdMin"]),
            texture_std_ideal=float(cues["textureStdIdeal"]),
            dynamic_range_min=float(cues["dynamicRangeMin"]),
            dynamic_range_low_pct=float(cues["dynamicRangeLowPct"]),
            dynamic_range_high_pct=float(cues["dynamicRangeHighPct"]),
            brightness_edge_score=float(cues["brightnessEdgeScore"]),
            fake_score_max=float(cues["fakeScoreMax"]),
            weight_alignment=float(weights["alignment"]),
            weight_brightness=float(weights["brightness"]),
            weight_texture=float(weights["texture"]),
            embedding_enabled=bool(emb["enabled"]),
            embedding_min_cosine=float(emb["minCosineSimilarity"]),
            source_path=str(source_path),
        )

    @classmethod
    def from_file(cls, path=None):
        cfg_path = Path(path) if path is not None else cls.default_path()
        data = _load_jsonc(cfg_path)
        if not data:
            raise FileNotFoundError("liveness config missing or empty: %s" % cfg_path)
        return cls.from_dict(data, source_path=str(cfg_path))

    def mode_for(self, app=None, task=None):
        """Return active liveness mode ('off'|'always'|'enroll') for app/task."""
        if task is not None:
            tkey = str(task).strip()
            if tkey in self.tasks:
                return self.tasks[tkey]
        if app is not None:
            akey = str(app).strip()
            if akey in self.apps:
                return self.apps[akey]
        return self.default_mode

    def should_check(self, app=None, task=None, stage=None):
        """Return (run_check: bool, reason: str) for the given app/task/stage."""
        mode = self.mode_for(app=app, task=task)
        if mode == "always":
            return True, "always"
        if mode == "enroll":
            st = str(stage or "").strip().lower()
            if st in self.enroll_stages:
                return True, "enroll"
            return False, "not_enroll_stage"
        return False, "mode_off"


class BoxGeometry:
    """Normalizes frame dimensions and face bounding boxes without globals."""

    @staticmethod
    def frame_size(frame):
        """Return (width, height) for a numpy image, IrFrame, or (w, h) tuple."""
        if frame is None:
            return None
        shape = getattr(frame, "shape", None)
        if shape is not None and len(shape) >= 2:
            h, w = int(shape[0]), int(shape[1])
            return (w, h) if w > 0 and h > 0 else None
        w = getattr(frame, "width", None)
        h = getattr(frame, "height", None)
        if w is not None and h is not None:
            w, h = int(w), int(h)
            return (w, h) if w > 0 and h > 0 else None
        if isinstance(frame, (tuple, list)) and len(frame) == 2:
            w, h = int(frame[0]), int(frame[1])
            return (w, h) if w > 0 and h > 0 else None
        return None

    @classmethod
    def parse_box(cls, item):
        """Convert tuple/list/ndarray/dict/Face-object into (x1, y1, x2, y2) or None."""
        if item is None:
            return None
        if hasattr(item, "bbox"):
            item = getattr(item, "bbox")
        elif isinstance(item, dict):
            if "bbox" in item:
                item = item["bbox"]
            elif "box" in item:
                item = item["box"]
            elif all(k in item for k in ("x1", "y1", "x2", "y2")):
                item = (item["x1"], item["y1"], item["x2"], item["y2"])
            elif all(k in item for k in ("x", "y", "w", "h")):
                x, y, w, h = float(item["x"]), float(item["y"]), float(item["w"]), float(item["h"])
                item = (x, y, x + w, y + h)
            else:
                return None
        try:
            vals = list(item)
        except TypeError:
            return None
        if len(vals) < 4:
            return None
        try:
            x1, y1, x2, y2 = float(vals[0]), float(vals[1]), float(vals[2]), float(vals[3])
        except (TypeError, ValueError):
            return None
        if not all(math.isfinite(v) for v in (x1, y1, x2, y2)):
            return None
        return (x1, y1, x2, y2)

    @staticmethod
    def is_valid(box, min_px):
        if box is None:
            return False
        return (box[2] - box[0]) >= min_px and (box[3] - box[1]) >= min_px

    @staticmethod
    def center_and_size(box):
        w = box[2] - box[0]
        h = box[3] - box[1]
        return (box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0, w, h


class IrFrameDecoder:
    """Decodes cam_ir.IrFrame or numpy images into 2D float32 gray and 3-ch uint8."""

    def __init__(self, config):
        self.config = config

    def decode(self, ir_frame):
        """Return (gray_f32_2d, bgr_u8_3d, width, height) or None."""
        if ir_frame is None:
            return None
        if isinstance(ir_frame, np.ndarray):
            return self._from_array(ir_frame)
        data = getattr(ir_frame, "data", None)
        width = getattr(ir_frame, "width", None)
        height = getattr(ir_frame, "height", None)
        if data is None or width is None or height is None:
            return None
        w, h = int(width), int(height)
        if w <= 0 or h <= 0:
            return None
        stride = int(getattr(ir_frame, "stride", 0) or w)
        fmt = str(getattr(ir_frame, "pixel_format", "GRAY8") or "GRAY8").upper()
        buf = bytes(data)
        if not buf:
            return None

        if "16" in fmt:
            row_bytes = max(stride, w * 2)
            need = row_bytes * h
            if len(buf) < need:
                return None
            raw = np.frombuffer(buf[:need], dtype=np.uint8).reshape((h, row_bytes))
            u16 = np.frombuffer(np.ascontiguousarray(raw[:, :w * 2]), dtype=np.uint16).reshape((h, w))
            gray = u16.astype(np.float32) * (self.config.pixel_max / self.config.pixel16_max)
            return self._pack(gray)

        if "BGRA" in fmt or "RGBA" in fmt:
            row_bytes = max(stride, w * 4)
            need = row_bytes * h
            if len(buf) < need:
                return None
            raw = np.frombuffer(buf[:need], dtype=np.uint8).reshape((h, row_bytes))
            px = raw[:, :w * 4].reshape((h, w, 4))
            gray = px[:, :, :3].astype(np.float32).mean(axis=2)
            return self._pack(gray)

        if "BGR" in fmt or "RGB" in fmt:
            row_bytes = max(stride, w * 3)
            need = row_bytes * h
            if len(buf) < need:
                return None
            raw = np.frombuffer(buf[:need], dtype=np.uint8).reshape((h, row_bytes))
            px = raw[:, :w * 3].reshape((h, w, 3))
            gray = px.astype(np.float32).mean(axis=2)
            return self._pack(gray)

        if "YUY" in fmt:
            row_bytes = max(stride, w * 2)
            need = row_bytes * h
            if len(buf) < need:
                return None
            raw = np.frombuffer(buf[:need], dtype=np.uint8).reshape((h, row_bytes))
            gray = raw[:, 0:w * 2:2].astype(np.float32)
            return self._pack(gray)

        # GRAY8 / L8 / NV12 (Y-plane is first h * stride bytes)
        row_bytes = max(stride, w)
        need = row_bytes * h
        if len(buf) < need:
            return None
        raw = np.frombuffer(buf[:need], dtype=np.uint8).reshape((h, row_bytes))
        gray = raw[:, :w].astype(np.float32)
        return self._pack(gray)

    def _from_array(self, arr):
        if arr.ndim == 2:
            h, w = arr.shape
            if h <= 0 or w <= 0:
                return None
            if arr.dtype == np.uint16:
                gray = arr.astype(np.float32) * (self.config.pixel_max / self.config.pixel16_max)
            else:
                gray = arr.astype(np.float32)
            return self._pack(gray)
        if arr.ndim == 3 and arr.shape[2] >= 1:
            h, w = arr.shape[0], arr.shape[1]
            if h <= 0 or w <= 0:
                return None
            channels = arr[:, :, :min(3, arr.shape[2])].astype(np.float32)
            if arr.dtype == np.uint16:
                channels = channels * (self.config.pixel_max / self.config.pixel16_max)
            gray = channels.mean(axis=2)
            return self._pack(gray)
        return None

    def _pack(self, gray):
        clipped = np.clip(gray, 0.0, self.config.pixel_max).astype(np.float32)
        u8 = np.rint(clipped).astype(np.uint8)
        bgr = np.stack((u8, u8, u8), axis=-1)
        h, w = clipped.shape
        return clipped, bgr, int(w), int(h)


class FaceDetectorAdapter:
    """Thin adapter over a passed-in face detector callable or wrapper object.

    Supports plain callables, insightface `det_model.detect(img)` returning
    `(bboxes, kpss)`, and `FaceAnalysis.get(img)` (including sessions wrapped
    by `apps/faces/ov_session.py`). Builds no second device router.
    """

    def __init__(self, detector, min_box_px):
        self.detector = detector
        self.min_box_px = int(min_box_px)

    def detect_boxes(self, image_bgr):
        if self.detector is None:
            return []
        if callable(self.detector):
            raw = self.detector(image_bgr)
        elif callable(getattr(self.detector, "detect", None)):
            raw = self.detector.detect(image_bgr)
        elif callable(getattr(self.detector, "get", None)):
            raw = self.detector.get(image_bgr)
        else:
            return []
        return self._normalize(raw)

    def _normalize(self, raw):
        if raw is None:
            return []
        # InsightFace det_model.detect() returns (bboxes_ndarray, kpss)
        if isinstance(raw, tuple) and len(raw) == 2 and isinstance(raw[0], (np.ndarray, list)):
            raw = raw[0]
        if isinstance(raw, np.ndarray):
            if raw.ndim == 1 and raw.size >= 4:
                items = [raw]
            elif raw.ndim == 2 and raw.shape[1] >= 4:
                items = [raw[i] for i in range(raw.shape[0])]
            else:
                items = []
        elif isinstance(raw, (list, tuple)):
            items = raw
        else:
            return []

        boxes = []
        for item in items:
            box = BoxGeometry.parse_box(item)
            if BoxGeometry.is_valid(box, self.min_box_px):
                boxes.append(box)
        return boxes


@dataclass(frozen=True)
class AffineCalibration:
    """Per-camera IR -> RGB affine mapping (independent scale + offset per axis)."""

    camera_key: str
    rgb_size: tuple
    ir_size: tuple
    scale_x: float
    scale_y: float
    offset_x: float
    offset_y: float
    sample_count: int
    updated_at: float

    def matches(self, camera_key, rgb_size, ir_size):
        return (
            self.camera_key == str(camera_key)
            and tuple(self.rgb_size) == tuple(rgb_size)
            and tuple(self.ir_size) == tuple(ir_size)
        )

    def map_point(self, ix, iy):
        return (
            self.scale_x * float(ix) + self.offset_x,
            self.scale_y * float(iy) + self.offset_y,
        )

    def map_box(self, box):
        x1, y1 = self.map_point(box[0], box[1])
        x2, y2 = self.map_point(box[2], box[3])
        return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))

    def to_dict(self):
        return {
            "camera_key": self.camera_key,
            "rgb_size": [int(self.rgb_size[0]), int(self.rgb_size[1])],
            "ir_size": [int(self.ir_size[0]), int(self.ir_size[1])],
            "scale_x": float(self.scale_x),
            "scale_y": float(self.scale_y),
            "offset_x": float(self.offset_x),
            "offset_y": float(self.offset_y),
            "sample_count": int(self.sample_count),
            "updated_at": float(self.updated_at),
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            return None
        try:
            rgb_sz = tuple(int(v) for v in data["rgb_size"])
            ir_sz = tuple(int(v) for v in data["ir_size"])
            if len(rgb_sz) != 2 or len(ir_sz) != 2:
                return None
            sx, sy = float(data["scale_x"]), float(data["scale_y"])
            ox, oy = float(data["offset_x"]), float(data["offset_y"])
            if not all(math.isfinite(v) for v in (sx, sy, ox, oy)):
                return None
            return cls(
                camera_key=str(data["camera_key"]),
                rgb_size=rgb_sz,
                ir_size=ir_sz,
                scale_x=sx,
                scale_y=sy,
                offset_x=ox,
                offset_y=oy,
                sample_count=int(data.get("sample_count", 0)),
                updated_at=float(data.get("updated_at", 0.0)),
            )
        except (KeyError, TypeError, ValueError):
            return None


class CalibrationStore:
    """Learns and persists per-camera IR->RGB affine calibrations as JSON."""

    def __init__(self, config, cache_dir=None):
        self.config = config
        if cache_dir is not None:
            self.cache_dir = Path(cache_dir)
        else:
            p = Path(config.cal_cache_dir)
            self.cache_dir = p if p.is_absolute() else (_repo_root() / p)

    @staticmethod
    def safe_key(camera_key):
        raw = str(camera_key or "default").strip() or "default"
        slug = re.sub(r"[^A-Za-z0-9._-]+", "_", raw).strip("._-") or "camera"
        if slug != raw or len(slug) > 64:
            digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]
            slug = "%s_%s" % (slug[:48], digest)
        return slug

    def path_for(self, camera_key):
        return self.cache_dir / ("%s.json" % self.safe_key(camera_key))

    def load(self, camera_key, rgb_size, ir_size):
        path = self.path_for(camera_key)
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        cal = AffineCalibration.from_dict(data)
        if cal is None:
            return None
        if not cal.matches(camera_key, rgb_size, ir_size):
            return None
        if not (self.config.cal_min_scale <= cal.scale_x <= self.config.cal_max_scale):
            return None
        if not (self.config.cal_min_scale <= cal.scale_y <= self.config.cal_max_scale):
            return None
        return cal

    def save(self, calibration):
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path = self.path_for(calibration.camera_key)
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(calibration.to_dict(), indent=2), encoding="utf-8")
            tmp.replace(path)
            return path
        except OSError:
            return None

    def fit(self, camera_key, rgb_size, ir_size, samples):
        """Fit (scale_x, scale_y, offset_x, offset_y) from N single-face pairs.

        Uses 1-D least squares on centres when the face moved across at least
        `cal_min_span_ratio` of the IR axis; otherwise falls back to median
        face-box size ratios + median offset so stationary users still calibrate.
        """
        if len(samples) < self.config.cal_min_frames:
            return None
        ir_cx = np.array([s[0] for s in samples], dtype=np.float64)
        ir_cy = np.array([s[1] for s in samples], dtype=np.float64)
        ir_w = np.array([s[2] for s in samples], dtype=np.float64)
        ir_h = np.array([s[3] for s in samples], dtype=np.float64)
        rgb_cx = np.array([s[4] for s in samples], dtype=np.float64)
        rgb_cy = np.array([s[5] for s in samples], dtype=np.float64)
        rgb_w = np.array([s[6] for s in samples], dtype=np.float64)
        rgb_h = np.array([s[7] for s in samples], dtype=np.float64)

        sx, ox = self._fit_axis(ir_cx, rgb_cx, ir_w, rgb_w, ir_size[0])
        sy, oy = self._fit_axis(ir_cy, rgb_cy, ir_h, rgb_h, ir_size[1])
        if sx is None or sy is None:
            return None
        return AffineCalibration(
            camera_key=str(camera_key),
            rgb_size=(int(rgb_size[0]), int(rgb_size[1])),
            ir_size=(int(ir_size[0]), int(ir_size[1])),
            scale_x=float(sx),
            scale_y=float(sy),
            offset_x=float(ox),
            offset_y=float(oy),
            sample_count=len(samples),
            updated_at=time.time(),
        )

    def _fit_axis(self, ir_c, rgb_c, ir_d, rgb_d, ir_extent):
        min_s, max_s = self.config.cal_min_scale, self.config.cal_max_scale
        span = float(np.max(ir_c) - np.min(ir_c))
        min_span = self.config.cal_min_span_ratio * float(max(1, ir_extent))
        if span >= min_span:
            ir_mean = float(np.mean(ir_c))
            rgb_mean = float(np.mean(rgb_c))
            denom = float(np.sum((ir_c - ir_mean) ** 2))
            if denom > 0.0:
                slope = float(np.sum((ir_c - ir_mean) * (rgb_c - rgb_mean)) / denom)
                intercept = rgb_mean - slope * ir_mean
                if min_s <= slope <= max_s and math.isfinite(intercept):
                    return slope, intercept

        ratios = rgb_d / np.maximum(ir_d, 1.0)
        slope = float(np.median(ratios))
        if not (min_s <= slope <= max_s):
            return None, None
        intercept = float(np.median(rgb_c - slope * ir_c))
        if not math.isfinite(intercept):
            return None, None
        return slope, intercept


class IrCueAnalyzer:
    """Evaluates 3D-skin IR brightness and texture cues on a face region."""

    def __init__(self, config):
        self.config = config

    def extract_roi(self, ir_gray, ir_box):
        h, w = ir_gray.shape
        x1, y1, x2, y2 = ir_box
        inset_x = (x2 - x1) * self.config.roi_inset_ratio
        inset_y = (y2 - y1) * self.config.roi_inset_ratio
        ix1 = max(0, min(w - 1, int(math.floor(x1 + inset_x))))
        iy1 = max(0, min(h - 1, int(math.floor(y1 + inset_y))))
        ix2 = max(ix1 + 1, min(w, int(math.ceil(x2 - inset_x))))
        iy2 = max(iy1 + 1, min(h, int(math.ceil(y2 - inset_y))))
        return ir_gray[iy1:iy2, ix1:ix2]

    def evaluate(self, ir_gray, ir_box):
        """Return (ok: bool, reason: str, bright_score: float, texture_score: float, fail_ratio: float)."""
        roi = self.extract_roi(ir_gray, ir_box)
        if roi.size == 0:
            return False, "ir_empty_roi", 0.0, 0.0, 0.0

        mean_val = float(np.mean(roi))
        std_val = float(np.std(roi))
        p_lo, p_hi = np.percentile(
            roi,
            [self.config.dynamic_range_low_pct, self.config.dynamic_range_high_pct],
        )
        dyn_range = float(p_hi - p_lo)

        b_min = self.config.brightness_min
        b_max = self.config.brightness_max
        if mean_val < b_min:
            ratio = _clamp01(mean_val / max(b_min, 1e-6))
            return False, "ir_too_dark", 0.0, 0.0, ratio
        if mean_val > b_max:
            over = mean_val - b_max
            span = max(self.config.pixel_max - b_max, 1.0)
            ratio = _clamp01(1.0 - over / span)
            return False, "ir_too_bright", 0.0, 0.0, ratio

        b_mid = (b_min + b_max) / 2.0
        b_half = max((b_max - b_min) / 2.0, 1e-6)
        dist = abs(mean_val - b_mid) / b_half
        edge = self.config.brightness_edge_score
        bright_score = _clamp01(1.0 - (1.0 - edge) * dist)

        if std_val < self.config.texture_std_min or dyn_range < self.config.dynamic_range_min:
            std_ratio = _clamp01(std_val / max(self.config.texture_std_min, 1e-6))
            rng_ratio = _clamp01(dyn_range / max(self.config.dynamic_range_min, 1e-6))
            return False, "ir_too_flat", bright_score, 0.0, min(std_ratio, rng_ratio)

        tex_score = _clamp01(std_val / max(self.config.texture_std_ideal, self.config.texture_std_min, 1e-6))
        return True, "ok", bright_score, tex_score, 1.0


class LivenessChecker:
    """OOP IR + colour face liveness checker with per-camera auto-calibration."""

    def __init__(self, detector=None, ir_reader=None, config=None,
                 config_path=None, cache_dir=None, embedding_hook=None):
        if isinstance(config, LivenessConfig):
            self.config = config
        elif isinstance(config, dict):
            self.config = LivenessConfig.from_dict(config)
        else:
            self.config = LivenessConfig.from_file(config_path)
        self.ir_reader = ir_reader
        self.embedding_hook = embedding_hook
        self._decoder = IrFrameDecoder(self.config)
        self._detector = FaceDetectorAdapter(detector, self.config.min_box_px)
        self._store = CalibrationStore(self.config, cache_dir=cache_dir)
        self._cues = IrCueAnalyzer(self.config)
        self._calibrations = {}   # camera_key -> AffineCalibration
        self._pending = {}        # (camera_key, rgb_size, ir_size) -> list[sample]

    def mode_for(self, app=None, task=None):
        return self.config.mode_for(app=app, task=task)

    def get_calibration(self, camera_key, rgb_size=None, ir_size=None):
        """Return active or cached AffineCalibration for camera_key, or None."""
        key = str(camera_key or "default")
        cal = self._calibrations.get(key)
        if cal is not None:
            if rgb_size is None or ir_size is None or cal.matches(key, rgb_size, ir_size):
                return cal
        if rgb_size is not None and ir_size is not None:
            loaded = self._store.load(key, rgb_size, ir_size)
            if loaded is not None:
                self._calibrations[key] = loaded
                return loaded
        return None

    def reset_calibration(self, camera_key=None):
        """Clear in-memory calibration and pending samples (for one camera or all)."""
        if camera_key is None:
            self._calibrations.clear()
            self._pending.clear()
            return
        key = str(camera_key)
        self._calibrations.pop(key, None)
        for pk in [k for k in self._pending if k[0] == key]:
            self._pending.pop(pk, None)

    def check(self, rgb_frame, rgb_box, ir_frame=None, *, camera_key="default",
              app=None, task=None, stage=None, ir_reader=None, rgb_face_count=1):
        """Run one IR + colour liveness check. Never raises."""
        try:
            return self._check_impl(
                rgb_frame=rgb_frame,
                rgb_box=rgb_box,
                ir_frame=ir_frame,
                camera_key=camera_key,
                app=app,
                task=task,
                stage=stage,
                ir_reader=ir_reader,
                rgb_face_count=rgb_face_count,
            )
        except Exception as exc:                             # noqa: BLE001
            return LivenessResult("unknown", 0.0, "error:%s" % type(exc).__name__)

    def _acquire_ir(self, ir_frame, ir_reader):
        if ir_frame is not None:
            return ir_frame, ""
        reader = ir_reader if ir_reader is not None else self.ir_reader
        if reader is None:
            return None, "no_ir_stream"
        grab_lit = getattr(reader, "grab_lit", None)
        if callable(grab_lit):
            try:
                frame = grab_lit(frames=self.config.lit_grab_frames)
            except TypeError:
                frame = grab_lit()
            return (frame, "") if frame is not None else (None, "no_ir_frame")
        grab = getattr(reader, "grab", None)
        if callable(grab):
            frame = grab()
            return (frame, "") if frame is not None else (None, "no_ir_frame")
        return None, "no_ir_stream"

    def _resolve_camera_key(self, camera_key, ir_frame):
        key = str(camera_key or "").strip()
        if key and key != "default":
            return key
        for attr in ("display_name", "source_id"):
            val = str(getattr(ir_frame, attr, "") or "").strip()
            if val:
                return val
        return "default"

    def _load_or_invalidate_calibration(self, cam_key, rgb_size, ir_size):
        cal = self._calibrations.get(cam_key)
        if cal is not None:
            if cal.matches(cam_key, rgb_size, ir_size):
                return cal
            self._calibrations.pop(cam_key, None)
            for pk in [k for k in self._pending if k[0] == cam_key]:
                self._pending.pop(pk, None)
        loaded = self._store.load(cam_key, rgb_size, ir_size)
        if loaded is not None:
            self._calibrations[cam_key] = loaded
            return loaded
        return None

    def _record_calibration_sample(self, cam_key, rgb_size, ir_size, ir_box, rgb_box):
        pkey = (cam_key, rgb_size, ir_size)
        # Drop any stale resolution buffers for this camera key
        for old_key in [k for k in self._pending if k[0] == cam_key and k != pkey]:
            self._pending.pop(old_key, None)
        buf = self._pending.setdefault(pkey, [])
        icx, icy, iw, ih = BoxGeometry.center_and_size(ir_box)
        rcx, rcy, rw, rh = BoxGeometry.center_and_size(rgb_box)
        buf.append((icx, icy, iw, ih, rcx, rcy, rw, rh))
        if len(buf) > self.config.cal_max_samples:
            del buf[:-self.config.cal_max_samples]
        if len(buf) < self.config.cal_min_frames:
            return None
        cal = self._store.fit(cam_key, rgb_size, ir_size, buf)
        if cal is not None:
            self._calibrations[cam_key] = cal
            self._pending.pop(pkey, None)
            self._store.save(cal)
        return cal

    def _match_ir_box(self, cal, ir_boxes, rgb_box):
        rcx, rcy, rw, rh = BoxGeometry.center_and_size(rgb_box)
        best_box, best_dist, best_mapped = None, None, None
        for box in ir_boxes:
            icx, icy, _, _ = BoxGeometry.center_and_size(box)
            mx, my = cal.map_point(icx, icy)
            nx = abs(mx - rcx) / max(rw, 1.0)
            ny = abs(my - rcy) / max(rh, 1.0)
            dist = math.hypot(nx, ny)
            if best_dist is None or dist < best_dist:
                best_box, best_dist, best_mapped = box, dist, (mx, my)
        return best_box, best_mapped

    def _check_alignment(self, mapped_center, rgb_box):
        mx, my = mapped_center
        rx1, ry1, rx2, ry2 = rgb_box
        rw = max(rx2 - rx1, 1.0)
        rh = max(ry2 - ry1, 1.0)
        tol_x = rw * self.config.center_tolerance_ratio
        tol_y = rh * self.config.center_tolerance_ratio
        inside = (rx1 - tol_x <= mx <= rx2 + tol_x) and (ry1 - tol_y <= my <= ry2 + tol_y)
        if not inside:
            return False, 0.0
        rcx = (rx1 + rx2) / 2.0
        rcy = (ry1 + ry2) / 2.0
        half_x = (rw / 2.0) + tol_x
        half_y = (rh / 2.0) + tol_y
        norm = max(abs(mx - rcx) / max(half_x, 1e-6), abs(my - rcy) / max(half_y, 1e-6))
        return True, _clamp01(1.0 - norm)

    def _check_embedding_stub(self, rgb_frame, rgb_box, ir_gray, ir_box):
        if not self.config.embedding_enabled or not callable(self.embedding_hook):
            return True, None
        sim = self.embedding_hook(rgb_frame, rgb_box, ir_gray, ir_box)
        if sim is None:
            return True, None
        return float(sim) >= self.config.embedding_min_cosine, float(sim)

    def _check_impl(self, rgb_frame, rgb_box, ir_frame, camera_key,
                    app, task, stage, ir_reader, rgb_face_count):
        run_now, gate_reason = self.config.should_check(app=app, task=task, stage=stage)
        if not run_now:
            return LivenessResult("unknown", 0.0, gate_reason)

        rgb_size = BoxGeometry.frame_size(rgb_frame)
        parsed_rgb = BoxGeometry.parse_box(rgb_box)
        if rgb_size is None or not BoxGeometry.is_valid(parsed_rgb, self.config.min_box_px):
            return LivenessResult("unknown", 0.0, "no_rgb_face")

        raw_ir, ir_err = self._acquire_ir(ir_frame, ir_reader)
        if raw_ir is None:
            return LivenessResult("unknown", 0.0, ir_err)

        decoded = self._decoder.decode(raw_ir)
        if decoded is None:
            return LivenessResult("unknown", 0.0, "invalid_ir_frame")
        ir_gray, ir_bgr, ir_w, ir_h = decoded
        ir_size = (ir_w, ir_h)
        cam_key = self._resolve_camera_key(camera_key, raw_ir)

        cal = self._load_or_invalidate_calibration(cam_key, rgb_size, ir_size)
        ir_boxes = self._detector.detect_boxes(ir_bgr)
        if not ir_boxes:
            return LivenessResult("unknown", 0.0, "no_ir_face")

        if cal is None:
            if int(rgb_face_count) != 1 or len(ir_boxes) != 1:
                return LivenessResult("unknown", 0.0, "not_calibrated_multi_face")
            cal = self._record_calibration_sample(cam_key, rgb_size, ir_size, ir_boxes[0], parsed_rgb)
            if cal is None:
                return LivenessResult("unknown", 0.0, "not_calibrated")

        ir_box, mapped_center = self._match_ir_box(cal, ir_boxes, parsed_rgb)
        aligned, align_score = self._check_alignment(mapped_center, parsed_rgb)
        if not aligned:
            return LivenessResult("fake", 0.0, "ir_face_misaligned")

        cue_ok, cue_reason, bright_score, tex_score, fail_ratio = self._cues.evaluate(ir_gray, ir_box)
        if not cue_ok:
            score = round(self.config.fake_score_max * fail_ratio, 4)
            return LivenessResult("fake", score, cue_reason)

        emb_ok, emb_sim = self._check_embedding_stub(rgb_frame, parsed_rgb, ir_gray, ir_box)
        if not emb_ok:
            ratio = _clamp01(max(0.0, emb_sim) / max(self.config.embedding_min_cosine, 1e-6))
            return LivenessResult("fake", round(self.config.fake_score_max * ratio, 4), "embedding_mismatch")

        w_sum = (
            self.config.weight_alignment
            + self.config.weight_brightness
            + self.config.weight_texture
        )
        raw_score = (
            self.config.weight_alignment * align_score
            + self.config.weight_brightness * bright_score
            + self.config.weight_texture * tex_score
        ) / max(w_sum, 1e-6)
        return LivenessResult("real", round(_clamp01(raw_score), 4), "ok")
