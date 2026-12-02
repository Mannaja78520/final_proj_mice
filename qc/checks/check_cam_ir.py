"""Optional WinRT IR camera reader skips silently when missing or owned.

Verifies main_python/cam_ir.py against fake WinRT MediaFrameSourceGroup
objects matching the laptop probe (group 'FHD IR Camera', SourceKind=2
Infrared, 1 profile) plus missing-winrt, color-only, peer-owned, and
OS-busy cases without touching real hardware.
"""
import asyncio
import sys
import types

import qc as F

AREA = "hub"
TITLE = "optional WinRT IR camera reader skips silently when missing or owned"
SLOW = False

sys.path.insert(0, str(F.CODE / "main_python"))
import cam_ir as M  # noqa: E402


class _Awaitable:
    """Minimal stand-in for a WinRT IAsyncOperation."""

    def __init__(self, value=None, error=None):
        self._value = value
        self._error = error

    def __await__(self):
        async def _go():
            if self._error is not None:
                raise self._error
            return self._value
        return _go().__await__()


class _FakeRef(bytearray):
    def __new__(cls, _payload, _log):
        return super().__new__(cls)

    def __init__(self, payload, log):
        super().__init__(payload)
        self._log = log

    def close(self):
        self._log.append("ref.close")


class _FakeBuf:
    def __init__(self, payload, stride, log):
        self._payload = payload
        self._stride = stride
        self._log = log

    def get_plane_description(self, _idx):
        return types.SimpleNamespace(stride=self._stride)

    def create_reference(self):
        return _FakeRef(self._payload, self._log)

    def close(self):
        self._log.append("buf.close")


class _FakeBitmap:
    def __init__(self, width, height, payload, log):
        self.pixel_width = width
        self.pixel_height = height
        self.bitmap_pixel_format = "GRAY8"
        self._payload = payload
        self._log = log

    def lock_buffer(self, _mode):
        return _FakeBuf(self._payload, self.pixel_width, self._log)

    def close(self):
        self._log.append("sb.close")


class _FakeFrame:
    def __init__(self, bitmap, log):
        self.video_media_frame = types.SimpleNamespace(software_bitmap=bitmap)
        self._log = log

    def close(self):
        self._log.append("frame.close")


def _make_fake_winrt(groups, *, start_status=0, init_error=None, frame_bytes=b"\x10\x20\x30\x40"):
    log = []

    class MediaFrameSourceKind:
        COLOR = 1
        INFRARED = 2

    class MediaFrameReaderStartStatus:
        SUCCESS = 0
        DEVICE_NOT_AVAILABLE = 2
        EXCLUSIVE_CONTROL_NOT_AVAILABLE = 4

    class MediaFrameReaderAcquisitionMode:
        REALTIME = 0

    class MediaCaptureSharingMode:
        EXCLUSIVE_CONTROL = 0
        SHARED_READ_ONLY = 1

    class MediaCaptureMemoryPreference:
        AUTO = 0
        CPU = 1

    class StreamingCaptureMode:
        AUDIO_AND_VIDEO = 0
        AUDIO = 1
        VIDEO = 2

    class BitmapBufferAccessMode:
        READ = 0

    class MediaFrameSourceGroup:
        @staticmethod
        def find_all_async():
            log.append("find_all")
            return _Awaitable(groups)

    class MediaCaptureInitializationSettings:
        def __init__(self):
            self.source_group = None
            self.sharing_mode = None
            self.memory_preference = None
            self.streaming_capture_mode = None

    class _FakeReader:
        def __init__(self):
            self.acquisition_mode = None
            self._sent = False

        def start_async(self):
            log.append("reader.start")
            return _Awaitable(start_status)

        def try_acquire_latest_frame(self):
            if self._sent or frame_bytes is None:
                return None
            self._sent = True
            return _FakeFrame(_FakeBitmap(2, 2, frame_bytes, log), log)

        def stop_async(self):
            log.append("reader.stop")
            return _Awaitable(None)

        def close(self):
            log.append("reader.close")

    class MediaCapture:
        @staticmethod
        def find_all_video_profiles(_dev_id):
            return [object()]

        def __init__(self):
            self.frame_sources = {}
            self.settings = None

        def initialize_async(self, settings):
            self.settings = settings
            log.append(("capture.init", settings.sharing_mode,
                        settings.memory_preference, settings.streaming_capture_mode))
            if init_error is not None:
                return _Awaitable(error=init_error)
            for info in settings.source_group.source_infos:
                self.frame_sources[info.id] = info
            return _Awaitable(None)

        def create_frame_reader_async(self, _src):
            log.append("capture.create_reader")
            return _Awaitable(_FakeReader())

        def close(self):
            log.append("capture.close")

    frames_mod = types.SimpleNamespace(
        MediaFrameSourceGroup=MediaFrameSourceGroup,
        MediaFrameSourceKind=MediaFrameSourceKind,
        MediaFrameReaderStartStatus=MediaFrameReaderStartStatus,
        MediaFrameReaderAcquisitionMode=MediaFrameReaderAcquisitionMode,
    )
    capture_mod = types.SimpleNamespace(
        MediaCapture=MediaCapture,
        MediaCaptureInitializationSettings=MediaCaptureInitializationSettings,
        MediaCaptureSharingMode=MediaCaptureSharingMode,
        MediaCaptureMemoryPreference=MediaCaptureMemoryPreference,
        StreamingCaptureMode=StreamingCaptureMode,
    )
    imaging_mod = types.SimpleNamespace(BitmapBufferAccessMode=BitmapBufferAccessMode)
    table = {
        "winrt.windows.media.capture.frames": frames_mod,
        "winrt.windows.media.capture": capture_mod,
        "winrt.windows.graphics.imaging": imaging_mod,
    }

    def importer(name):
        if name not in table:
            raise ImportError(name)
        return table[name]

    return importer, log


def _laptop_groups():
    ir_info = types.SimpleNamespace(
        id="src-ir-1",
        source_kind=2,
        device_information=types.SimpleNamespace(id="dev-ir-1", name="FHD IR Camera"),
        video_profile_media_description=[types.SimpleNamespace(width=640, height=360)],
    )
    color_info = types.SimpleNamespace(
        id="src-color-1",
        source_kind=1,
        device_information=types.SimpleNamespace(id="dev-rgb-1", name="FHD Camera"),
        video_profile_media_description=[types.SimpleNamespace(width=1920, height=1080)],
    )
    return [
        types.SimpleNamespace(id="grp-rgb", display_name="FHD Camera", source_infos=[color_info]),
        types.SimpleNamespace(id="grp-ir", display_name="FHD IR Camera", source_infos=[ir_info]),
    ]


def run(t):
    # 1. Silent no-op when winrt packages are missing.
    def no_winrt(name):
        raise ImportError("No module named %s" % name)

    missing_reader = M.IrCameraReader(backend=M.WinRtIrBackend(importer=no_winrt))
    t.eq(missing_reader.available(), False, "missing winrt reports unavailable")
    t.eq(missing_reader.list_sources(), [], "missing winrt lists no IR sources silently")
    t.eq(missing_reader.open(), False, "missing winrt open returns False silently")
    t.eq(missing_reader.grab_once(), None, "missing winrt grab_once returns None silently")

    # 2. Discovers laptop-shaped IR group (kind=2, 1 profile) and skips color (kind=1).
    importer, log = _make_fake_winrt(_laptop_groups())
    reader = M.IrCameraReader(
        backend=M.WinRtIrBackend(importer=importer),
        owner_check=lambda _dev, my_port=None: None,
    )
    t.eq(reader.available(), True, "available True when winrt modules load")
    sources = reader.list_sources()
    t.eq(len(sources), 1, "only Infrared (SourceKind=2) sources are listed")
    if sources:
        t.eq(sources[0].display_name, "FHD IR Camera", "laptop IR group name preserved")
        t.eq(sources[0].source_kind, M.INFRARED_KIND, "source kind is Infrared=2")
        t.eq(sources[0].profiles, 1, "IR profile count preserved")
        t.eq((sources[0].width, sources[0].height), (640, 360), "IR profile dimensions preserved")

    # Module-level helper works too.
    t.eq(len(M.list_sources(backend=M.WinRtIrBackend(importer=importer))), 1,
         "module-level list_sources() returns IR sources")

    # 3. Grabbing a frame uses EXCLUSIVE_CONTROL + CPU + VIDEO and closes handles.
    frame = reader.grab_once(name="FHD IR Camera", timeout_s=0.5)
    t.ok(frame is not None, "grab_once returns an IrFrame", reader.last_reason)
    if frame is not None:
        t.eq((frame.width, frame.height, frame.stride), (2, 2, 2), "frame geometry matches")
        t.eq(frame.data, b"\x10\x20\x30\x40", "raw IR frame bytes preserved")
        t.eq(frame.display_name, "FHD IR Camera", "frame carries source display_name")
    t.ok(("capture.init", 0, 1, 2) in log,
         "MediaCapture opens with EXCLUSIVE_CONTROL(0), CPU(1), VIDEO(2)", log)
    for closed in ("ref.close", "buf.close", "sb.close", "frame.close",
                   "reader.stop", "reader.close", "capture.close"):
        t.ok(closed in log, "WinRT resource %s is released" % closed, log)
    t.eq(reader.is_open, False, "grab_once closes session after capture")

    # 4. Silent no-op when only color cameras exist (no IR camera on PC).
    color_only = [_laptop_groups()[0]]
    imp_no_ir, log_no_ir = _make_fake_winrt(color_only)
    no_ir = M.IrCameraReader(
        backend=M.WinRtIrBackend(importer=imp_no_ir),
        owner_check=lambda _dev, my_port=None: None,
    )
    t.eq(no_ir.list_sources(), [], "color-only PC lists zero IR sources")
    t.eq(no_ir.grab_once(), None, "color-only PC grab_once returns None silently")
    t.ok(not any(isinstance(x, tuple) and x[0] == "capture.init" for x in log_no_ir),
         "color-only PC never initializes MediaCapture", log_no_ir)

    # 5. Never opens a camera owned by another MICE peer or external program.
    imp_owned, log_owned = _make_fake_winrt(_laptop_groups())
    owned_reader = M.IrCameraReader(
        backend=M.WinRtIrBackend(importer=imp_owned),
        owner_check=lambda dev, my_port=None: {"port": 9999} if dev == "ir:FHD IR Camera" else None,
    )
    t.eq(owned_reader.is_busy(sources[0]), True, "peer-owned IR camera reported busy")
    t.eq(owned_reader.open(name="FHD IR Camera"), False,
         "refuses to open IR camera owned by another MICE peer")
    t.eq(owned_reader.last_status, "busy", "peer-owned status is busy")
    t.ok(not any(isinstance(x, tuple) and x[0] == "capture.init" for x in log_owned),
         "MediaCapture is NEVER initialized when another peer owns the camera", log_owned)

    # 6. WinRT busy / exclusive-control refusal releases claim and closes cleanly.
    claims = []
    releases = []
    imp_busy, log_busy = _make_fake_winrt(_laptop_groups(), start_status=4)
    busy_reader = M.IrCameraReader(
        backend=M.WinRtIrBackend(importer=imp_busy),
        owner_check=lambda _dev, my_port=None: None,
        claim_fn=lambda dev, port: (claims.append((dev, port)) or True, None),
        release_fn=lambda dev, port: releases.append((dev, port)),
        port=8642,
    )
    t.eq(busy_reader.open(name="FHD IR Camera"), False,
         "WinRT EXCLUSIVE_CONTROL_NOT_AVAILABLE refuses open cleanly")
    t.eq(busy_reader.last_status, "busy", "WinRT busy status recorded")
    t.eq(claims, [("ir:FHD IR Camera", 8642)], "claim acquired before WinRT open")
    t.eq(releases, [("ir:FHD IR Camera", 8642)], "claim released after WinRT busy refusal")
    t.ok("capture.close" in log_busy, "MediaCapture closed after busy refusal", log_busy)

    # 7. Calling from inside a running asyncio event loop succeeds cleanly.
    imp_loop, _ = _make_fake_winrt(_laptop_groups())
    loop_reader = M.IrCameraReader(
        backend=M.WinRtIrBackend(importer=imp_loop),
        owner_check=lambda _dev, my_port=None: None,
    )

    async def _inside_loop():
        return loop_reader.list_sources()

    got_loop = asyncio.run(_inside_loop())
    t.eq(len(got_loop), 1, "list_sources works even inside a running asyncio event loop")

    # 8. IrCameraReader.list_sources filters out non-IR sources returned by a backend.
    class _MixedBackend:
        def available(self):
            return True

        def list_sources(self):
            return [
                M.IrSource(group_id="g-rgb", source_id="s-rgb", display_name="Color Cam", source_kind=1),
                M.IrSource(group_id="g-ir", source_id="s-ir", display_name="IR Cam", source_kind=2),
            ]

    mixed_sources = M.IrCameraReader(backend=_MixedBackend()).list_sources()
    t.eq(len(mixed_sources), 1, "IrCameraReader.list_sources keeps only Infrared (kind=2)")
    if mixed_sources:
        t.eq(mixed_sources[0].source_kind, M.INFRARED_KIND, "mixed-backend result has source_kind=2")
        t.eq(mixed_sources[0].source_id, "s-ir", "mixed-backend result is the IR source")

    # 6. Strobing emitter (real BRIO 2026-12-02: lit frame max ~250, frames between max ~5-13):
    # grab_lit returns the bright frame, not whichever arrives first.
    class _StrobeBackend:
        def __init__(self):
            self.n = 0

        def available(self):
            return True

        def list_sources(self):
            return [M.IrSource(group_id="g", source_id="s", display_name="BRIO IR", source_kind=2)]

        def open_reader(self, _src):
            return "sess", ""

        def acquire_frame(self, _sess, timeout_s=1.0):
            self.n += 1
            lit = self.n % 2 == 0
            data = bytes([250] * 16) if lit else bytes([5] * 16)
            return M.IrFrame(source_id="s", display_name="BRIO IR", width=4, height=4, pixel_format="gray8",
                             stride=4, data=data, timestamp=float(self.n))

        def close_reader(self, _sess):
            pass

    strobe = M.IrCameraReader(backend=_StrobeBackend(), owner_check=lambda _dev, my_port=None: None)
    t.ok(strobe.open(name="BRIO IR"), "strobe reader opens", strobe.last_reason)
    lit_frame = strobe.grab_lit(frames=4)
    t.ok(lit_frame is not None and lit_frame.data[0] == 250, "grab_lit returns the lit frame of a strobing emitter",
         None if lit_frame is None else lit_frame.data[:2])
    strobe.close()
