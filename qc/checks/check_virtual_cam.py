"""Virtual camera output: default OFF, reads shared relay, clear missing-driver message, installer + uninstall."""
import io
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "camera app virtual camera device: default OFF, shared relay, missing-driver status, installer add-on"
SLOW = False


def _make_jpeg(w=64, h=48, color=(20, 140, 220)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, format="JPEG")
    return buf.getvalue()


class _FakeRelay:
    def __init__(self, jpeg):
        self.jpeg = jpeg
        self.joined = 0
        self.left = 0
        self.seq = 0

    def join(self):
        self.joined += 1

    def leave(self):
        self.left += 1

    def next_frame(self, seen, timeout=1.0):
        self.seq += 1
        return self.seq, self.jpeg


class _FakeVirtualCam:
    def __init__(self, width, height, fps, backend):
        self.width = width
        self.height = height
        self.fps = fps
        self.backend = backend
        self.device = "Unity Video Capture (fake)"
        self.frames = []
        self.closed = False

    def send(self, frame):
        self.frames.append(frame.shape)

    def sleep_until_next_frame(self):
        time.sleep(0.01)

    def close(self):
        self.closed = True


class _FakeDetector:
    def __init__(self, available, reason="", backends=("unitycapture",)):
        self._available = available
        self._reason = reason
        self._backends = list(backends)

    def check(self):
        return {
            "available": self._available,
            "pyvirtualcam_installed": self._available,
            "driver_installed": self._available,
            "backends": self._backends if self._available else [],
            "preferred_backend": self._backends[0] if self._backends else "",
            "missing_reason": self._reason,
        }


def run(t):
    for extra in (F.CODE / "apps" / "camera", F.CODE / "main_python", F.CODE / "tools"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))
    import registry
    import virtual_cam
    from installer import virtual_cam_driver

    # 1. Config-driven settings (default OFF, non-OBS-only Windows backend order, Linux v4l2loopback)
    cfg = registry.load(F.CODE / "config" / "virtual_camera.json")
    t.eq(cfg.get("defaultEnabled"), False, "virtual camera is OFF by default in config")
    win_backends = (cfg.get("backends") or {}).get("windows") or []
    t.ok(win_backends and win_backends[0] != "obs" and "unitycapture" in win_backends,
         "Windows prefers a non-OBS-only virtual camera backend (unitycapture)", win_backends)
    t.ok("v4l2loopback" in ((cfg.get("backends") or {}).get("linux") or []),
         "Linux uses v4l2loopback")

    # 2. Missing driver / pyvirtualcam gives a clear actionable message and refuses start
    mgr_missing = virtual_cam.VirtualCameraManager(
        detector=_FakeDetector(False, "No virtual camera driver is registered on Windows"))
    st0 = mgr_missing.status()
    t.eq(st0["active"], False, "inactive by default")
    t.eq(st0["available"], False, "reports unavailable when driver missing")
    t.ok("driver" in st0["missing_reason"].lower(), "missing_reason explains missing driver")
    ok, why = mgr_missing.start("cam:demo")
    t.ok(not ok and "driver" in why.lower(), "start refuses cleanly when driver missing", why)

    # 3. FrameDecoder turns JPEG bytes into RGB numpy array at configured resolution
    jpeg = _make_jpeg(64, 48)
    arr = virtual_cam.FrameDecoder(320, 240).decode(jpeg)
    t.eq(tuple(arr.shape), (240, 320, 3), "FrameDecoder outputs (H, W, 3) RGB frame")

    # 3b. Colours and shape are right with either decoder (the camera is told BGR or RGB).
    dec = virtual_cam.FrameDecoder(320, 320)                  # 4:3 into a square: black bars
    px = dec.decode(_make_jpeg(64, 48, (200, 100, 20)))
    want = (20, 100, 200) if dec.bgr else (200, 100, 20)
    mid = [int(v) for v in px[160, 160]]
    t.ok(px.shape == (320, 320, 3) and all(abs(a - b) <= 6 for a, b in zip(mid, want)),
         "the decoded colour is in the order the camera is told", (dec.bgr, mid))
    t.eq([int(v) for v in px[5, 160]], [0, 0, 0], "a different shape gets black bars")

    # 4. VirtualCameraManager feeds from shared relay and cleans up on stop
    created = []
    relay = _FakeRelay(jpeg)
    mgr = virtual_cam.VirtualCameraManager(
        detector=_FakeDetector(True, "", ("unitycapture",)),
        camera_factory=lambda width, height, fps, backend: (
            created.append(_FakeVirtualCam(width, height, fps, backend)) or created[-1]
        ),
    )
    mgr._resolve_relay = lambda dev: (relay, "")
    ok, why = mgr.start("cam:demo")
    t.ok(ok, "starts virtual camera from shared relay", why)
    deadline = time.time() + 2.0
    while time.time() < deadline and (not created or len(created[0].frames) < 2):
        time.sleep(0.02)
    st_on = mgr.status()
    t.eq(st_on["active"], True, "reports active while streaming")
    t.eq(st_on["dev"], "cam:demo", "reports active source dev")
    t.eq(st_on["backend"], "unitycapture", "reports chosen backend")
    t.ok(created and len(created[0].frames) >= 2, "pushed frames to virtual camera", len(created[0].frames) if created else 0)
    mgr.stop()
    st_off = mgr.status()
    t.eq(st_off["active"], False, "inactive after stop")
    t.ok(relay.joined == 1 and relay.left == 1 and created[0].closed,
         "stop releases shared relay and closes virtual camera")

    # 4b. Nobody reading the virtual camera: only the slow heartbeat. A reader: full rate.
    class Probe:
        reading = False

        def asked(self):
            return self.reading

    probe, made = Probe(), []
    mgr = virtual_cam.VirtualCameraManager(
        detector=_FakeDetector(True),
        camera_factory=lambda width, height, fps, backend: (
            made.append(_FakeVirtualCam(width, height, fps, backend)) or made[-1]
        ),
        watch_factory=lambda backend: probe,
    )
    mgr._resolve_relay = lambda dev: (_FakeRelay(jpeg), "")
    mgr.READER_GONE = 0.2
    ok, why = mgr.start("cam:demo")
    t.ok(ok, "starts with a reader probe", why)

    def sent_in(seconds):
        before = len(made[0].frames)
        time.sleep(seconds)
        return len(made[0].frames) - before

    try:
        time.sleep(0.5)
        unread = sent_in(1.0)
        t.ok(1 <= unread <= 4, "no reader: a heartbeat of about 2 frames a second", unread)
        t.eq(mgr.status()["watched"], False, "status says nobody is watching")
        probe.reading = True
        time.sleep(0.3)
        read = sent_in(1.0)
        t.ok(read >= 10, "a reader arrives: frames flow at once", read)
        t.eq(mgr.status()["watched"], True, "status says a program is watching")
    finally:
        mgr.stop()

    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        name = "MICE_qc_want_%d" % os.getpid()      # never the real driver's event
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateEventW.restype = wintypes.HANDLE
        k.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        k.SetEvent.argtypes = k.CloseHandle.argtypes = [wintypes.HANDLE]
        real = virtual_cam.ReaderWatch(name)
        t.eq(real.asked(), False, "no reader has made the event yet")
        h = k.CreateEventW(None, False, False, name)
        try:
            t.eq(real.asked(), False, "the event exists, nothing asked")
            k.SetEvent(h)
            t.eq(real.asked(), True, "a reader asked for a picture")
            t.eq(real.asked(), False, "one request counts once")
        finally:
            k.CloseHandle(h)

    # The exe does not carry pyvirtualcam: it is read from the PC's own Python.
    with tempfile.TemporaryDirectory() as td:
        pkg = Path(td) / "pyvirtualcam"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("MARK = 'from this PC'\n", encoding="utf-8")
        kept = sys.modules.pop("pyvirtualcam", None)
        old_path, old_dirs = list(sys.path), virtual_cam._installed_site_dirs
        old_find = virtual_cam.importlib.util.find_spec
        virtual_cam.importlib.util.find_spec = lambda name: None          # as inside the exe
        virtual_cam._installed_site_dirs = lambda: [td]
        try:
            t.eq(virtual_cam._find_pyvirtualcam(), None, "from source, only the normal import is used")
            sys.frozen = True
            try:
                t.eq(virtual_cam._load_pyvirtualcam().MARK, "from this PC", "the exe loads it from the PC's Python")
                t.eq(sys.path, old_path, "and no other package folder is added")
            finally:
                del sys.frozen
        finally:
            virtual_cam.importlib.util.find_spec = old_find
            virtual_cam._installed_site_dirs = old_dirs
            sys.modules.pop("pyvirtualcam", None)
            if kept is not None:
                sys.modules["pyvirtualcam"] = kept

    # 5. Installer optional add-on + uninstall support
    opt_cfg = registry.load(F.CODE / "config" / "install_optional.json")
    vcam_grp = next((g for g in opt_cfg.get("groups", []) if g.get("id") == "virtual-camera"), None)
    t.ok(vcam_grp is not None and "pyvirtualcam" in (vcam_grp.get("pip") or [])
         and vcam_grp.get("driver") == "virtual_cam",
         "virtual-camera optional add-on exists in config/install_optional.json")
    uninstall_ps1 = (F.CODE / "uninstall.ps1").read_text(encoding="utf-8")
    t.contains(uninstall_ps1, "com_dll", "uninstall.ps1 handles com_dll manifest entries")
    t.contains(uninstall_ps1, "regsvr32.exe", "uninstall.ps1 unregisters COM virtual camera DLLs")

    # 6. Driver helper command & manifest recording (isolated temp dir, no real regsvr32)
    with tempfile.TemporaryDirectory() as td:
        cmd_reg = virtual_cam_driver.regsvr32_command(Path(td) / "UnityCaptureFilter64.dll", unregister=False, elevated=True)
        cmd_unreg = virtual_cam_driver.regsvr32_command(Path(td) / "UnityCaptureFilter64.dll", unregister=True, elevated=True)
        t.ok("-Verb RunAs" in " ".join(cmd_reg) and "'/s'" in " ".join(cmd_reg),
             "register command uses normal Windows UAC prompt")
        t.ok("'/u'" in " ".join(cmd_unreg), "unregister command passes /u to regsvr32")

        # The question must never hold an unattended install (test PC, 2026-12-23: it waited 40 minutes).
        from types import SimpleNamespace

        from installer import steps
        from installer.system import Chooser

        class Keys(Chooser):
            def __init__(self, typed):
                self.typed = list(typed)

            def interactive(self):
                return True

            def _key(self, wait):
                if self.typed:
                    return self.typed.pop(0)
                time.sleep(wait)
                return None

        for typed, want in (("y\n", True), ("yes\n", True), ("n\n", False), ("\n", False), ("yx\n", False), ("yx\b\n", True)):
            t.eq(Keys(typed).confirm("Install?", 5), want, "driver question: %r" % typed)
        began = time.time()
        t.eq(Keys("").confirm("Install?", 1), False, "no answer means no")
        t.ok(time.time() - began < 4, "and the installer goes on by itself")
        for name in ("steps.py", "virtual_cam_driver.py", "system.py", "addons.py"):
            t.ok(not re.search(r"(?<![\w.])input\(", (F.CODE / "tools" / "installer" / name).read_text(encoding="utf-8")),
                 "%s asks nothing without a time limit" % name)
        if os.name == "nt":
            got, asked = [], []
            spec = {"windowsDrivers": {"unitycapture": {"url": "http://127.0.0.1:9/x.dll", "clsid": "{0-qc}", "installSubdir": "d"}}}

            def put(agree):
                return virtual_cam_driver.install(td, cfg=spec, ask=agree, runner=lambda cmd: True,
                                                  downloader=lambda url, dest: got.append(url))
            t.eq(put(lambda q: asked.append(q)), (False, virtual_cam_driver.DECLINED), "without a yes the driver is skipped")
            t.ok(asked and not got, "and nothing was downloaded")
            t.ok(put(lambda q: True)[0] and len(got) == 1, "a yes installs it")
            t.ok(put(None)[0] and len(asked) == 1, "MICE_OPTIONAL already is the yes")
            holder = steps.OptionalPackages.__new__(steps.OptionalPackages)
            holder.ctx = SimpleNamespace(venv_python="py", is_windows=True, ours=Path(td), manifest=None,
                                         opt=SimpleNamespace(optional=""), say=SimpleNamespace(lang="en"), chooser=Keys(""))
            holder.cfg = {"optionalAskSeconds": 0}
            old = virtual_cam_driver.driver_spec
            virtual_cam_driver.driver_spec = lambda cfg=None: spec["windowsDrivers"]["unitycapture"]
            try:
                t.eq(holder.install_group({"driver": "virtual_cam"}), None, "a skipped driver is not a failed install")
            finally:
                virtual_cam_driver.driver_spec = old

            # A repeat install must not skip an add-on whose driver is gone, and the
            # install command must call install() with the arguments it really takes.
            group = {"driver": "virtual_cam"}
            from unittest import mock
            for there in (False, True):
                with mock.patch.object(virtual_cam_driver, "clsid_registered", lambda clsid: there):
                    t.eq(holder.driver_ok(group), there, "a stamped add-on is skipped only with its driver there: %s" % there)
            fake = mock.create_autospec(virtual_cam_driver.install, return_value=(True, "ok"))
            with mock.patch.object(virtual_cam_driver, "install", fake):
                t.eq(virtual_cam_driver.main(["install", "--yes"]), 0, "the install command runs")
                t.ok(fake.call_args.kwargs.get("ask") is None, "--yes asks nothing")
                virtual_cam_driver.main(["install"])
                t.ok(callable(fake.call_args.kwargs.get("ask")), "without --yes the person is asked")

    # A registered driver whose file was removed is not a driver: the registry key
    # outlives an uninstall, and the camera it lists cannot be opened.
    if os.name == "nt":
        from unittest import mock

        def registered(dll):
            fake = mock.MagicMock()
            fake.QueryValueEx.return_value = (dll, 1)
            with mock.patch.dict(sys.modules, {"winreg": fake}):
                return (virtual_cam.VirtualCameraDetector._win_clsid_exists("{0-qc}"),
                        virtual_cam_driver.clsid_registered("{0-qc}"))
        t.eq(registered(sys.executable), (True, True), "a driver whose file is there counts, for the app and the installer")
        t.eq(registered(sys.executable + ".gone.dll"), (False, False), "a driver whose file is gone does not, so the installer registers it again")

    # 7. Hub endpoint GET /api/cameras/virtual + auth-gated POST /api/cameras/virtual
    import urllib.error
    import urllib.request

    base, main = F.start_hub()
    code, text = F.get(base + "/api/cameras/virtual")
    d = json.loads(text)
    t.ok(code == 200 and d.get("ok") is True and d.get("active") is False,
         "GET /api/cameras/virtual returns status (default OFF)", (code, d))
    req = urllib.request.Request(
        base + "/api/cameras/virtual",
        data=json.dumps({"dev": "cam:demo", "on": True}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=5)
        unauth_code = 200
    except urllib.error.HTTPError as e:
        unauth_code = e.code
    t.eq(unauth_code, 401, "POST /api/cameras/virtual requires login")

    # 8. Camera app UI + 4-language Help parity
    app_js = (F.CODE / "apps" / "camera" / "app.js").read_text(encoding="utf-8")
    t.contains(app_js, "/api/cameras/virtual", "camera app UI calls /api/cameras/virtual")
    for lang in ("en", "th", "zh", "ja"):
        h = (F.CODE / "apps" / "camera" / "help" / f"{lang}.html").read_text(encoding="utf-8")
        t.ok("Discord" in h and "MICE" in h, f"apps/camera/help/{lang}.html documents virtual camera with uppercase MICE")
