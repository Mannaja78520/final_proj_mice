"""Offline tiled + multi-scale face detection for photographer images up to 24 MP.

Opt-in only and never real-time: live cameras and friend apps keep their default
realtime behaviour unchanged. All tile sizes, overlap, scales and NMS thresholds
come from config/photo_mode.json. Reuses the existing face detector wrappers
under apps/faces (friend_api.look or any supplied apps/faces detector callable)
without building a second device router.
"""
from dataclasses import dataclass, field
import io
import json
import math
import os
import re
import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CODE = _HERE.parent
_DEFAULT_CONFIG = _CODE / "config" / "photo_mode.json"

if str(_CODE / "tools") not in sys.path:
    sys.path.insert(0, str(_CODE / "tools"))
if str(_CODE / "apps" / "faces") not in sys.path:
    sys.path.insert(0, str(_CODE / "apps" / "faces"))

try:
    import registry as _registry
except Exception:                                        # noqa: BLE001
    _registry = None

try:
    import friend_api as _friend_api
except Exception:                                        # noqa: BLE001
    _friend_api = None


def _load_jsonc(path):
    p = Path(path)
    if _registry is not None:
        return _registry.load(p, {})
    if not p.is_file():
        return {}
    raw = p.read_text(encoding="utf-8")
    cleaned = re.sub(r'(^|\s)//.*$', "", raw, flags=re.M)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
    return json.loads(cleaned)


@dataclass(frozen=True)
class PhotoModeConfig:
    """Data-driven settings loaded from config/photo_mode.json."""

    enabled_by_default: bool
    opt_in_only: bool
    max_megapixels: float
    tile_size: int
    overlap: float
    scales: tuple
    full_frame_pass: bool
    nms_iou_threshold: float
    clipped_containment_threshold: float
    min_face_px: int
    min_score: float
    edge_margin_ratio: float
    jpeg_quality: int
    max_tile_bytes: int
    max_tiles_per_image: int
    busy_retries: int
    timeout_seconds: float
    source_path: str = ""

    @property
    def max_pixels(self):
        return int(round(self.max_megapixels * 1_000_000))

    @classmethod
    def from_dict(cls, data, source_path=""):
        if not isinstance(data, dict):
            raise ValueError("photo_mode config must be a JSON object")
        tile_size = int(data.get("tileSize", 1280))
        if tile_size < 64:
            raise ValueError("tileSize must be >= 64")
        overlap = float(data.get("overlap", 0.25))
        if not (0.0 <= overlap < 0.85):
            raise ValueError("overlap must be in [0.0, 0.85)")
        raw_scales = data.get("scales")
        if not isinstance(raw_scales, (list, tuple)) or not raw_scales:
            raise ValueError("scales must be a non-empty list of positive numbers")
        scales = tuple(float(s) for s in raw_scales)
        if any(s <= 0.0 or s > 2.0 for s in scales):
            raise ValueError("every scale must be in (0.0, 2.0]")
        max_mp = float(data.get("maxMegapixels", 24.0))
        if max_mp <= 0.0:
            raise ValueError("maxMegapixels must be positive")
        iou = float(data.get("nmsIouThreshold", 0.45))
        if not (0.0 < iou <= 1.0):
            raise ValueError("nmsIouThreshold must be in (0.0, 1.0]")
        contain = float(data.get("clippedContainmentThreshold", 0.7))
        if not (0.0 < contain <= 1.0):
            raise ValueError("clippedContainmentThreshold must be in (0.0, 1.0]")
        return cls(
            enabled_by_default=bool(data.get("enabledByDefault", False)),
            opt_in_only=bool(data.get("optInOnly", True)),
            max_megapixels=max_mp,
            tile_size=tile_size,
            overlap=overlap,
            scales=scales,
            full_frame_pass=bool(data.get("fullFramePass", True)),
            nms_iou_threshold=iou,
            clipped_containment_threshold=contain,
            min_face_px=max(1, int(data.get("minFacePx", 20))),
            min_score=float(data.get("minScore", 0.0)),
            edge_margin_ratio=max(0.0, float(data.get("edgeMarginRatio", 0.02))),
            jpeg_quality=max(50, min(98, int(data.get("jpegQuality", 92)))),
            max_tile_bytes=max(65536, int(data.get("maxTileBytes", 2 * 1024 * 1024))),
            max_tiles_per_image=max(1, int(data.get("maxTilesPerImage", 120))),
            busy_retries=max(0, int(data.get("busyRetries", 6))),
            timeout_seconds=max(1.0, float(data.get("timeoutSeconds", 30.0))),
            source_path=str(source_path),
        )

    @classmethod
    def from_file(cls, path=None):
        cfg_path = Path(
            path or os.environ.get("MICE_PHOTO_MODE_CONFIG") or _DEFAULT_CONFIG
        )
        data = _load_jsonc(cfg_path)
        if not data:
            raise FileNotFoundError("photo_mode config missing or empty: %s" % cfg_path)
        return cls.from_dict(data, source_path=str(cfg_path))


@dataclass(frozen=True)
class TileSpec:
    """One scaled crop region in the multi-scale tile pyramid."""

    scale: float
    scaled_width: int
    scaled_height: int
    x: int
    y: int
    w: int
    h: int
    orig_x: float
    orig_y: float
    orig_w: float
    orig_h: float
    is_full_frame: bool
    interior_edges: tuple   # (left, top, right, bottom) True if interior seam


class TilePlanner:
    """Computes overlapping multi-scale tiles for stills up to maxMegapixels."""

    def __init__(self, config):
        self.config = config

    def working_size(self, width, height):
        width, height = int(width), int(height)
        if width <= 0 or height <= 0:
            raise ValueError("image dimensions must be positive")
        pixels = width * height
        if pixels <= self.config.max_pixels:
            return width, height, 1.0
        scale = math.sqrt(self.config.max_pixels / float(pixels))
        work_w = max(1, int(math.floor(width * scale)))
        work_h = max(1, int(math.floor(height * scale)))
        return work_w, work_h, work_w / float(width)

    @staticmethod
    def _axis_starts(length, tile_size, stride):
        if length <= tile_size:
            return [0]
        starts = []
        pos = 0
        while pos + tile_size < length:
            starts.append(pos)
            pos += stride
        last = length - tile_size
        if not starts or starts[-1] != last:
            starts.append(last)
        return starts

    def plan(self, width, height):
        """Return (work_w, work_h, work_scale, list[TileSpec])."""
        work_w, work_h, work_scale = self.working_size(width, height)
        tile_sz = self.config.tile_size
        stride = max(1, int(round(tile_sz * (1.0 - self.config.overlap))))
        tiles = []
        seen = set()
        has_small_full = False

        def add_tile(eff_scale, sw, sh, x, y, w, h):
            key = (sw, sh, x, y, w, h)
            if key in seen or len(tiles) >= self.config.max_tiles_per_image:
                return
            seen.add(key)
            full = (w == sw and h == sh)
            interior = (x > 0, y > 0, x + w < sw, y + h < sh)
            tiles.append(TileSpec(
                scale=eff_scale,
                scaled_width=sw,
                scaled_height=sh,
                x=x,
                y=y,
                w=w,
                h=h,
                orig_x=x / eff_scale,
                orig_y=y / eff_scale,
                orig_w=w / eff_scale,
                orig_h=h / eff_scale,
                is_full_frame=full,
                interior_edges=interior,
            ))

        for rel_scale in self.config.scales:
            sw = max(1, int(round(work_w * rel_scale)))
            sh = max(1, int(round(work_h * rel_scale)))
            eff_scale = sw / float(width)
            xs = self._axis_starts(sw, tile_sz, stride)
            ys = self._axis_starts(sh, tile_sz, stride)
            for y in ys:
                th = min(tile_sz, sh - y)
                for x in xs:
                    tw = min(tile_sz, sw - x)
                    add_tile(eff_scale, sw, sh, x, y, tw, th)
            if sw <= tile_sz and sh <= tile_sz:
                has_small_full = True

        if self.config.full_frame_pass and not has_small_full:
            longest = max(work_w, work_h)
            fit_scale = min(1.0, tile_sz / float(longest))
            sw = max(1, int(round(work_w * fit_scale)))
            sh = max(1, int(round(work_h * fit_scale)))
            eff_scale = sw / float(width)
            add_tile(eff_scale, sw, sh, 0, 0, sw, sh)

        return work_w, work_h, work_scale, tiles


class ImageSlicer:
    """Loads an image and encodes TileSpec crops to JPEG bytes."""

    def __init__(self, jpeg_quality=92, max_tile_bytes=2 * 1024 * 1024):
        self.jpeg_quality = int(jpeg_quality)
        self.max_tile_bytes = int(max_tile_bytes)

    def open(self, source):
        """Return (width, height, handle) from a file path, bytes, or PIL image."""
        pil_img = self._try_pil_open(source)
        if pil_img is not None:
            w, h = pil_img.size
            return w, h, ("pil", pil_img)
        cv_img = self._try_cv2_open(source)
        if cv_img is not None:
            h, w = cv_img.shape[:2]
            return int(w), int(h), ("cv2", cv_img)
        raise RuntimeError(
            "Pillow or OpenCV is required to slice real image files for photo mode"
        )

    @staticmethod
    def _try_pil_open(source):
        try:
            from PIL import Image, ImageOps              # noqa: PLC0415
        except ImportError:
            return None
        if isinstance(source, Image.Image):
            return ImageOps.exif_transpose(source).convert("RGB")
        if isinstance(source, (bytes, bytearray)):
            img = Image.open(io.BytesIO(source))
        else:
            img = Image.open(Path(source))
        return ImageOps.exif_transpose(img).convert("RGB")

    @staticmethod
    def _try_cv2_open(source):
        try:
            import cv2                                   # noqa: PLC0415
            import numpy as np                           # noqa: PLC0415
        except ImportError:
            return None
        if isinstance(source, (bytes, bytearray)):
            arr = np.frombuffer(source, dtype=np.uint8)
            return cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if isinstance(source, (str, Path)):
            return cv2.imread(str(source), cv2.IMREAD_COLOR)
        return None

    def crop_jpeg(self, handle, tile):
        kind, img = handle
        if kind == "pil":
            return self._crop_pil(img, tile)
        if kind == "cv2":
            return self._crop_cv2(img, tile)
        raise ValueError("unknown image handle kind: %r" % (kind,))

    def _crop_pil(self, img, tile):
        from PIL import Image                            # noqa: PLC0415
        if img.size != (tile.scaled_width, tile.scaled_height):
            resample = getattr(Image, "Resampling", Image).LANCZOS
            scaled = img.resize((tile.scaled_width, tile.scaled_height), resample)
        else:
            scaled = img
        crop = scaled.crop((tile.x, tile.y, tile.x + tile.w, tile.y + tile.h))
        quality = self.jpeg_quality
        while True:
            buf = io.BytesIO()
            crop.save(buf, format="JPEG", quality=quality)
            data = buf.getvalue()
            if len(data) <= self.max_tile_bytes or quality <= 60:
                return data
            quality = max(60, quality - 10)

    def _crop_cv2(self, img, tile):
        import cv2                                       # noqa: PLC0415
        h, w = img.shape[:2]
        if (w, h) != (tile.scaled_width, tile.scaled_height):
            interp = cv2.INTER_AREA if tile.scaled_width < w else cv2.INTER_CUBIC
            scaled = cv2.resize(img, (tile.scaled_width, tile.scaled_height),
                                interpolation=interp)
        else:
            scaled = img
        crop = scaled[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w]
        quality = self.jpeg_quality
        while True:
            ok, enc = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if not ok:
                raise RuntimeError("failed to JPEG-encode photo_mode tile")
            data = enc.tobytes()
            if len(data) <= self.max_tile_bytes or quality <= 60:
                return data
            quality = max(60, quality - 10)


class FriendApiFaceDetector:
    """Reuses apps/faces/friend_api.look without duplicating partner contracts."""

    def __init__(self, entry, token, camera="photo-mode",
                 timeout_s=30.0, busy_retries=6, look_fn=None, sleep_fn=time.sleep):
        self.entry = entry
        self.token = token
        self.camera = camera
        self.timeout_s = float(timeout_s)
        self.busy_retries = max(0, int(busy_retries))
        self.look_fn = look_fn if look_fn is not None else (
            _friend_api.look if _friend_api is not None else None
        )
        self.sleep_fn = sleep_fn
        self.stopped_reason = ""

    def detect(self, tile_jpeg, tile_spec=None):
        if self.stopped_reason:
            return []
        if not callable(self.look_fn):
            raise RuntimeError("apps/faces/friend_api.look is unavailable")
        for attempt in range(self.busy_retries + 1):
            state, faces, detail = self.look_fn(
                self.entry, self.token, tile_jpeg, self.camera, timeout=self.timeout_s
            )
            if state == "ok":
                return list(faces or [])
            if state == "kept":
                self.stopped_reason = "kept: %s" % detail
                return []
            if state in ("busy", "loading") and attempt < self.busy_retries:
                self.sleep_fn(min(4.0, 0.5 * (2 ** attempt)))
                continue
            return []
        return []


class CallableFaceDetector:
    """Thin adapter for any apps/faces detector wrapper callable."""

    def __init__(self, fn):
        if not callable(fn):
            raise TypeError("detector callable must be callable")
        self.fn = fn

    def detect(self, tile_jpeg, tile_spec=None):
        try:
            return list(self.fn(tile_jpeg, tile_spec) or [])
        except TypeError:
            return list(self.fn(tile_jpeg) or [])


class DetectionMerger:
    """Maps tile detections to original coordinates and deduplicates via NMS."""

    def __init__(self, config):
        self.config = config

    @staticmethod
    def _intersection_area(box_a, box_b):
        ax1, ay1, ax2, ay2 = box_a
        bx1, by1, bx2, by2 = box_b
        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        return max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)

    @classmethod
    def iou(cls, box_a, box_b):
        inter = cls._intersection_area(box_a, box_b)
        if inter <= 0.0:
            return 0.0
        area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
        area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
        union = area_a + area_b - inter
        return inter / union if union > 0.0 else 0.0

    @classmethod
    def containment(cls, inner_box, outer_box):
        area_in = max(0.0, inner_box[2] - inner_box[0]) * max(0.0, inner_box[3] - inner_box[1])
        if area_in <= 0.0:
            return 0.0
        return cls._intersection_area(inner_box, outer_box) / area_in

    def map_detection(self, raw, tile, orig_width, orig_height):
        if not isinstance(raw, dict):
            return None
        box = raw.get("box")
        if not (isinstance(box, (list, tuple)) and len(box) == 4):
            return None
        bx1, by1, bx2, by2 = (float(v) for v in box)
        if bx2 <= bx1 or by2 <= by1:
            return None
        ox1 = max(0.0, min(float(orig_width), (tile.x + bx1) / tile.scale))
        oy1 = max(0.0, min(float(orig_height), (tile.y + by1) / tile.scale))
        ox2 = max(0.0, min(float(orig_width), (tile.x + bx2) / tile.scale))
        oy2 = max(0.0, min(float(orig_height), (tile.y + by2) / tile.scale))
        if (ox2 - ox1) < self.config.min_face_px or (oy2 - oy1) < self.config.min_face_px:
            return None
        score = raw.get("score")
        if isinstance(score, (int, float)) and not isinstance(score, bool):
            score_val = float(score)
            if score_val < self.config.min_score:
                return None
        else:
            score_val = None
        mx = tile.w * self.config.edge_margin_ratio
        my = tile.h * self.config.edge_margin_ratio
        ie = tile.interior_edges
        clipped = (
            (ie[0] and bx1 <= mx)
            or (ie[1] and by1 <= my)
            or (ie[2] and bx2 >= tile.w - mx)
            or (ie[3] and by2 >= tile.h - my)
        )
        out = dict(raw)
        out["box"] = [round(ox1, 2), round(oy1, 2), round(ox2, 2), round(oy2, 2)]
        out["score"] = score_val
        out["_clipped"] = clipped
        out["_scale"] = round(tile.scale, 4)
        return out

    @staticmethod
    def _rank_key(det):
        b = det["box"]
        area = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
        score = det.get("score")
        score_num = float(score) if isinstance(score, (int, float)) else 0.0
        return (
            1 if det.get("known") else 0,
            0 if det.get("_clipped") else 1,
            score_num,
            area,
        )

    def merge(self, mapped):
        ordered = sorted(mapped, key=self._rank_key, reverse=True)
        kept = []
        for cand in ordered:
            match = None
            for existing in kept:
                if (self.iou(cand["box"], existing["box"]) >= self.config.nms_iou_threshold
                        or (cand.get("_clipped")
                            and self.containment(cand["box"], existing["box"])
                            >= self.config.clipped_containment_threshold)):
                    match = existing
                    break
            if match is None:
                item = {k: v for k, v in cand.items() if not k.startswith("_")}
                item["seenScales"] = [cand["_scale"]]
                item["tileHits"] = 1
                kept.append(item)
            else:
                if cand["_scale"] not in match["seenScales"]:
                    match["seenScales"].append(cand["_scale"])
                match["tileHits"] += 1
        if _friend_api is not None and hasattr(_friend_api, "nearest_first"):
            return _friend_api.nearest_first(kept)
        return sorted(
            kept,
            key=lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]),
            reverse=True,
        )


@dataclass
class PhotoModeResult:
    """Output summary from an offline photo-mode pass."""

    width: int
    height: int
    work_width: int
    work_height: int
    work_scale: float
    tiles_run: int
    raw_detections: int
    faces: list = field(default_factory=list)
    scales_used: list = field(default_factory=list)
    stopped_reason: str = ""


class PhotoModeProcessor:
    """Opt-in offline multi-scale tiled face processor for up to 24 MP stills."""

    def __init__(self, detector, config=None, slicer=None):
        self.config = config if isinstance(config, PhotoModeConfig) else PhotoModeConfig.from_file(config)
        self.detector = detector if hasattr(detector, "detect") else CallableFaceDetector(detector)
        self.planner = TilePlanner(self.config)
        self.slicer = slicer if slicer is not None else ImageSlicer(
            jpeg_quality=self.config.jpeg_quality,
            max_tile_bytes=self.config.max_tile_bytes,
        )
        self.merger = DetectionMerger(self.config)

    def run(self, image_source, *, opt_in=False):
        """Run tiled multi-scale detection. Requires opt_in=True when optInOnly."""
        if self.config.opt_in_only and not opt_in:
            raise ValueError(
                "photo_mode is offline and opt-in only; pass opt_in=True to run"
            )
        orig_w, orig_h, handle = self.slicer.open(image_source)
        work_w, work_h, work_scale, tiles = self.planner.plan(orig_w, orig_h)
        mapped = []
        tiles_run = 0
        scales_used = []
        stopped_reason = ""

        for tile in tiles:
            if getattr(self.detector, "stopped_reason", ""):
                stopped_reason = self.detector.stopped_reason
                break
            tile_bytes = self.slicer.crop_jpeg(handle, tile)
            raw_list = self.detector.detect(tile_bytes, tile)
            tiles_run += 1
            rounded_scale = round(tile.scale, 4)
            if rounded_scale not in scales_used:
                scales_used.append(rounded_scale)
            for raw in raw_list or ():
                m = self.merger.map_detection(raw, tile, orig_w, orig_h)
                if m is not None:
                    mapped.append(m)
            if getattr(self.detector, "stopped_reason", ""):
                stopped_reason = self.detector.stopped_reason
                break

        faces = self.merger.merge(mapped)
        return PhotoModeResult(
            width=orig_w,
            height=orig_h,
            work_width=work_w,
            work_height=work_h,
            work_scale=work_scale,
            tiles_run=tiles_run,
            raw_detections=len(mapped),
            faces=faces,
            scales_used=scales_used,
            stopped_reason=stopped_reason,
        )
