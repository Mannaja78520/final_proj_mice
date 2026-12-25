"""Capability-driven PC camera probing and mode selection.

Parses ``ffmpeg -list_options`` DirectShow output once per camera (cached by
device name + USB id) and maps camera capabilities to capture modes and
optional BRIO-style features using ``config/camera_profiles.json``.

Nothing camera-mode-specific is hardcoded here: jobs, target fps, codec
preference, presets (4K30/1080p60/720p90), ROI tiling, FOV/zoom/pan, HDR,
backlight, and exposure all live in ``config/camera_profiles.json``. When a
probe fails or a camera lacks a feature, the feature is skipped silently and
the caller falls back to the baseline ``pcCamera.run`` command.
"""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

# No console window flashing up on Windows for ffmpeg probes (check_no_console_window).
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

_DEV_LINE = re.compile(r'"([^"]+)"\s+\(video\)')
_ALT_LINE = re.compile(r'Alternative name\s+"([^"]+)"')
_USB_ID = re.compile(r"vid_([0-9a-fA-F]{4})&pid_([0-9a-fA-F]{4})")
_OPT_LINE = re.compile(
    r"\b(pixel_format|vcodec)=([^\s]+)\s+"
    r"min\s+s=(\d+)x(\d+)\s+fps=([0-9.]+)\s+"
    r"max\s+s=(\d+)x(\d+)\s+fps=([0-9.]+)"
)


try:
    from main_python.app_modes import load_jsonc as _base_load_jsonc
except ImportError:
    from app_modes import load_jsonc as _base_load_jsonc


def _load_jsonc(path):
    """Read a JSONC config file via shared app_modes.load_jsonc, returning {} on parse error."""
    try:
        return _base_load_jsonc(path) or {}
    except (OSError, ValueError):
        return {}


def default_profiles_path():
    """Locate config/camera_profiles.json (env override, PyInstaller, or repo)."""
    env = os.environ.get("MICE_CAMERA_PROFILES")
    if env:
        return Path(env)
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "config" / "camera_profiles.json"
        if bundled.is_file():
            return bundled
    return Path(__file__).resolve().parent.parent / "config" / "camera_profiles.json"


def _fmt_fps(value):
    """Format fps cleanly for ffmpeg (-framerate 30 instead of 30.0)."""
    f = float(value)
    if abs(f - round(f)) < 1e-6:
        return str(int(round(f)))
    return ("%.2f" % f).rstrip("0").rstrip(".")


@dataclass(frozen=True)
class CameraMode:
    """One DirectShow video mode reported by ffmpeg -list_options."""

    kind: str           # "vcodec" or "pixel_format"
    codec: str          # e.g. "mjpeg", "yuyv422", "nv12"
    min_width: int
    min_height: int
    min_fps: float
    max_width: int
    max_height: int
    max_fps: float

    @property
    def width(self):
        return self.max_width

    @property
    def height(self):
        return self.max_height

    @property
    def fps(self):
        return self.max_fps

    @property
    def pixels(self):
        return self.max_width * self.max_height

    @property
    def size_str(self):
        return "%dx%d" % (self.max_width, self.max_height)

    def choose_fps(self, target_fps, max_fps=None, prefer_max_fps=True):
        """Pick an exact framerate inside [min_fps, max_fps] valid for dshow."""
        lo, hi = self.min_fps, self.max_fps
        if prefer_max_fps:
            want = hi
        else:
            want = float(target_fps) if target_fps else hi
        if max_fps is not None:
            want = min(want, float(max_fps))
        return max(lo, min(hi, want))

    def to_dict(self):
        return {
            "kind": self.kind,
            "codec": self.codec,
            "width": self.width,
            "height": self.height,
            "min_fps": self.min_fps,
            "max_fps": self.max_fps,
        }


@dataclass(frozen=True)
class CameraDevice:
    """One PC video device parsed from ffmpeg -list_devices."""

    name: str
    alt_name: str = ""
    usb_id: str = ""
    open_name: str = ""    # what ffmpeg opens when two cameras share a name

    @property
    def input_name(self):
        return self.open_name or self.name

    @property
    def cache_key(self):
        """Stable probe cache key: device name + USB id (or alt_name)."""
        return (self.name, self.usb_id or self.alt_name)


@dataclass(frozen=True)
class CapturePlan:
    """Capability-resolved capture plan for one camera and one job."""

    device: CameraDevice
    job: str
    mode: object = None                                      # CameraMode | None
    preferred_modes: tuple = ()
    fps: object = None                                       # float | None
    ffmpeg_input_args: tuple = ()
    mode_choices: tuple = ()
    roi_tiles: tuple = ()
    uvc_controls: dict = field(default_factory=dict)
    skipped_features: tuple = ()
    fallback_used: bool = False


class DShowParser:
    """Parses ffmpeg DirectShow -list_devices and -list_options text."""

    @staticmethod
    def extract_usb_id(alt_name):
        m = _USB_ID.search(alt_name or "")
        if not m:
            return ""
        return ("%s:%s" % (m.group(1), m.group(2))).lower()

    @classmethod
    def parse_devices(cls, text):
        """Parse video devices with their optional Alternative name + USB id."""
        devices = []
        expect_alt = False
        for line in (text or "").splitlines():
            dm = _DEV_LINE.search(line)
            if dm:
                devices.append(CameraDevice(name=dm.group(1)))
                expect_alt = True
                continue
            am = _ALT_LINE.search(line)
            if am and expect_alt and devices:
                alt = am.group(1)
                prev = devices[-1]
                devices[-1] = CameraDevice(
                    name=prev.name,
                    alt_name=alt,
                    usb_id=cls.extract_usb_id(alt),
                )
            expect_alt = False
        return cls._label_twins(devices)

    @staticmethod
    def _label_twins(devices):
        """Two cameras of one model share a name: keep both, call the second
        "Name #2" and open each by its own device path."""
        out, groups = [], {}
        for d in devices:
            alts = groups.setdefault(d.name, {})
            if d.alt_name in alts or (alts and not d.alt_name):
                continue
            alts[d.alt_name] = len(out)
            out.append(d)
        for name, alts in groups.items():
            if len(alts) < 2:
                continue
            for n, alt in enumerate(sorted(alts), 1):
                d = out[alts[alt]]
                out[alts[alt]] = CameraDevice(
                    name=name if n == 1 else "%s #%d" % (name, n),
                    alt_name=d.alt_name, usb_id=d.usb_id, open_name=d.alt_name)
        return out

    @staticmethod
    def parse_options(text):
        """Parse pixel_format / vcodec options with min/max size and fps."""
        modes = []
        seen = set()
        for line in (text or "").splitlines():
            m = _OPT_LINE.search(line)
            if not m:
                continue
            mode = CameraMode(
                kind=m.group(1),
                codec=m.group(2).lower(),
                min_width=int(m.group(3)),
                min_height=int(m.group(4)),
                min_fps=float(m.group(5)),
                max_width=int(m.group(6)),
                max_height=int(m.group(7)),
                max_fps=float(m.group(8)),
            )
            if mode not in seen:
                seen.add(mode)
                modes.append(mode)
        return modes


class ProfileCatalog:
    """Data-driven capability rules loaded from config/camera_profiles.json."""

    def __init__(self, data=None, path=None):
        if data is not None:
            self._data = dict(data)
        else:
            self._data = _load_jsonc(path or default_profiles_path())

    @classmethod
    def load(cls, path=None):
        return cls(path=path)

    @property
    def default_job(self):
        return str(self._data.get("defaultJob") or "preview")

    @property
    def probe_command(self):
        probe = self._data.get("probe") or {}
        return list(probe.get("command") or [])

    @property
    def probe_timeout(self):
        probe = self._data.get("probe") or {}
        return float(probe.get("timeoutSeconds") or 8)

    @property
    def input_flags(self):
        probe = self._data.get("probe") or {}
        return dict(probe.get("inputFlags") or {})

    def job(self, name=None):
        jobs = self._data.get("jobs") or {}
        key = name or self.default_job
        return dict(jobs.get(key) or {})

    def preset(self, name):
        presets = self._data.get("modePresets") or {}
        return dict(presets.get(name) or {})

    def rank_modes(self, modes, job_name=None, usb_id=""):
        """Preferred mode list: highest resolution whose fps >= target; mjpeg preferred at high res."""
        job = self.job(job_name)
        if not job or not modes:
            return []
        target_fps = float(job.get("targetFps") or 0)
        max_w = job.get("maxWidth")
        max_h = job.get("maxHeight")
        min_w = job.get("minWidth")
        min_h = job.get("minHeight")

        codec_cfg = self._data.get("codecPreference") or {}
        hi_min_w = int(codec_cfg.get("highResMinWidth") or 0)
        hi_codecs = [c.lower() for c in (codec_cfg.get("highRes") or [])]
        lo_codecs = [c.lower() for c in (codec_cfg.get("lowRes") or [])]

        # "codecAtWidth": from minWidth up only these codecs may be used (e.g. 1080p only as MJPEG).
        caw = job.get("codecAtWidth") or {}
        caw_min = int(caw.get("minWidth") or 0)
        caw_codecs = [str(c).lower() for c in (caw.get("codecs") or [])]
        # One measured camera may use raw modes above that width.
        if usb_id and usb_id.lower() in [str(u).lower() for u in (caw.get("exemptUsbIds") or [])]:
            caw_min = 0

        eligible = []
        for mode in modes:
            if mode.max_fps + 1e-6 < target_fps:
                continue
            if caw_min and mode.width >= caw_min and mode.codec not in caw_codecs:
                continue
            if max_w is not None and mode.width > int(max_w):
                continue
            if max_h is not None and mode.height > int(max_h):
                continue
            if min_w is not None and mode.width < int(min_w):
                continue
            if min_h is not None and mode.height < int(min_h):
                continue
            eligible.append(mode)

        def _sort_key(m):
            prefs = hi_codecs if m.width >= hi_min_w else lo_codecs
            try:
                c_rank = prefs.index(m.codec)
            except ValueError:
                c_rank = len(prefs)
            return (-m.pixels, c_rank, -m.max_fps, m.codec)

        return sorted(eligible, key=_sort_key)

    def supported_presets(self, modes, job_name=None):
        """Return job's modeChoices filtered to presets this camera actually supports."""
        job = self.job(job_name)
        choices = job.get("modeChoices") or []
        supported, skipped = [], []
        for preset_name in choices:
            spec = self.preset(preset_name)
            if not spec:
                skipped.append("preset:%s" % preset_name)
                continue
            w = int(spec.get("width") or 0)
            h = int(spec.get("height") or 0)
            fps = float(spec.get("targetFps") or 0)
            if any(m.width == w and m.height == h and m.max_fps + 1e-6 >= fps for m in modes):
                supported.append(preset_name)
            else:
                skipped.append("preset:%s" % preset_name)
        return supported, skipped

    def build_input_args(self, mode, fps):
        """Build ffmpeg input arguments from config probe.inputFlags."""
        if mode is None:
            return []
        flags = self.input_flags
        codec_flag = flags.get(mode.kind)
        size_flag = flags.get("size")
        fps_flag = flags.get("fps")
        args = []
        if codec_flag:
            args.extend([codec_flag, mode.codec])
        if size_flag:
            args.extend([size_flag, mode.size_str])
        if fps_flag and fps is not None:
            args.extend([fps_flag, _fmt_fps(fps)])
        return args

    def compute_roi_tiles(self, mode, job_name=None):
        """Compute ROI tiles for far faces when mode meets configured size floor."""
        feats = (self.job(job_name).get("features") or {})
        roi = feats.get("roiTiling") or {}
        if not roi.get("enabled"):
            return [], []
        min_w = int(roi.get("minWidth") or 0)
        min_h = int(roi.get("minHeight") or 0)
        if mode is None or mode.width < min_w or mode.height < min_h:
            return [], ["roiTiling"]
        grid = roi.get("grid") or [2, 2]
        cols, rows = max(1, int(grid[0])), max(1, int(grid[1]))
        overlap = max(0.0, min(0.45, float(roi.get("overlap") or 0.0)))
        step_x = mode.width / float(cols)
        step_y = mode.height / float(rows)
        pad_x = int(round(step_x * overlap))
        pad_y = int(round(step_y * overlap))
        tiles = []
        for r in range(rows):
            for c in range(cols):
                x0 = max(0, int(round(c * step_x)) - pad_x)
                y0 = max(0, int(round(r * step_y)) - pad_y)
                x1 = min(mode.width, int(round((c + 1) * step_x)) + pad_x)
                y1 = min(mode.height, int(round((r + 1) * step_y)) + pad_y)
                tiles.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
        return tiles, []

    def filter_uvc_controls(self, uvc_supported, job_name=None):
        """Apply only UVC controls the camera reports; silently skip absent ones."""
        supported = {str(k).lower() for k in (uvc_supported or ())}
        feats = (self.job(job_name).get("features") or {})
        applied = {}
        skipped = []

        # Base UVC controls (zoom, pan, backlight, exposure, etc.)
        for ctrl, spec in (feats.get("uvc") or {}).items():
            key = str(ctrl).lower()
            if key in supported:
                applied[key] = dict(spec) if isinstance(spec, dict) else spec
            else:
                skipped.append("uvc:%s" % key)

        # Wide FOV (backed by its configured UVC control, e.g. zoom)
        fov = feats.get("fov") or {}
        fov_ctrl = str(fov.get("uvcControl") or "").lower()
        if fov and fov_ctrl:
            if fov_ctrl in supported:
                applied[fov_ctrl] = dict(fov.get("uvcValue") or applied.get(fov_ctrl) or {})
            # "fov" in supported = the camera answers its vendor XU FOV control (config xuControls, cam_xu.py)
            if fov_ctrl in supported or "fov" in supported:
                applied["fov"] = {"prefer": fov.get("prefer"), "deg": fov.get("deg")}
            else:
                skipped.append("fov")

        # HDR (backed by its configured UVC control)
        hdr = feats.get("hdr") or {}
        if hdr.get("enabled"):
            hdr_ctrl = str(hdr.get("uvcControl") or "hdr").lower()
            if hdr_ctrl in supported:
                applied[hdr_ctrl] = dict(hdr.get("uvcValue") or {"enabled": True})
            else:
                skipped.append("hdr")

        return applied, skipped


class CamCaps:
    """Probes ffmpeg -list_options once per camera and builds capability plans.

    Cache is keyed by (device.name, device.usb_id or device.alt_name).
    """

    def __init__(self, profiles=None, runner=None):
        self.profiles = profiles if isinstance(profiles, ProfileCatalog) else ProfileCatalog(
            data=profiles if isinstance(profiles, dict) else None,
            path=profiles if isinstance(profiles, (str, Path)) else None,
        )
        self._runner = runner or self._run_subprocess
        self._cache = {}
        self._lock = threading.Lock()

    def _run_subprocess(self, cmd, timeout):
        r = subprocess.run(
            cmd,
            capture_output=True,
            timeout=timeout,
            creationflags=NO_WINDOW,
        )
        return (r.stdout + r.stderr).decode("utf-8", "replace")

    @staticmethod
    def _coerce_device(device):
        if isinstance(device, CameraDevice):
            return device
        return CameraDevice(name=str(device or ""))

    def clear_cache(self):
        with self._lock:
            self._cache.clear()

    def cached_keys(self):
        with self._lock:
            return list(self._cache.keys())

    def probe(self, device, probe_cmd=None):
        """Probe a camera once per (device name, USB id); returns list[CameraMode]."""
        dev = self._coerce_device(device)
        key = dev.cache_key
        with self._lock:
            cached = self._cache.get(key)
        if cached is not None:
            return list(cached)

        template = list(probe_cmd) if probe_cmd is not None else self.profiles.probe_command
        if not template or not dev.name:
            return []
        cmd = [str(a).replace("{device}", dev.input_name) for a in template]
        try:
            text = self._runner(cmd, self.profiles.probe_timeout)
        except Exception:                                    # noqa: BLE001
            return []

        modes = DShowParser.parse_options(text)
        if modes:
            with self._lock:
                self._cache[key] = tuple(modes)
        return modes

    def plan(self, device, job=None, probe_cmd=None, uvc_supported=None, modes=None):
        """Resolve chosen mode, preferred list, ROI tiles, and UVC controls for a job."""
        dev = self._coerce_device(device)
        job_name = job or self.profiles.default_job
        job_cfg = self.profiles.job(job_name)
        probed = list(modes) if modes is not None else self.probe(dev, probe_cmd=probe_cmd)
        preferred = self.profiles.rank_modes(probed, job_name, dev.usb_id)

        chosen = preferred[0] if preferred else None
        chosen_fps = None
        if chosen is not None:
            chosen_fps = chosen.choose_fps(
                target_fps=job_cfg.get("targetFps"),
                max_fps=job_cfg.get("maxFps"),
                prefer_max_fps=bool(job_cfg.get("preferMaxFps", True)),
            )

        input_args = self.profiles.build_input_args(chosen, chosen_fps)
        choices, skipped_presets = self.profiles.supported_presets(probed, job_name)
        roi_tiles, skipped_roi = self.profiles.compute_roi_tiles(chosen, job_name)
        uvc_applied, skipped_uvc = self.profiles.filter_uvc_controls(uvc_supported, job_name)

        return CapturePlan(
            device=dev,
            job=job_name,
            mode=chosen,
            preferred_modes=tuple(preferred),
            fps=chosen_fps,
            ffmpeg_input_args=tuple(input_args),
            mode_choices=tuple(choices),
            roi_tiles=tuple(roi_tiles),
            uvc_controls=uvc_applied,
            skipped_features=tuple(skipped_presets + skipped_roi + skipped_uvc),
            fallback_used=(chosen is None),
        )

    def apply_to_run(self, run_template, device, job=None, probe_cmd=None,
                     uvc_supported=None, modes=None):
        """Expand pcCamera.run with chosen mode flags; fall back to today's command on miss."""
        dev = self._coerce_device(device)
        cap_plan = self.plan(
            dev,
            job=job,
            probe_cmd=probe_cmd,
            uvc_supported=uvc_supported,
            modes=modes,
        )
        run = []
        replaced_slot = False
        for arg in run_template:
            token = str(arg)
            if token == "{mode_args}":
                run.extend(cap_plan.ffmpeg_input_args)
                replaced_slot = True
            else:
                run.append(token.replace("{device}", dev.input_name))

        if not replaced_slot and cap_plan.ffmpeg_input_args:
            # Support legacy dshow templates without {mode_args}: inject before -i.
            if "-f" in run and "dshow" in run and "-i" in run:
                idx = run.index("-i")
                run = run[:idx] + list(cap_plan.ffmpeg_input_args) + run[idx:]
        return run, cap_plan


class DualOutputBuilder:
    """Builds a single-ffmpeg, two-output command (preview + full-res/ROI face stream).

    Windows lets ONE program hold a webcam, so preview (640@10 on stdout) and
    the opt-in face stream (full-res at job fps, or profile ROI tiles) come out
    of one ffmpeg process opened once at the chosen realtime_face mode.
    All output templates and toggles live in ``config/faces.json`` pcCamera.faceStream.
    """

    @staticmethod
    def config(pc_cfg):
        fs = (pc_cfg or {}).get("faceStream")
        return dict(fs) if isinstance(fs, dict) else {}

    @classmethod
    def is_enabled(cls, pc_cfg):
        return bool(cls.config(pc_cfg).get("enabled"))

    @classmethod
    def stream_name(cls, pc_cfg):
        fs = cls.config(pc_cfg)
        if not fs.get("enabled"):
            return ""
        return str(fs.get("streamName") or "face")

    @classmethod
    def job_name(cls, pc_cfg, explicit_job=None):
        if explicit_job:
            return explicit_job
        fs = cls.config(pc_cfg)
        if fs.get("enabled"):
            return str(fs.get("profileJob") or "realtime_face")
        return (pc_cfg or {}).get("profileJob")

    @staticmethod
    def _resolve_fps(plan, face_cfg, profiles=None):
        if face_cfg.get("fps") is not None:
            return float(face_cfg["fps"])
        if plan is not None and plan.fps is not None:
            return float(plan.fps)
        if profiles is not None:
            job = profiles.job(plan.job if plan is not None else face_cfg.get("profileJob"))
            if job.get("targetFps"):
                return float(job["targetFps"])
        return 15.0

    @staticmethod
    def _build_roi_filter_complex(preview_vf, tiles, fps_str):
        n = len(tiles)
        max_w = max(int(t["w"]) for t in tiles)
        max_h = max(int(t["h"]) for t in tiles)
        uniform = all(int(t["w"]) == max_w and int(t["h"]) == max_h for t in tiles)
        t_labels = "".join("[t%d]" % i for i in range(n))
        c_labels = "".join("[c%d]" % i for i in range(n))
        parts = [
            "[0:v]split=2[p][f]",
            "[p]%s[prev]" % preview_vf,
            "[f]fps=%s,split=%d%s" % (fps_str, n, t_labels),
        ]
        for i, tile in enumerate(tiles):
            crop = "crop=%d:%d:%d:%d" % (int(tile["w"]), int(tile["h"]), int(tile["x"]), int(tile["y"]))
            if not uniform:
                crop += ",pad=%d:%d:0:0" % (max_w, max_h)
            parts.append("[t%d]%s[c%d]" % (i, crop, i))
        parts.append("%sinterleave=nb_inputs=%d[face]" % (c_labels, n))
        return ";".join(parts)

    @classmethod
    def build(cls, base_run, plan, face_cfg, face_sink, profiles=None):
        """Extend a single-output `base_run` into a two-output command for one camera."""
        run = list(base_run)
        if not face_cfg or not face_sink:
            return run
        fps_str = _fmt_fps(cls._resolve_fps(plan, face_cfg, profiles=profiles))
        tiles = tuple(plan.roi_tiles) if (plan is not None and plan.roi_tiles) else ()
        use_roi = bool(face_cfg.get("useRoiTiles", True)) and len(tiles) > 1

        if use_roi and "-vf" in run:
            vf_idx = run.index("-vf")
            if vf_idx + 1 < len(run):
                preview_vf = run[vf_idx + 1]
                prefix = run[:vf_idx]
                preview_out = run[vf_idx + 2:]
                fc = cls._build_roi_filter_complex(preview_vf, tiles, fps_str)
                roi_tpl = face_cfg.get("roiOutput") or [
                    "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "{face_sink}",
                ]
                roi_out = [str(a).replace("{face_sink}", str(face_sink)) for a in roi_tpl]
                return (
                    prefix
                    + ["-filter_complex", fc, "-map", "[prev]"]
                    + preview_out
                    + ["-map", "[face]"]
                    + roi_out
                )

        out_tpl = face_cfg.get("output") or [
            "-vf", "{face_vf}", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "{face_sink}",
        ]
        face_vf = "fps=%s" % fps_str
        extra = [
            str(a).replace("{face_vf}", face_vf).replace("{face_sink}", str(face_sink))
            for a in out_tpl
        ]
        return run + extra

