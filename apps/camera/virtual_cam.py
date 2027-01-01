"""Virtual camera device output for apps/camera (Discord / Zoom / Teams / OBS).

Reads JPEG frames from the camera app's single shared relay (cam_sources /
cam_relay) and pushes RGB frames to a real virtual camera device via
pyvirtualcam (UnityCapture or OBS driver on Windows; v4l2loopback on Linux).
Default is OFF. Never duplicates camera capture.
"""
import importlib.machinery
import importlib.util
import io
import os
import platform
import sys
import threading
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent.parent
_MAIN_PYTHON = _ROOT / "main_python"
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if _MAIN_PYTHON.is_dir() and str(_MAIN_PYTHON) not in sys.path:
    sys.path.insert(0, str(_MAIN_PYTHON))

import cam_relay                                           # noqa: E402
import cam_sources                                         # noqa: E402


def _installed_site_dirs():
    """Package folders of the Python on this PC with the same version as ours."""
    short = "%d.%d" % sys.version_info[:2]
    tag = "Python" + short.replace(".", "")
    roots = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        roots.append(Path(appdata) / "Python" / tag / "site-packages")
    if os.name == "nt":
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\Python\PythonCore\%s\InstallPath" % short) as key:
                    roots.append(Path(winreg.QueryValueEx(key, "")[0]) / "Lib" / "site-packages")
            except OSError:
                continue
    return [str(p) for p in roots if p.is_dir()]


def _find_pyvirtualcam():
    """Where pyvirtualcam is, or None.

    MiceHub.exe does not carry it (GPL, and an optional add-on), while the
    installer pip-installs it into the PC's Python. Only that one package is
    looked for there: the rest of their packages never enter the hub.
    """
    spec = importlib.util.find_spec("pyvirtualcam")
    if spec is None and getattr(sys, "frozen", False):
        for folder in _installed_site_dirs():
            spec = importlib.machinery.PathFinder.find_spec("pyvirtualcam", [folder])
            if spec is not None:
                break
    return spec


def _load_pyvirtualcam():
    if "pyvirtualcam" in sys.modules:
        return sys.modules["pyvirtualcam"]
    spec = _find_pyvirtualcam()
    if spec is None:
        raise ImportError("pyvirtualcam is not installed")
    module = importlib.util.module_from_spec(spec)
    sys.modules["pyvirtualcam"] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop("pyvirtualcam", None)
        raise
    return module


class VirtualCameraConfig:
    """Loads config/virtual_camera.json (supports MICE_VIRTUAL_CAMERA_CONFIG)."""

    def __init__(self, hub=None):
        self._hub = hub

    def bind(self, hub):
        self._hub = hub

    def path(self):
        env = os.environ.get("MICE_VIRTUAL_CAMERA_CONFIG")
        if env:
            return Path(env)
        if self._hub is not None and hasattr(self._hub, "asset"):
            return Path(self._hub.asset("config", "virtual_camera.json"))
        return _ROOT / "config" / "virtual_camera.json"

    def load(self):
        p = self.path()
        if self._hub is not None and getattr(self._hub, "registry", None) is not None:
            try:
                return self._hub.registry.load(p) or {}
            except Exception:                              # noqa: BLE001
                return {}
        try:
            tools_dir = _ROOT / "tools"
            if str(tools_dir) not in sys.path:
                sys.path.insert(0, str(tools_dir))
            import registry
            return registry.load(p) or {}
        except Exception:                                  # noqa: BLE001
            return {}


class VirtualCameraDetector:
    """Checks whether pyvirtualcam and a supported virtual-camera driver are ready."""

    def __init__(self, cfg_loader):
        self._cfg_loader = cfg_loader

    @staticmethod
    def _platform_key():
        sys_name = platform.system().lower()
        if sys_name.startswith("win"):
            return "windows"
        if sys_name.startswith("linux"):
            return "linux"
        return sys_name

    @staticmethod
    def _win_clsid_exists(clsid):
        if not clsid or os.name != "nt":
            return False
        try:
            import winreg
            for hive in (winreg.HKEY_CLASSES_ROOT, winreg.HKEY_LOCAL_MACHINE):
                sub = ("CLSID\\" + clsid) if hive == winreg.HKEY_CLASSES_ROOT else ("SOFTWARE\\Classes\\CLSID\\" + clsid)
                try:
                    with winreg.OpenKey(hive, sub + "\\InprocServer32") as key:
                        dll = str(winreg.QueryValueEx(key, "")[0])
                except OSError:
                    continue
                # The key outlives an uninstall. A driver whose file is gone is
                # listed as a camera that no program can open.
                return os.path.isfile(os.path.expandvars(dll.strip().strip('"')))
        except Exception:                                  # noqa: BLE001
            return False
        return False

    @staticmethod
    def _linux_v4l2_exists():
        try:
            if Path("/sys/module/v4l2loopback").exists():
                return True
            return any(Path("/dev").glob("video*")) and Path("/proc/modules").is_file() and (
                "v4l2loopback" in Path("/proc/modules").read_text(encoding="utf-8", errors="replace")
            )
        except OSError:
            return False

    def check(self):
        cfg = self._cfg_loader.load()
        plat = self._platform_key()
        wanted = list((cfg.get("backends") or {}).get(plat) or [])
        test_backend = os.environ.get("MICE_VIRTUAL_CAMERA_TEST_BACKEND", "").strip()
        if test_backend:
            return {
                "available": True,
                "pyvirtualcam_installed": True,
                "driver_installed": True,
                "backends": [test_backend],
                "preferred_backend": test_backend,
                "missing_reason": "",
            }

        pyvcam_ok = _find_pyvirtualcam() is not None
        found = []
        if plat == "windows":
            drivers = cfg.get("windowsDrivers") or {}
            for name in wanted:
                clsid = (drivers.get(name) or {}).get("clsid", "")
                if self._win_clsid_exists(clsid):
                    found.append(name)
        elif plat == "linux":
            if "v4l2loopback" in wanted and self._linux_v4l2_exists():
                found.append("v4l2loopback")

        driver_ok = len(found) > 0
        reason = ""
        if not pyvcam_ok and not driver_ok:
            reason = "Virtual camera add-on is not installed (missing pyvirtualcam and virtual camera driver). Run the MICE installer add-ons picker to install it."
        elif not pyvcam_ok:
            reason = "Python package pyvirtualcam is not installed. Run the MICE installer add-ons picker to install the Virtual Camera add-on."
        elif not driver_ok:
            if plat == "windows":
                reason = "No working virtual camera driver on Windows: none is registered, or its file is missing after an uninstall. Reinstall OBS Studio, or install the Virtual Camera add-on (UnityCapture)."
            elif plat == "linux":
                reason = "Linux v4l2loopback kernel module is not loaded (install v4l2loopback-dkms and run sudo modprobe v4l2loopback)."
            else:
                reason = "No supported virtual camera driver found on this OS."

        return {
            "available": pyvcam_ok and driver_ok,
            "pyvirtualcam_installed": pyvcam_ok,
            "driver_installed": driver_ok,
            "backends": found,
            "preferred_backend": found[0] if found else (wanted[0] if wanted else ""),
            "missing_reason": reason,
        }


class ReaderWatch:
    """Has a program asked the Unity driver for a picture? (Windows)

    UnityCapture's reader signals the `Want` event before each frame it takes
    (shared.inl). With no reader there is nothing to draw for, so the pump only
    keeps a slow heartbeat. pyvirtualcam reads the same event after each send
    only to report a skipped frame, so taking the signal here changes nothing.
    """

    SYNCHRONIZE = 0x00100000

    def __init__(self, name="UnityCapture_Want"):
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenEventW.restype = wintypes.HANDLE
        k.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        self._k, self._name = k, name

    def asked(self):
        h = self._k.OpenEventW(self.SYNCHRONIZE, False, self._name)
        if not h:
            return False
        try:
            return self._k.WaitForSingleObject(h, 0) == 0
        finally:
            self._k.CloseHandle(h)


def reader_watch(backend):
    """A probe for this backend, or None when readers cannot be seen."""
    if backend == "unitycapture" and os.name == "nt":
        return ReaderWatch()
    return None


class FrameDecoder:
    """Decodes JPEG bytes from cam_relay into numpy arrays of (height, width, 3).

    With OpenCV on the PC the pixels are BGR (`bgr` is True): 1080p costs
    about 11 ms of CPU a frame against 25 ms with Pillow. Without it, RGB.
    """

    def __init__(self, width, height):
        self.width = int(width)
        self.height = int(height)
        try:
            import cv2
        except Exception:                              # noqa: BLE001
            cv2 = None                                 # not installed, or broken
        if cv2 is not None:
            # One thread: its worker pool spins and costs more CPU than it
            # saves on one picture. Process-wide; photo mode is the only other
            # user and works on single stills.
            cv2.setNumThreads(1)
        self._cv2 = cv2
        self.bgr = cv2 is not None

    def decode(self, jpeg_bytes):
        import numpy as np
        if self._cv2 is not None:
            return self._decode_cv2(jpeg_bytes)
        from PIL import Image

        with Image.open(io.BytesIO(jpeg_bytes)) as img:
            rgb = img.convert("RGB")
            if rgb.size != (self.width, self.height):
                rgb = self._fit(rgb)
            return np.asarray(rgb, dtype=np.uint8)

    def _decode_cv2(self, jpeg_bytes):
        import numpy as np
        cv2 = self._cv2
        # IGNORE_ORIENTATION: the same picture Pillow gives, never turned.
        img = cv2.imdecode(np.frombuffer(jpeg_bytes, np.uint8),
                           cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if img is None:
            raise ValueError("not a readable JPEG")
        src_h, src_w = img.shape[:2]
        if (src_w, src_h) == (self.width, self.height):
            return img
        scale = min(self.width / src_w, self.height / src_h)
        new_w = max(1, int(round(src_w * scale)))
        new_h = max(1, int(round(src_h * scale)))
        img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        if (new_w, new_h) == (self.width, self.height):
            return img
        canvas = np.zeros((self.height, self.width, 3), np.uint8)
        x, y = (self.width - new_w) // 2, (self.height - new_h) // 2
        canvas[y:y + new_h, x:x + new_w] = img
        return canvas

    def _fit(self, img):
        from PIL import Image

        src_w, src_h = img.size
        if src_w <= 0 or src_h <= 0:
            return Image.new("RGB", (self.width, self.height), (0, 0, 0))
        scale = min(self.width / src_w, self.height / src_h)
        new_w = max(1, int(round(src_w * scale)))
        new_h = max(1, int(round(src_h * scale)))
        resized = img.resize((new_w, new_h), Image.Resampling.BILINEAR)
        if new_w == self.width and new_h == self.height:
            return resized
        canvas = Image.new("RGB", (self.width, self.height), (0, 0, 0))
        canvas.paste(resized, ((self.width - new_w) // 2, (self.height - new_h) // 2))
        return canvas


class VirtualCameraManager:
    """Manages one virtual camera output fed from the shared cam_relay."""

    IDLE_FPS = 2.0        # heartbeat while no program reads the camera
    IDLE_STEP = 0.05      # how soon a new reader is noticed
    READER_GONE = 2.0     # seconds without a request before we call it gone

    def __init__(self, hub=None, camera_factory=None, detector=None, watch_factory=None):
        self._hub = hub
        self._cfg = VirtualCameraConfig(hub)
        self._detector = detector or VirtualCameraDetector(self._cfg)
        self._camera_factory = camera_factory
        self._watch_factory = watch_factory or (
            reader_watch if camera_factory is None else lambda backend: None)
        self._watched = None
        self._lock = threading.Lock()
        self._stop_ev = None
        self._thread = None
        self._dev = ""
        self._backend = ""
        self._device_name = ""
        self._width = 1280
        self._height = 720
        self._fps = 30
        self._active = False
        self._frames_sent = 0
        self._error = ""

    def bind(self, hub):
        self._hub = hub
        self._cfg.bind(hub)

    def _open_camera(self, width, height, fps, backend, bgr=False):
        if self._camera_factory is not None:
            return self._camera_factory(width=width, height=height, fps=fps, backend=backend)
        pyvcam = _load_pyvirtualcam()
        kwargs = {"width": width, "height": height, "fps": fps, "fmt": pyvcam.PixelFormat.BGR if bgr else pyvcam.PixelFormat.RGB}
        if backend:
            kwargs["backend"] = backend
        return pyvcam.Camera(**kwargs)

    def _resolve_relay(self, dev):
        if cam_sources.is_hub_read(dev):
            pc_cfg = self._hub.hub_api_faces.pc_camera() if self._hub is not None else {}
            return cam_sources.relay_for(dev, pc_cfg)
        if self._hub is not None and hasattr(self._hub, "parse_dev"):
            kind, addr, _bus, peer = self._hub.parse_dev(dev)
            if kind != "wifi" or peer:
                return None, "virtual camera requires a WiFi, USB, or network camera"
            return cam_relay.CamRelay.get(addr), ""
        if dev.startswith("wifi:"):
            return cam_relay.CamRelay.get(dev[5:]), ""
        return None, "unknown camera"

    def status(self):
        info = self._detector.check()
        cfg = self._cfg.load()
        with self._lock:
            return {
                "ok": True,
                "enabled": bool(self._dev and self._thread is not None and self._thread.is_alive()),
                "active": bool(self._active),
                "dev": self._dev,
                "backend": self._backend,
                "device": self._device_name,
                "width": self._width if self._active else int(cfg.get("width") or 1280),
                "height": self._height if self._active else int(cfg.get("height") or 720),
                "fps": self._fps if self._active else int(cfg.get("fps") or 30),
                "watched": self._watched if self._active else None,
                "frames_sent": self._frames_sent,
                "error": self._error,
                **info,
            }

    def start(self, dev):
        dev = str(dev or "").strip()
        if not dev:
            return False, "which camera?"
        info = self._detector.check()
        if not info["available"]:
            return False, info["missing_reason"] or "virtual camera driver is not installed"

        relay, why = self._resolve_relay(dev)
        if relay is None:
            return False, why or "camera unavailable"

        self.stop()
        cfg = self._cfg.load()
        width = int(cfg.get("width") or 1280)
        height = int(cfg.get("height") or 720)
        fps = int(cfg.get("fps") or 30)
        backends = list(info.get("backends") or [info.get("preferred_backend") or ""])

        decoder = FrameDecoder(width, height)
        cam = None
        chosen = ""
        last_err = ""
        for b in backends:
            try:
                cam = self._open_camera(width, height, fps, b, decoder.bgr)
                chosen = b
                break
            except Exception as e:                         # noqa: BLE001
                last_err = str(e)
        if cam is None:
            return False, "could not open virtual camera: " + (last_err or "driver error")

        stop_ev = threading.Event()
        with self._lock:
            self._stop_ev = stop_ev
            self._dev = dev
            self._backend = chosen
            self._device_name = str(getattr(cam, "device", "") or chosen or "Virtual Camera")
            self._width = width
            self._height = height
            self._fps = fps
            self._active = True
            self._frames_sent = 0
            self._error = ""
            self._watched = None
            t = threading.Thread(
                target=self._pump,
                args=(relay, cam, decoder, stop_ev),
                name="mice-virtual-cam",
                daemon=True,
            )
            self._thread = t
            t.start()
        return True, ""

    def _pump(self, relay, cam, decoder, stop_ev):
        """Send the newest frame, at most `fps` times a second. While no program
        reads the virtual camera, only IDLE_FPS times: decoding and resizing
        1080p for nobody cost most of a CPU core."""
        try:
            token = relay.join(who="virtual")
        except TypeError:
            relay.join()
            token = None
        seen = 0
        pending = None
        last_rgb = None
        step = 1.0 / max(1, self._fps)
        due = 0.0
        asked_at = time.monotonic()
        sent_at = 0.0
        try:
            probe = self._watch_factory(self._backend)   # inside: a failure still leaves
            while not stop_ev.is_set():
                idle = False
                if probe is not None:
                    now = time.monotonic()
                    if probe.asked():
                        asked_at = now
                    idle = now - asked_at > self.READER_GONE
                    with self._lock:
                        self._watched = not idle
                try:
                    new_seen, jpeg = relay.next_frame(seen, timeout=self.IDLE_STEP if idle else 1.0)
                except TypeError:
                    new_seen, jpeg = relay.next_frame(seen)
                if stop_ev.is_set():
                    break
                if jpeg:
                    seen, pending = new_seen, jpeg
                if idle and time.monotonic() - sent_at < 1.0 / self.IDLE_FPS:
                    stop_ev.wait(self.IDLE_STEP)      # keep looking for a reader
                    continue
                if pending:
                    jpeg, pending = pending, None
                    try:
                        last_rgb = decoder.decode(jpeg)
                    except Exception as e:                 # noqa: BLE001
                        with self._lock:
                            self._error = "frame decode failed: " + str(e)
                        continue
                if last_rgb is None:
                    stop_ev.wait(0.05)
                    continue
                cam.send(last_rgb)
                sent_at = time.monotonic()
                with self._lock:
                    self._frames_sent += 1
                # Our own pacing: the library's sleep_until_next_frame learns
                # from the past rate, which the idle heartbeat would upset.
                due = max(due + step, time.perf_counter())
                time.sleep(max(0.0, due - time.perf_counter()))
        except Exception as e:                             # noqa: BLE001
            with self._lock:
                self._error = str(e)
        finally:
            try:
                try:
                    relay.leave(token)
                except TypeError:
                    relay.leave()
            except Exception:                              # noqa: BLE001
                pass
            try:
                cam.close()
            except Exception:                              # noqa: BLE001
                pass
            with self._lock:
                if self._stop_ev is stop_ev:
                    self._active = False
                    self._dev = ""

    def stop(self):
        with self._lock:
            ev = self._stop_ev
            t = self._thread
            self._stop_ev = None
            self._thread = None
            self._active = False
            self._dev = ""
        if ev is not None:
            ev.set()
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=3.0)
        return True


_manager = VirtualCameraManager()


def bind(hub):
    _manager.bind(hub)


def status():
    return _manager.status()


def start(dev):
    return _manager.start(dev)


def stop():
    return _manager.stop()
