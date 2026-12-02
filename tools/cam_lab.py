#!/usr/bin/env python3
"""Guided camera lab test runner for non-engineers (Thai / English).

    python tools/cam_lab.py                                      # interactive guided run
    python tools/cam_lab.py --replay .local/cam_probe/2026-12-02/brio_faces_b --auto
    python tools/cam_lab.py --live-auto --session desk_empty     # live desk dry-run, no person
    python tools/cam_lab.py --resume <session>                   # continue saved session
    python tools/cam_lab.py --preflight-only                     # check camera/packages/models/gallery

All distances, modes, spoof scenarios, lighting scenarios, and prompts live in
config/cam_lab.json. Detection size and match threshold come from
config/face_openvino.json (single source of truth). Reuses main_python/cam_caps.py,
cam_uvc.py, cam_ir.py, cam_liveness.py, apps/faces/ov_session.py, and reads the
Face_Regonize gallery strictly READ-ONLY (never commits real names or images).
"""
from dataclasses import asdict, dataclass, field
import argparse
import importlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
for _sub in ("tools", "main_python", "apps/faces"):
    _p = str(ROOT / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_CONFIG = ROOT / "config" / "cam_lab.json"
DEFAULT_OV_CONFIG = ROOT / "config" / "face_openvino.json"
DEFAULT_LIVENESS_CONFIG = ROOT / "config" / "liveness.json"
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".webp")
_NO_WIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _load_jsonc(path):
    import registry
    return registry.load(Path(path), {})


def _percentile(values, q):
    if not values:
        return 0.0
    ordered = sorted(float(v) for v in values)
    idx = (len(ordered) - 1) * (float(q) / 100.0)
    lo = int(idx)
    hi = min(len(ordered) - 1, lo + 1)
    frac = idx - lo
    return round(ordered[lo] * (1.0 - frac) + ordered[hi] * frac, 2)


def _safe_session_name(raw):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(raw or "").strip()).strip("._-")
    return cleaned or time.strftime("lab_%Y%m%d_%H%M%S")


def _person_label(index):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    if index < len(letters):
        return f"Person {letters[index]}"
    return f"Person {index + 1}"


def _probe_friend_site_packages(friend_dir):
    """Add compatible Face_Regonize venv site-packages read-only when insightface is absent."""
    candidates = [
        Path(friend_dir) / "backend" / ".venv" / "Lib" / "site-packages",
        Path(friend_dir) / ".venv" / "Lib" / "site-packages",
    ]
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}"
    for site in candidates:
        if not site.is_dir():
            continue
        cfg = site.parents[1] / "pyvenv.cfg"
        if cfg.is_file():
            txt = cfg.read_text(encoding="utf-8", errors="replace")
            if f"version = {py_ver}" not in txt and f"version_info = {py_ver}" not in txt:
                continue
        s = str(site)
        if s not in sys.path:
            sys.path.append(s)
        return s
    return ""


@dataclass(frozen=True)
class PreflightItem:
    key: str
    status: str   # "ok" | "warn" | "fail"
    detail: str
    fix: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass
class PreflightReport:
    items: list = field(default_factory=list)
    camera_name: str = ""
    camera_usb_id: str = ""
    gallery_count: int = 0
    ir_available: bool = False

    @property
    def ready(self):
        return all(item.status != "fail" for item in self.items)

    def to_dict(self):
        return {
            "ready": self.ready,
            "camera_name": self.camera_name,
            "camera_usb_id": self.camera_usb_id,
            "gallery_count": self.gallery_count,
            "ir_available": self.ir_available,
            "items": [i.to_dict() for i in self.items],
        }


class LabConfig:
    """Data-driven lab runner configuration merged with config/face_openvino.json."""

    def __init__(self, data, ov_data, root=ROOT):
        self.root = Path(root)
        self.raw = dict(data or {})
        self.schema_version = int(self.raw.get("schemaVersion", 1))
        self.default_lang = str(self.raw.get("defaultLang", "th"))
        out_raw = Path(self.raw.get("outputDir", ".local/cam_lab"))
        self.output_dir = out_raw if out_raw.is_absolute() else (self.root / out_raw)
        self.preferred_cameras = [str(x) for x in self.raw.get("preferredCameras", [])]
        self.virtual_tokens = [str(x).lower() for x in self.raw.get("virtualCameraTokens", [])]
        self.excluded_tokens = [str(x).lower() for x in self.raw.get("excludedTokens", [])]
        friend_raw = Path(os.environ.get("FACE_REGONIZE", self.raw.get("friendDir", "../Face_Regonize")))
        self.friend_dir = friend_raw if friend_raw.is_absolute() else (self.root / friend_raw).resolve()
        self.verdict_search_paths = list(self.raw.get("verdictSearchPaths", []))
        self.model_dir = Path(os.path.expanduser(str(self.raw.get("modelDir", "~/.insightface/models/buffalo_l"))))
        self.required_models = list(self.raw.get("requiredModels", ["det_10g.onnx", "w600k_r50.onnx"]))
        self.preflight = dict(self.raw.get("preflight", {}))
        self.timing = dict(self.raw.get("timing", {}))
        self.distances_m = [float(d) for d in self.raw.get("distancesM", [])]
        self.modes = list(self.raw.get("modes", []))
        self.spoof_section = dict(self.raw.get("spoofSection", {}))
        self.lighting_section = dict(self.raw.get("lightingSection", {}))
        self.prompts = dict(self.raw.get("prompts", {}))
        # Single source of truth from config/face_openvino.json
        self.det_size = int((ov_data or {}).get("detSize", 320))
        self.match_threshold = float((ov_data or {}).get("matchThreshold", 0.45))
        self.ov_cache_folder = str((ov_data or {}).get("cacheFolder", ".local/face/cache"))

    @classmethod
    def load(cls, path=DEFAULT_CONFIG, ov_path=DEFAULT_OV_CONFIG, root=ROOT):
        return cls(_load_jsonc(path), _load_jsonc(ov_path), root=root)

    def prompt(self, lang, key, **kwargs):
        bucket = self.prompts.get(lang) or self.prompts.get(self.default_lang) or self.prompts.get("en") or {}
        tpl = str(bucket.get(key, key))
        try:
            return tpl.format(**kwargs)
        except Exception:                                    # noqa: BLE001
            return tpl


class ReadOnlyGallery:
    """Strictly read-only face embedding gallery (never mutates DB or stores real names)."""

    def __init__(self, entries=None, match_threshold=0.45, source="none"):
        self.match_threshold = float(match_threshold)
        self.source = str(source)
        self._ids = []
        self._matrix = None
        if entries:
            ids = []
            vecs = []
            for anon_id, vec in entries.items():
                arr = np.asarray(vec, dtype=np.float32).reshape(-1)
                norm = float(np.linalg.norm(arr))
                if norm > 0.0:
                    ids.append(str(anon_id))
                    vecs.append(arr / norm)
            if vecs:
                self._ids = ids
                self._matrix = np.stack(vecs, axis=0)

    @property
    def count(self):
        return len(self._ids)

    @classmethod
    def from_friend_db(cls, friend_dir, excluded_tokens=(), match_threshold=0.45):
        db = Path(friend_dir) / "database" / "app.db"
        if not db.is_file():
            return cls({}, match_threshold=match_threshold, source="missing")
        low_excl = [t.lower() for t in excluded_tokens]
        uri = f"file:{db.resolve().as_posix()}?mode=ro"
        entries = {}
        conn = sqlite3.connect(uri, uri=True)
        try:
            cols = [r[1] for r in conn.execute("pragma table_info(person)").fetchall()]
            meta_cols = [c for c in ("first_name", "last_name", "email", "participant_id", "image_path") if c in cols]
            sel = ", ".join(["id", "embedding"] + meta_cols)
            rows = conn.execute(f"select {sel} from person where embedding is not null order by id").fetchall()
            for idx, row in enumerate(rows):
                emb_blob = row[1]
                meta = " ".join(str(x or "") for x in row[2:]).lower()
                if any(tok in meta for tok in low_excl):
                    continue
                if not emb_blob:
                    continue
                emb = np.frombuffer(emb_blob, np.float32).copy()
                if emb.size > 0 and float(np.linalg.norm(emb)) > 0.0:
                    entries[f"enrolled_{idx + 1:04d}"] = emb
        finally:
            conn.close()
        return cls(entries, match_threshold=match_threshold, source="Face_Regonize(read-only)")

    def match(self, embedding):
        """Return (top_id, top_score, margin, matched) against the gallery."""
        if self._matrix is None or embedding is None:
            return None, 0.0, 0.0, False
        vec = np.asarray(embedding, dtype=np.float32).reshape(-1)
        norm = float(np.linalg.norm(vec))
        if norm <= 0.0 or vec.size != self._matrix.shape[1]:
            return None, 0.0, 0.0, False
        scores = self._matrix @ (vec / norm)
        order = np.argsort(scores)[::-1]
        top_idx = int(order[0])
        top_score = float(scores[top_idx])
        second = float(scores[int(order[1])]) if len(order) > 1 else 0.0
        margin = round(top_score - second, 4)
        matched = top_score >= self.match_threshold
        return (self._ids[top_idx] if matched else None), round(top_score, 4), margin, matched


class FrameSource:
    """Abstract camera + UVC/XU + IR source so live, replay, and test fakes share one path."""

    camera_name = "unknown"
    camera_usb_id = ""

    def list_modes(self):
        return []

    def supported_controls(self):
        return set()

    def supports_mode(self, mode_cfg):
        """Check whether this camera supports width/height/fps and required UVC/XU controls."""
        req_ctls = set(str(c).lower() for c in mode_cfg.get("requiresControls", []))
        have_ctls = set(str(c).lower() for c in self.supported_controls())
        missing_ctls = sorted(req_ctls - have_ctls)
        if missing_ctls:
            return False, f"missing_control:{','.join(missing_ctls)}"
        modes = self.list_modes()
        if not modes:
            return True, ""
        want_w = int(mode_cfg.get("width", 0))
        want_h = int(mode_cfg.get("height", 0))
        for m in modes:
            if int(m.width) >= want_w and int(m.height) >= want_h:
                return True, ""
        return False, f"unsupported_resolution:{want_w}x{want_h}"

    def apply_controls(self, controls):
        return {}

    def capture_frames(self, mode_cfg, count=1, timeout_s=10.0):
        return []

    def capture_ir_frame(self):
        return None

    def close(self):
        pass


class ReplayFrameSource(FrameSource):
    """Replays recorded BRIO burst frames from a local folder (offline dry-run)."""

    def __init__(self, replay_dir, camera_name="Logitech BRIO (replay)", camera_usb_id="046d:085e",
                 supported_ctls=None, ir_image_path=None):
        self.replay_dir = Path(replay_dir)
        self.camera_name = str(camera_name)
        self.camera_usb_id = str(camera_usb_id)
        self._supported_ctls = set(supported_ctls if supported_ctls is not None
                                   else ("fov", "backlight", "exposure", "zoom"))
        self._ir_path = self._find_ir_image(ir_image_path)
        self._modes = self._scan_modes()
        self.applied_controls = []

    def _find_ir_image(self, explicit):
        if explicit and Path(explicit).is_file():
            return Path(explicit)
        for cand in (
            self.replay_dir / "ir_brio_lit.png",
            self.replay_dir.parent / "ir_brio_lit.png",
            self.replay_dir.parent / "ir_FHD_IR_Camera.png",
        ):
            if cand.is_file():
                return cand
        return None

    def _scan_modes(self):
        import cam_caps
        found = []
        if not self.replay_dir.is_dir():
            return found
        for sub in sorted(self.replay_dir.iterdir()):
            if not sub.is_dir():
                continue
            m = re.match(r"(\d+)x(\d+)_(\d+)", sub.name)
            if m:
                w, h, fps = int(m.group(1)), int(m.group(2)), float(m.group(3))
                found.append(cam_caps.CameraMode("vcodec", "mjpeg", w, h, fps, w, h, fps))
        if not found:
            found.append(cam_caps.CameraMode("vcodec", "mjpeg", 1920, 1080, 30.0, 1920, 1080, 30.0))
        return found

    def list_modes(self):
        return list(self._modes)

    def supported_controls(self):
        return set(self._supported_ctls)

    def apply_controls(self, controls):
        self.applied_controls.append(dict(controls or {}))
        out = {}
        for k, v in (controls or {}).items():
            ok = str(k).lower() in self._supported_ctls
            out[str(k)] = {"applied": ok, "requested": v, "reason": "" if ok else "unsupported"}
        return out

    def _read_bgr(self, path):
        try:
            import cv2
            img = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is not None:
                return img
        except Exception:                                    # noqa: BLE001
            pass
        from PIL import Image
        arr = np.asarray(Image.open(path).convert("RGB"))
        return arr[:, :, ::-1].copy()

    def capture_frames(self, mode_cfg, count=1, timeout_s=10.0):
        folder_name = str(mode_cfg.get("replayDir", "") or "")
        folder = self.replay_dir / folder_name if folder_name else self.replay_dir
        if not folder.is_dir():
            # Fallback to first available burst folder containing images
            for sub in sorted(self.replay_dir.iterdir()):
                if sub.is_dir() and any(p.suffix.lower() in IMAGE_EXTS for p in sub.iterdir()):
                    folder = sub
                    break
        files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS) if folder.is_dir() else []
        out = []
        for p in files[:max(1, int(count))]:
            img = self._read_bgr(p)
            if img is not None:
                out.append(img)
        return out

    def capture_ir_frame(self):
        if self._ir_path is None or not self._ir_path.is_file():
            return None
        from PIL import Image
        return np.asarray(Image.open(self._ir_path).convert("L"))


class LiveCameraSource(FrameSource):
    """Real DirectShow camera via CamCaps + UvcControls + ffmpeg burst capture + WinRT IR."""

    def __init__(self, device, caps=None, uvc=None, ir_reader=None):
        import cam_caps
        import cam_uvc
        import cam_ir
        self.device = device
        self.camera_name = getattr(device, "name", str(device))
        self.camera_usb_id = getattr(device, "usb_id", "")
        self._caps = caps or cam_caps.CamCaps()
        self._uvc = uvc or cam_uvc.UvcControls()
        self._ir = ir_reader or cam_ir.IrCameraReader()
        self._modes = list(getattr(device, "modes", []) or [])
        self._supported_ctls = None

    def list_modes(self):
        if not self._modes:
            try:
                probed = self._caps.probe(self.camera_name, usb_id=self.camera_usb_id)
                self._modes = list(probed.modes or [])
            except Exception:                                # noqa: BLE001
                self._modes = []
        return list(self._modes)

    def supported_controls(self):
        if self._supported_ctls is None:
            try:
                self._supported_ctls = set(self._uvc.probe_supported(self.device))
            except Exception:                                # noqa: BLE001
                self._supported_ctls = set()
        return set(self._supported_ctls)

    def apply_controls(self, controls):
        if not controls:
            return {}
        try:
            raw = self._uvc.apply(self.device, controls)
            return {
                k: {
                    "applied": bool(getattr(v, "applied", False)),
                    "requested": getattr(v, "requested", None),
                    "reason": str(getattr(v, "reason", "")),
                }
                for k, v in (raw or {}).items()
            }
        except Exception as exc:                             # noqa: BLE001
            return {"_error": {"applied": False, "reason": type(exc).__name__}}

    def _pick_mode_args(self, mode_cfg):
        import cam_caps
        want_w = int(mode_cfg.get("width", 1920))
        want_h = int(mode_cfg.get("height", 1080))
        want_fps = float(mode_cfg.get("fps", 30))
        want_codec = str(mode_cfg.get("codec", "mjpeg")).lower()
        modes = self.list_modes()
        exact = [m for m in modes if int(m.width) == want_w and int(m.height) == want_h]
        chosen = None
        for m in exact:
            if str(getattr(m, "codec", "")).lower() == want_codec:
                chosen = m
                break
        if chosen is None and exact:
            chosen = exact[0]
        if chosen is None and modes:
            chosen = max(modes, key=lambda m: (int(m.width) * int(m.height), float(m.max_fps)))
        if chosen is None:
            return []
        fps = chosen.choose_fps(want_fps, prefer_max_fps=False)
        return self._caps.profiles.build_input_args(chosen, fps)

    def capture_frames(self, mode_cfg, count=1, timeout_s=10.0):
        """Capture N frames cleanly via ffmpeg DirectShow into memory (CREATE_NO_WINDOW)."""
        import cv2
        import tempfile
        n = max(1, int(count))
        mode_args = self._pick_mode_args(mode_cfg)
        with tempfile.TemporaryDirectory(prefix="mice_camlab_") as tmp:
            pattern = str(Path(tmp) / "f%02d.jpg")
            cmd = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "dshow", *mode_args,
                "-i", f"video={self.camera_name}",
                "-frames:v", str(n), "-q:v", "2", pattern,
            ]
            try:
                subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    timeout=float(timeout_s),
                    creationflags=_NO_WIN,
                )
            except Exception:                                # noqa: BLE001
                return []
            frames = []
            for p in sorted(Path(tmp).glob("f*.jpg")):
                img = cv2.imdecode(np.fromfile(str(p), dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    frames.append(img)
            return frames

    def capture_ir_frame(self):
        try:
            if not self._ir.available():
                return None
            sources = self._ir.list_sources()
            if not sources:
                return None
            chosen = None
            low_cam = self.camera_name.lower()
            for s in sources:
                if low_cam and low_cam.split()[0] in str(s.display_name).lower():
                    chosen = s
                    break
            chosen = chosen or sources[0]
            if not self._ir.open(source=chosen):
                return None
            try:
                return self._ir.grab_lit(frames=6, timeout_s=2.0)
            finally:
                self._ir.close()
        except Exception:                                    # noqa: BLE001
            return None

    def close(self):
        try:
            self._ir.close()
        except Exception:                                    # noqa: BLE001
            pass


class PreflightChecker:
    """Checks camera, packages, models, and read-only gallery; plain Thai/English fixes."""

    def __init__(self, config, lang="th", auto_fix=False, importer=None, device_lister=None):
        self.config = config
        self.lang = lang
        self.auto_fix = bool(auto_fix)
        self._importer = importer or importlib.import_module
        self._device_lister = device_lister or self._default_list_devices

    @staticmethod
    def _default_list_devices():
        import cam_caps
        try:
            res = subprocess.run(
                ["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=8.0, creationflags=_NO_WIN,
            )
            text = (res.stdout or "") + "\n" + (res.stderr or "")
            return cam_caps.DShowParser.parse_devices(text)
        except Exception:                                    # noqa: BLE001
            return []

    def _try_import(self, mod_name):
        try:
            self._importer(mod_name)
            return True
        except Exception:                                    # noqa: BLE001
            return False

    def _auto_pip_install(self, pkg_name):
        try:
            res = subprocess.run(
                [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", pkg_name],
                capture_output=True, text=True, timeout=180.0, creationflags=_NO_WIN,
            )
            return res.returncode == 0
        except Exception:                                    # noqa: BLE001
            return False

    @staticmethod
    def _dev_fields(d):
        if isinstance(d, dict):
            return str(d.get("name", "")), str(d.get("usb_id", ""))
        return str(getattr(d, "name", "")), str(getattr(d, "usb_id", ""))

    def _pick_camera(self, devices):
        physical = []
        for d in devices:
            name, usb_id = self._dev_fields(d)
            low = name.lower()
            if not name or any(tok in low for tok in self.config.virtual_tokens):
                continue
            physical.append({"name": name, "usb_id": usb_id})
        for pref in self.config.preferred_cameras:
            p_low = pref.lower()
            for d in physical:
                if p_low in d["name"].lower():
                    return d, True
        return (physical[0], False) if physical else (None, False)

    def run(self, replay_dir=None):
        report = PreflightReport()
        # 1. Camera check
        if replay_dir:
            p = Path(replay_dir)
            if p.is_dir():
                report.camera_name = "Logitech BRIO (replay)"
                report.camera_usb_id = "046d:085e"
                report.items.append(PreflightItem("camera", "ok", f"Replay folder: {p.name}"))
            else:
                fix = f"ตรวจโฟลเดอร์ภาพ: {p}" if self.lang == "th" else f"Check replay folder: {p}"
                report.items.append(PreflightItem("camera", "fail", f"Missing replay dir: {p}", fix))
        else:
            devices = self._device_lister()
            picked, is_preferred = self._pick_camera(devices)
            if picked is None:
                fix = ("เสียบกล้อง Logitech BRIO หรือกล้อง USB แล้วลองใหม่"
                       if self.lang == "th" else "Plug in Logitech BRIO or a USB camera and retry")
                report.items.append(PreflightItem("camera", "fail", "No physical camera found", fix))
            elif is_preferred:
                report.camera_name = picked["name"]
                report.camera_usb_id = picked.get("usb_id", "")
                report.items.append(PreflightItem("camera", "ok", f"{picked['name']} ({report.camera_usb_id})"))
            else:
                report.camera_name = picked["name"]
                report.camera_usb_id = picked.get("usb_id", "")
                fix = ("เสียบ Logitech BRIO หากต้องการทดสอบ 4K/FOV (ตอนนี้ใช้กล้องเครื่องแทนได้)"
                       if self.lang == "th" else "Plug in Logitech BRIO for 4K/FOV tests (fallback camera active)")
                report.items.append(PreflightItem("camera", "warn", f"Using {picked['name']} (BRIO not attached)", fix))

        # 2. Packages check (core + optional; auto-wire Face_Regonize site-packages if insightface missing)
        if not self._try_import("insightface"):
            _probe_friend_site_packages(self.config.friend_dir)

        for entry in self.config.preflight.get("coreImports", []):
            mod = entry["module"]
            label = entry.get("labelTh" if self.lang == "th" else "labelEn", mod)
            ok = self._try_import(mod)
            if not ok and self.auto_fix and entry.get("pip"):
                if self._auto_pip_install(entry["pip"]):
                    ok = self._try_import(mod)
            if ok:
                report.items.append(PreflightItem(f"pkg:{mod}", "ok", label))
            else:
                pip_name = entry.get("pip", mod)
                fix = (f"รัน: pip install {pip_name}" if self.lang == "th" else f"Run: pip install {pip_name}")
                report.items.append(PreflightItem(f"pkg:{mod}", "fail", f"{label} ({mod})", fix))

        for entry in self.config.preflight.get("optionalImports", []):
            mod = entry["module"]
            label = entry.get("labelTh" if self.lang == "th" else "labelEn", mod)
            ok = self._try_import(mod)
            if not ok and self.auto_fix and entry.get("pip"):
                if self._auto_pip_install(entry["pip"]):
                    ok = self._try_import(mod)
            if ok:
                report.items.append(PreflightItem(f"opt:{mod}", "ok", label))
            else:
                pip_name = entry.get("pip", mod)
                fix = (f"ติดตั้งเสริม: pip install {pip_name} (ข้ามฟีเจอร์นี้ได้)"
                       if self.lang == "th" else f"Optional install: pip install {pip_name} (skipped cleanly)")
                report.items.append(PreflightItem(f"opt:{mod}", "warn", f"{label} ({mod})", fix))

        # 3. Models check
        missing_models = [m for m in self.config.required_models if not (self.config.model_dir / m).is_file()]
        if not missing_models:
            report.items.append(PreflightItem("models", "ok", f"buffalo_l ({len(self.config.required_models)} onnx)"))
        else:
            fix = ("รัน Face_Regonize หรือ python tools/cam_lab.py --warm-models เพื่อดาวน์โหลด buffalo_l"
                   if self.lang == "th" else "Run python tools/cam_lab.py --warm-models to download buffalo_l")
            report.items.append(PreflightItem("models", "warn", f"Missing: {', '.join(missing_models)}", fix))

        # 4. Read-only Face_Regonize gallery check
        try:
            gal = ReadOnlyGallery.from_friend_db(
                self.config.friend_dir, self.config.excluded_tokens, self.config.match_threshold
            )
            report.gallery_count = gal.count
            if gal.count > 0:
                report.items.append(PreflightItem("gallery", "ok", f"{gal.count} enrolled ({gal.source})"))
            else:
                fix = ("ไม่พบฐานข้อมูล Face_Regonize (ยังทดสอบตรวจจับใบหน้าและคนนอกระบบได้)"
                       if self.lang == "th" else "Face_Regonize gallery not found (unregistered detection still works)")
                report.items.append(PreflightItem("gallery", "warn", "0 enrolled faces", fix))
        except Exception as exc:                             # noqa: BLE001
            fix = ("ปิดโปรแกรมที่ล็อกฐานข้อมูล Face_Regonize แล้วลองใหม่"
                   if self.lang == "th" else f"Check Face_Regonize DB ({type(exc).__name__})")
            report.items.append(PreflightItem("gallery", "warn", f"Gallery unreadable ({type(exc).__name__})", fix))

        # 5. IR camera status (informational)
        try:
            import cam_ir
            reader = cam_ir.IrCameraReader()
            report.ir_available = bool(reader.available() and (replay_dir or reader.list_sources()))
        except Exception:                                    # noqa: BLE001
            report.ir_available = False
        return report


class FaceEvaluator:
    """Detects (full-frame or tiled ROI) + embeds + matches against ReadOnlyGallery."""

    def __init__(self, detector, gallery, runtime="unknown"):
        self.detector = detector
        self.gallery = gallery
        self.runtime = str(runtime)

    @classmethod
    def build_real(cls, config, gallery):
        import cam_range_sim
        ov_cfg = cam_range_sim.SimConfig(
            {
                "faceWidthM": 0.15,
                "cameras": [{"name": "lab", "width": 1920, "height": 1080, "hFovDeg": 78.0}],
                "detSizes": [config.det_size],
                "tilingModes": [{"name": "off", "cols": 1, "rows": 1, "overlap": 0.0}],
                "distancesM": [1.0],
                "verdictSearchPaths": config.verdict_search_paths,
            },
            {
                "detSize": config.det_size,
                "matchThreshold": config.match_threshold,
                "cacheFolder": config.ov_cache_folder,
            },
        )
        det = cam_range_sim.OvFaceDetector(config.det_size, ov_cfg, friend_dir=config.friend_dir)
        return cls(det, gallery, runtime=det.runtime)

    def detect_frame(self, frame, tiling=None):
        """Run detector on full frame or overlapping ROI tiles and merge duplicates."""
        import cam_range_sim
        tiling = tiling or {"cols": 1, "rows": 1, "overlap": 0.0}
        cols = int(tiling.get("cols", 1))
        rows = int(tiling.get("rows", 1))
        overlap = float(tiling.get("overlap", 0.0))
        if cols <= 1 and rows <= 1:
            return list(self.detector.detect_and_embed(frame))
        h, w = frame.shape[:2]
        spec = cam_range_sim.TilingSpec(str(tiling.get("name", "roi")), cols, rows, overlap)
        tiles = cam_range_sim.TileGrid.tiles(w, h, spec)
        merged = []
        for x1, y1, x2, y2 in tiles:
            crop = frame[y1:y2, x1:x2]
            for d in self.detector.detect_and_embed(crop):
                bx1, by1, bx2, by2 = d.bbox
                shifted = (bx1 + x1, by1 + y1, bx2 + x1, by2 + y1)
                merged.append(cam_range_sim.DetectedFace(shifted, d.score, d.embedding))
        return cam_range_sim.TileGrid.merge_detections(merged, iou_threshold=0.45)

    def detect_boxes_only(self, frame):
        """Adapter signature compatible with main_python/cam_liveness.LivenessChecker."""
        return [d.bbox for d in self.detector.detect_and_embed(frame)]

    def evaluate_burst(self, frames, tiling=None):
        """Evaluate a burst of frames and summarize largest-face px, match, score, margin, latency."""
        latencies = []
        face_px_list = []
        detected_frames = 0
        best_match = None
        best_score = 0.0
        best_margin = 0.0
        best_matched = False
        best_box = None
        for frame in frames:
            t0 = time.perf_counter()
            faces = self.detect_frame(frame, tiling=tiling)
            latencies.append((time.perf_counter() - t0) * 1000.0)
            if not faces:
                continue
            detected_frames += 1
            # Pick the largest face (closest primary test subject)
            primary = max(faces, key=lambda f: max(0.0, f.bbox[2] - f.bbox[0]))
            fw = max(0.0, float(primary.bbox[2] - primary.bbox[0]))
            face_px_list.append(fw)
            top_id, score, margin, matched = self.gallery.match(primary.embedding)
            if score >= best_score or best_box is None:
                best_match = top_id
                best_score = score
                best_margin = margin
                best_matched = matched
                best_box = tuple(round(float(v), 1) for v in primary.bbox)
        return {
            "frames": len(frames),
            "detected_frames": detected_frames,
            "detected": detected_frames > 0,
            "face_px": round(float(np.median(face_px_list)), 1) if face_px_list else 0.0,
            "top_match": best_match,
            "top_score": round(float(best_score), 4),
            "margin": round(float(best_margin), 4),
            "matched": bool(best_matched),
            "bbox": list(best_box) if best_box else None,
            "latency_ms_p50": _percentile(latencies, 50),
            "latency_ms_p95": _percentile(latencies, 95),
            "latency_ms_mean": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        }


class SessionStore:
    """Atomic JSON checkpoint store so a lab session can stop and resume safely."""

    def __init__(self, out_dir, session_name):
        self.session_dir = Path(out_dir) / _safe_session_name(session_name)
        self.results_path = self.session_dir / "results.json"
        self.data = {
            "schemaVersion": 1,
            "session": _safe_session_name(session_name),
            "startedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "camera": {},
            "runtime": "unknown",
            "detSize": 320,
            "matchThreshold": 0.45,
            "preflight": {},
            "persons": [],
            "completedSteps": [],
            "distanceRows": [],
            "spoofRows": [],
            "lightingRows": [],
        }

    def load_if_exists(self):
        if not self.results_path.is_file():
            return False
        loaded = json.loads(self.results_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            self.data.update(loaded)
            return True
        return False

    def is_done(self, step_key):
        return step_key in self.data.get("completedSteps", [])

    def mark_done(self, step_key):
        steps = self.data.setdefault("completedSteps", [])
        if step_key not in steps:
            steps.append(step_key)

    def save(self):
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.data["updatedAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
        tmp = self.results_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        tmp.replace(self.results_path)
        return self.results_path


class LabReporter:
    """Writes anonymized summary.md tables and range_chart.png under .local/cam_lab/<session>/."""

    @staticmethod
    def write_markdown(store):
        d = store.data
        lines = [
            f"# Camera Lab Results — {d.get('session', '')}",
            "",
            f"- Started: {d.get('startedAt', '')} | Updated: {d.get('updatedAt', '')}",
            f"- Camera: {d.get('camera', {}).get('name', 'unknown')} ({d.get('camera', {}).get('usb_id', '')})",
            f"- Runtime: `{d.get('runtime', 'unknown')}` | detSize: `{d.get('detSize')}` | matchThreshold: `{d.get('matchThreshold')}`",
            f"- Note: real names and raw photos are never saved here (people labeled Person A/B/...).",
            "",
            "## 1. Distance & Mode Sweep",
            "",
            "| Person | Enrolled | Distance (m) | Mode | Status | Face px | Detected | Top Match | Score | Margin | p50 ms | p95 ms |",
            "|---|---|---:|---|---|---:|---|---|---:|---:|---:|---:|",
        ]
        for row in d.get("distanceRows", []):
            status = f"skip ({row.get('reason', '')})" if row.get("skipped") else "ok"
            lines.append(
                f"| {row.get('person')} | {'yes' if row.get('registered') else 'no'} "
                f"| {row.get('distance_m')} | {row.get('mode_id')} | {status} "
                f"| {row.get('face_px', 0.0)} | {'yes' if row.get('detected') else 'no'} "
                f"| {row.get('top_match') or '-'} | {row.get('top_score', 0.0)} "
                f"| {row.get('margin', 0.0)} | {row.get('latency_ms_p50', 0.0)} | {row.get('latency_ms_p95', 0.0)} |"
            )

        lines += [
            "",
            "## 2. Anti-Spoof (Liveness + IR)",
            "",
            "| Scenario | Expected | Status | Face px | IR | State | Score | Reason | p50 ms |",
            "|---|---|---|---:|---|---|---:|---|---:|",
        ]
        for row in d.get("spoofRows", []):
            status = f"skip ({row.get('reason', '')})" if row.get("skipped") else "ok"
            lines.append(
                f"| {row.get('scenario')} | {row.get('expected')} | {status} "
                f"| {row.get('face_px', 0.0)} | {'yes' if row.get('ir_present') else 'no'} "
                f"| {row.get('liveness_state', 'unknown')} | {row.get('liveness_score', 0.0)} "
                f"| {row.get('liveness_reason', '')} | {row.get('latency_ms_p50', 0.0)} |"
            )

        lines += [
            "",
            "## 3. Lighting & UVC Controls (2 m)",
            "",
            "| Lighting | Variant | Status | Face px | Detected | Score | Margin | p50 ms |",
            "|---|---|---|---:|---|---:|---:|---:|",
        ]
        for row in d.get("lightingRows", []):
            status = f"skip ({row.get('reason', '')})" if row.get("skipped") else "ok"
            lines.append(
                f"| {row.get('scenario')} | {row.get('variant')} | {status} "
                f"| {row.get('face_px', 0.0)} | {'yes' if row.get('detected') else 'no'} "
                f"| {row.get('top_score', 0.0)} | {row.get('margin', 0.0)} | {row.get('latency_ms_p50', 0.0)} |"
            )

        out = store.session_dir / "summary.md"
        store.session_dir.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        return out

    @staticmethod
    def write_chart(store):
        rows = [r for r in store.data.get("distanceRows", []) if not r.get("skipped")]
        if not rows:
            return None
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except Exception:                                    # noqa: BLE001
            return None
        by_mode = {}
        for r in rows:
            mid = str(r.get("mode_id", "mode"))
            dist = float(r.get("distance_m", 0.0))
            by_mode.setdefault(mid, {}).setdefault(dist, []).append(r)
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
        for mid, dist_map in sorted(by_mode.items()):
            xs = sorted(dist_map.keys())
            pxs = [float(np.mean([r.get("face_px", 0.0) for r in dist_map[x]])) for x in xs]
            scores = [float(np.mean([r.get("top_score", 0.0) for r in dist_map[x]])) for x in xs]
            ax1.plot(xs, pxs, marker="o", label=mid)
            ax2.plot(xs, scores, marker="s", label=mid)
        ax1.set_title("Face width (px) vs Distance")
        ax1.set_xlabel("Distance (m)")
        ax1.set_ylabel("Face width (px)")
        ax1.grid(True, alpha=0.3)
        ax1.legend(fontsize=8)
        ax2.set_title("Top Match Score vs Distance")
        ax2.set_xlabel("Distance (m)")
        ax2.set_ylabel("Cosine score")
        ax2.axhline(float(store.data.get("matchThreshold", 0.45)), color="red", linestyle="--", linewidth=1)
        ax2.grid(True, alpha=0.3)
        ax2.legend(fontsize=8)
        fig.suptitle(f"MICE Camera Lab: {store.data.get('session', '')}")
        fig.tight_layout()
        out = store.session_dir / "range_chart.png"
        store.session_dir.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=130)
        plt.close(fig)
        return out


class CamLabRunner:
    """End-to-end guided camera lab session orchestrator."""

    def __init__(self, config, frame_source, evaluator, liveness_checker=None,
                 lang="th", input_fn=None, print_fn=None, auto_mode=False,
                 live_auto=False, preflight_report=None):
        self.config = config
        self.source = frame_source
        self.evaluator = evaluator
        self.liveness = liveness_checker or self._build_liveness(evaluator)
        self.lang = lang
        self._input = input_fn if input_fn is not None else input
        self._print = print_fn if print_fn is not None else print
        self.auto_mode = bool(auto_mode)
        self.live_auto = bool(live_auto)
        self.preflight_report = preflight_report

    @staticmethod
    def _build_liveness(evaluator):
        import cam_liveness
        raw = _load_jsonc(DEFAULT_LIVENESS_CONFIG)
        raw = dict(raw or {})
        raw["defaultMode"] = "always"
        cfg = cam_liveness.LivenessConfig.from_dict(raw)
        return cam_liveness.LivenessChecker(detector=evaluator.detect_boxes_only, config=cfg)

    def _say(self, key, **kwargs):
        self._print(self.config.prompt(self.lang, key, **kwargs))

    def _ask(self, prompt_text, default=""):
        if self.auto_mode or self.live_auto:
            return default
        try:
            ans = self._input(prompt_text)
            return ans.strip()
        except EOFError:
            return default

    def _wait_for_face(self, capture_mode, timeout_s):
        deadline = time.monotonic() + float(timeout_s)
        poll_s = float(self.config.timing.get("pollIntervalSec", 0.4))
        cap_to = float(self.config.timing.get("captureTimeoutSec", 10.0))
        while True:
            frames = self.source.capture_frames(capture_mode, count=1, timeout_s=cap_to)
            if frames:
                faces = self.evaluator.detect_frame(frames[0])
                if faces:
                    return True, frames[0]
            if time.monotonic() >= deadline:
                return False, None
            time.sleep(min(poll_s, max(0.0, deadline - time.monotonic())))

    def _collect_persons(self, store):
        if store.data.get("persons"):
            return list(store.data["persons"])
        if self.auto_mode or self.live_auto:
            persons = [{"label": _person_label(0), "registered": True}]
            store.data["persons"] = persons
            store.save()
            return persons
        persons = []
        idx = 0
        while True:
            label = _person_label(idx)
            if idx > 0:
                more = self._ask(self.config.prompt(self.lang, "askPersonAdd", label=label), default="n").lower()
                if more in ("n", "no", "q"):
                    break
            reg_ans = self._ask(self.config.prompt(self.lang, "askPersonRegistered", label=label), default="y").lower()
            persons.append({"label": label, "registered": reg_ans in ("", "y", "yes", "1")})
            idx += 1
        store.data["persons"] = persons
        store.save()
        return persons

    def run(self, session_name=None, resume=False, distances_override=None):
        self._say("banner")
        default_name = _safe_session_name(session_name) if session_name else time.strftime("lab_%Y%m%d_%H%M%S")
        if not session_name and not (self.auto_mode or self.live_auto):
            entered = self._ask(self.config.prompt(self.lang, "askSession", default=default_name), default=default_name)
            session_name = _safe_session_name(entered or default_name)
        else:
            session_name = default_name

        store = SessionStore(self.config.output_dir, session_name)
        if resume and store.load_if_exists():
            self._say("resumed", session=store.data["session"], done=len(store.data.get("completedSteps", [])))

        store.data["camera"] = {
            "name": self.source.camera_name,
            "usb_id": self.source.camera_usb_id,
            "supported_controls": sorted(self.source.supported_controls()),
        }
        store.data["runtime"] = self.evaluator.runtime
        store.data["detSize"] = self.config.det_size
        store.data["matchThreshold"] = self.config.match_threshold
        if self.preflight_report is not None:
            store.data["preflight"] = self.preflight_report.to_dict()
        store.save()

        distances = list(distances_override) if distances_override is not None else list(self.config.distances_m)
        wait_to = float(
            self.config.timing.get("liveAutoTimeoutSec", 2.0)
            if self.live_auto
            else self.config.timing.get("waitFaceTimeoutSec", 15.0)
        )
        n_frames = int(
            self.config.timing.get("replayFramesPerMode", 2)
            if self.auto_mode
            else self.config.timing.get("framesPerMode", 3)
        )
        cap_to = float(self.config.timing.get("captureTimeoutSec", 10.0))

        stopped = False
        try:
            persons = self._collect_persons(store)
            # Section 1: Distance x Mode sweep
            for person in persons:
                p_label = person["label"]
                p_reg = bool(person.get("registered", False))
                for dist in distances:
                    step_key = f"dist:{p_label}:{dist}"
                    if store.is_done(step_key):
                        continue
                    ans = self._ask(self.config.prompt(self.lang, "standAt", distance=dist), default="").lower()
                    if ans == "q":
                        stopped = True
                        break
                    if ans == "s":
                        for m in self.config.modes:
                            store.data["distanceRows"].append({
                                "person": p_label, "registered": p_reg, "distance_m": dist,
                                "mode_id": m["id"], "skipped": True, "reason": "user_skip",
                            })
                        store.mark_done(step_key)
                        store.save()
                        continue

                    self._say("waitingFace", timeout=int(wait_to))
                    base_mode = self.config.modes[0] if self.config.modes else {"width": 1920, "height": 1080, "fps": 30}
                    found, _ = self._wait_for_face(base_mode, wait_to)
                    if not found:
                        self._say("noFaceTimeout", distance=dist)
                        for m in self.config.modes:
                            store.data["distanceRows"].append({
                                "person": p_label, "registered": p_reg, "distance_m": dist,
                                "mode_id": m["id"], "skipped": True, "reason": "no_face_timeout",
                            })
                        store.mark_done(step_key)
                        store.save()
                        continue

                    for m in self.config.modes:
                        ok_mode, why = self.source.supports_mode(m)
                        mode_label = m.get("labelTh" if self.lang == "th" else "labelEn", m["id"])
                        if not ok_mode:
                            self._say("modeSkipped", mode=mode_label, reason=why)
                            store.data["distanceRows"].append({
                                "person": p_label, "registered": p_reg, "distance_m": dist,
                                "mode_id": m["id"], "skipped": True, "reason": why,
                            })
                            continue
                        self._say("modeRunning", mode=mode_label)
                        uvc_res = self.source.apply_controls(m.get("uvc") or {})
                        frames = self.source.capture_frames(m, count=n_frames, timeout_s=cap_to)
                        if not frames:
                            store.data["distanceRows"].append({
                                "person": p_label, "registered": p_reg, "distance_m": dist,
                                "mode_id": m["id"], "skipped": True, "reason": "capture_failed",
                            })
                            continue
                        ev = self.evaluator.evaluate_burst(frames, tiling=m.get("tiling"))
                        row = {
                            "person": p_label,
                            "registered": p_reg,
                            "distance_m": dist,
                            "mode_id": m["id"],
                            "skipped": False,
                            "uvc": uvc_res,
                        }
                        row.update(ev)
                        store.data["distanceRows"].append(row)
                    store.mark_done(step_key)
                    store.save()
                    self._say("moveNext")
                if stopped:
                    break

            # Section 2: Anti-spoof (liveness + IR)
            if not stopped:
                self._say("spoofHeader")
                spoof_cap = self.config.spoof_section.get("captureMode", {"width": 1920, "height": 1080, "fps": 30})
                for sc in self.config.spoof_section.get("scenarios", []):
                    step_key = f"spoof:{sc['id']}"
                    if store.is_done(step_key):
                        continue
                    p_txt = sc.get("promptTh" if self.lang == "th" else "promptEn", sc["id"])
                    ans = self._ask(p_txt + " ", default="").lower()
                    if ans == "q":
                        stopped = True
                        break
                    if ans == "s":
                        store.data["spoofRows"].append({
                            "scenario": sc["id"], "expected": sc.get("expected", ""),
                            "skipped": True, "reason": "user_skip",
                        })
                        store.mark_done(step_key)
                        store.save()
                        continue
                    found, rgb_frame = self._wait_for_face(spoof_cap, wait_to)
                    if not found or rgb_frame is None:
                        store.data["spoofRows"].append({
                            "scenario": sc["id"], "expected": sc.get("expected", ""),
                            "skipped": True, "reason": "no_face_timeout",
                        })
                        store.mark_done(step_key)
                        store.save()
                        continue
                    t0 = time.perf_counter()
                    ev = self.evaluator.evaluate_burst([rgb_frame])
                    ir_frame = self.source.capture_ir_frame()
                    live_res = self.liveness.check(
                        rgb_frame,
                        ev.get("bbox"),
                        ir_frame=ir_frame,
                        camera_key=self.source.camera_name,
                        task="lab_spoof",
                    )
                    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    store.data["spoofRows"].append({
                        "scenario": sc["id"],
                        "expected": sc.get("expected", ""),
                        "skipped": False,
                        "detected": ev["detected"],
                        "face_px": ev["face_px"],
                        "ir_present": ir_frame is not None,
                        "liveness_state": live_res.state,
                        "liveness_score": round(float(live_res.score), 4),
                        "liveness_reason": live_res.reason,
                        "latency_ms_p50": dt_ms,
                    })
                    store.mark_done(step_key)
                    store.save()

            # Section 3: Lighting & UVC controls (2 m)
            if not stopped:
                self._say("lightingHeader")
                light_cap = self.config.lighting_section.get("captureMode", {"width": 1920, "height": 1080, "fps": 30})
                variants = self.config.lighting_section.get("uvcVariants", [])
                for sc in self.config.lighting_section.get("scenarios", []):
                    step_key = f"lighting:{sc['id']}"
                    if store.is_done(step_key):
                        continue
                    p_txt = sc.get("promptTh" if self.lang == "th" else "promptEn", sc["id"])
                    ans = self._ask(p_txt + " ", default="").lower()
                    if ans == "q":
                        stopped = True
                        break
                    if ans == "s":
                        store.data["lightingRows"].append({
                            "scenario": sc["id"], "variant": "-", "skipped": True, "reason": "user_skip",
                        })
                        store.mark_done(step_key)
                        store.save()
                        continue
                    found, _ = self._wait_for_face(light_cap, wait_to)
                    if not found:
                        store.data["lightingRows"].append({
                            "scenario": sc["id"], "variant": "-", "skipped": True, "reason": "no_face_timeout",
                        })
                        store.mark_done(step_key)
                        store.save()
                        continue
                    have_ctls = set(str(c).lower() for c in self.source.supported_controls())
                    for var in variants:
                        req_ctls = set(str(c).lower() for c in var.get("requiresControls", []))
                        missing = sorted(req_ctls - have_ctls)
                        if missing:
                            store.data["lightingRows"].append({
                                "scenario": sc["id"], "variant": var["id"],
                                "skipped": True, "reason": f"missing_control:{','.join(missing)}",
                            })
                            continue
                        uvc_res = self.source.apply_controls(var.get("controls") or {})
                        frames = self.source.capture_frames(light_cap, count=1, timeout_s=cap_to)
                        if not frames:
                            store.data["lightingRows"].append({
                                "scenario": sc["id"], "variant": var["id"],
                                "skipped": True, "reason": "capture_failed",
                            })
                            continue
                        ev = self.evaluator.evaluate_burst(frames)
                        row = {
                            "scenario": sc["id"], "variant": var["id"],
                            "skipped": False, "uvc": uvc_res,
                        }
                        row.update(ev)
                        store.data["lightingRows"].append(row)
                    store.mark_done(step_key)
                    store.save()
        except KeyboardInterrupt:
            stopped = True
            store.save()

        json_path = store.save()
        md_path = LabReporter.write_markdown(store)
        chart_path = LabReporter.write_chart(store)
        if stopped:
            self._say("stoppedSafe", session=store.data["session"])
        self._say("savedSummary", dir=str(store.session_dir))
        return {
            "session": store.data["session"],
            "stopped": stopped,
            "json": str(json_path),
            "markdown": str(md_path),
            "chart": str(chart_path) if chart_path else None,
            "distance_rows": len(store.data.get("distanceRows", [])),
            "spoof_rows": len(store.data.get("spoofRows", [])),
            "lighting_rows": len(store.data.get("lightingRows", [])),
        }


def _print_preflight(config, lang, report, print_fn=print):
    print_fn(config.prompt(lang, "preflightHeader"))
    for item in report.items:
        if item.status == "ok":
            print_fn("  " + config.prompt(lang, "preflightOk", item=item.detail))
        elif item.status == "warn":
            print_fn("  " + config.prompt(lang, "preflightWarn", item=item.detail, fix=item.fix))
        else:
            print_fn("  " + config.prompt(lang, "preflightFail", item=item.detail, fix=item.fix))


def main(argv=None):
    ap = argparse.ArgumentParser(description="MICE guided camera lab runner")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--lang", choices=("th", "en"), default=None)
    ap.add_argument("--session", default=None, help="Session name under .local/cam_lab/")
    ap.add_argument("--resume", default=None, help="Resume an existing session name")
    ap.add_argument("--replay", default=None, help="Offline dry-run using recorded burst folder")
    ap.add_argument("--auto", action="store_true", help="Auto-answer prompts (used with --replay)")
    ap.add_argument("--live-auto", action="store_true", help="Live camera desk run without prompts")
    ap.add_argument("--distances", default=None, help="Comma-separated distances override, e.g. 1,2,4")
    ap.add_argument("--preflight-only", action="store_true", help="Run pre-flight checks and exit")
    ap.add_argument("--warm-models", action="store_true", help="Pre-load and warm OpenVINO/InsightFace models")
    ap.add_argument("--auto-fix", action="store_true", help="Auto-install missing pip packages during preflight")
    args = ap.parse_args(argv)

    try:
        cfg = LabConfig.load(args.config)
        lang = args.lang or cfg.default_lang
        pf = PreflightChecker(cfg, lang=lang, auto_fix=args.auto_fix).run(replay_dir=args.replay)
        _print_preflight(cfg, lang, pf)
        if args.preflight_only and not args.warm_models:
            return 0 if pf.ready else 1
        if not pf.ready:
            return 1

        gallery = ReadOnlyGallery.from_friend_db(cfg.friend_dir, cfg.excluded_tokens, cfg.match_threshold)
        evaluator = FaceEvaluator.build_real(cfg, gallery)
        if args.warm_models:
            dummy = np.zeros((320, 320, 3), dtype=np.uint8)
            evaluator.detect_frame(dummy)
            print(f"[warm] detector ready ({evaluator.runtime}, detSize={cfg.det_size}, gallery={gallery.count})")
            if args.preflight_only:
                return 0

        if args.replay:
            source = ReplayFrameSource(args.replay)
        else:
            import cam_caps
            dev = cam_caps.CamCaps().probe(pf.camera_name, usb_id=pf.camera_usb_id)
            source = LiveCameraSource(dev)

        dist_override = None
        if args.distances:
            dist_override = [float(x.strip()) for x in args.distances.split(",") if x.strip()]

        try:
            runner = CamLabRunner(
                cfg,
                source,
                evaluator,
                lang=lang,
                auto_mode=args.auto or bool(args.replay),
                live_auto=args.live_auto,
                preflight_report=pf,
            )
            sess = args.resume or args.session
            runner.run(session_name=sess, resume=bool(args.resume), distances_override=dist_override)
        finally:
            source.close()
        return 0
    except Exception as exc:                                 # noqa: BLE001
        msg = (
            f"เกิดข้อผิดพลาดระหว่างรันชุดทดสอบ ({type(exc).__name__}: {exc})\n"
            f"วิธีแก้: รัน python tools/cam_lab.py --preflight-only --auto-fix เพื่อตรวจสอบความพร้อม"
            if (args.lang or "th") == "th"
            else f"Lab runner stopped ({type(exc).__name__}: {exc}). Run --preflight-only --auto-fix."
        )
        print(msg)
        return 1


if __name__ == "__main__":
    sys.exit(main())
