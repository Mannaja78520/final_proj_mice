"""Optional Windows IR camera reader via WinRT MediaFrameSourceGroup.

Reads Infrared (SourceKind == 2) streams that ffmpeg DirectShow cannot see
(verified 2026-12-02: laptop group 'FHD IR Camera', kind 2, 1 profile).
Silent no-op when winrt or an IR camera is missing, and never opens a camera
owned by another MICE peer or another Windows program.
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
import importlib
import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

try:
    import peers as _peers
except Exception:                                        # noqa: BLE001
    _peers = None

INFRARED_KIND = 2
_DEFAULT_START_SUCCESS = 0
_DEFAULT_EXCLUSIVE_MODE = 0
_DEFAULT_CPU_MEMORY = 1
_DEFAULT_VIDEO_STREAMING = 2
_DEFAULT_BUFFER_READ = 0
_DEFAULT_REALTIME_ACQ = 0
_POLL_STEP_S = 0.02


def _run_async(awaitable):
    """Run a WinRT IAsyncOperation or coroutine from synchronous code."""
    async def _wrap():
        return await awaitable

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_wrap())
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, _wrap()).result()


def _safe_close(obj):
    if obj is None:
        return
    close = getattr(obj, "close", None)
    if callable(close):
        try:
            close()
        except Exception:                                # noqa: BLE001
            pass


@dataclass(frozen=True)
class IrSource:
    """One Infrared MediaFrame source discovered via WinRT."""

    group_id: str
    source_id: str
    display_name: str
    source_kind: int = INFRARED_KIND
    profiles: int = 0
    device_id: str = ""
    width: int = 0
    height: int = 0

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class IrFrame:
    """One captured IR frame in CPU memory."""

    source_id: str
    display_name: str
    width: int
    height: int
    pixel_format: str
    stride: int
    data: bytes
    timestamp: float

    def to_dict(self, include_data=False):
        out = {
            "source_id": self.source_id,
            "display_name": self.display_name,
            "width": self.width,
            "height": self.height,
            "pixel_format": self.pixel_format,
            "stride": self.stride,
            "byte_length": len(self.data),
            "timestamp": self.timestamp,
        }
        if include_data:
            out["data"] = self.data
        return out


class IrOwnershipGuard:
    """Refuses to open an IR camera owned by another program or MICE peer."""

    def __init__(self, owner_check=None, claim_fn=None, release_fn=None,
                 port=None, external_busy_check=None):
        self.owner_check = owner_check if owner_check is not None else (
            _peers.camera_owner if _peers is not None else None
        )
        self.claim_fn = claim_fn if claim_fn is not None else (
            _peers.claim_camera if _peers is not None else None
        )
        self.release_fn = release_fn if release_fn is not None else (
            _peers.release_camera if _peers is not None else None
        )
        self.port = port
        self.external_busy_check = external_busy_check
        self._claimed_dev = ""

    @staticmethod
    def candidate_devs(source):
        devs = []
        for prefix, val in (
            ("ir:", source.display_name),
            ("ir:", source.group_id),
            ("pc:", source.display_name),
        ):
            text = (val or "").strip()
            if text:
                key = prefix + text
                if key not in devs:
                    devs.append(key)
        return devs

    def owner_of(self, source):
        if callable(self.external_busy_check):
            try:
                if self.external_busy_check(source):
                    return {"external": True, "reason": "owned by another program"}
            except Exception:                            # noqa: BLE001
                return {"external": True, "reason": "ownership check failed"}
        if not callable(self.owner_check):
            return None
        for dev in self.candidate_devs(source):
            try:
                owner = self.owner_check(dev, my_port=self.port)
            except TypeError:
                owner = self.owner_check(dev)
            except Exception:                            # noqa: BLE001
                continue
            if owner:
                return owner
        return None

    def claim(self, source):
        if self.owner_of(source):
            return False, "camera is owned by another program"
        if self.port is not None and callable(self.claim_fn):
            key = "ir:" + ((source.display_name or source.group_id).strip() or "default")
            try:
                mine, _owner = self.claim_fn(key, self.port)
            except Exception:                            # noqa: BLE001
                return False, "camera claim failed"
            if not mine:
                return False, "camera is owned by another MICE program"
            self._claimed_dev = key
        return True, ""

    def release(self):
        if self._claimed_dev and self.port is not None and callable(self.release_fn):
            try:
                self.release_fn(self._claimed_dev, self.port)
            except Exception:                            # noqa: BLE001
                pass
        self._claimed_dev = ""


class WinRtIrBackend:
    """Lazy WinRT backend wrapping MediaFrameSourceGroup and MediaCapture."""

    def __init__(self, importer=None):
        self._importer = importer or importlib.import_module
        self._mods = None
        self._loaded = False

    def _load(self):
        if self._loaded:
            return self._mods
        self._loaded = True
        try:
            frames = self._importer("winrt.windows.media.capture.frames")
            capture = self._importer("winrt.windows.media.capture")
            try:
                imaging = self._importer("winrt.windows.graphics.imaging")
            except Exception:                            # noqa: BLE001
                imaging = None
            self._mods = (frames, capture, imaging)
        except Exception:                                # noqa: BLE001
            self._mods = None
        return self._mods

    def available(self):
        return self._load() is not None

    def _profile_meta(self, info, capture_mod):
        descs = getattr(info, "video_profile_media_description", None)
        if descs:
            try:
                items = list(descs)
                first = items[0] if items else None
                return (
                    len(items),
                    int(getattr(first, "width", 0) or 0),
                    int(getattr(first, "height", 0) or 0),
                )
            except Exception:                            # noqa: BLE001
                pass
        dev = getattr(info, "device_information", None)
        dev_id = str(getattr(dev, "id", "") or "")
        if dev_id:
            try:
                profs = capture_mod.MediaCapture.find_all_video_profiles(dev_id)
                return len(list(profs)), 0, 0
            except Exception:                            # noqa: BLE001
                pass
        return 0, 0, 0

    def list_sources(self):
        mods = self._load()
        if not mods:
            return []
        frames_mod, capture_mod, _imaging = mods
        ir_kind = int(getattr(
            getattr(frames_mod, "MediaFrameSourceKind", None),
            "INFRARED",
            INFRARED_KIND,
        ))
        groups = _run_async(frames_mod.MediaFrameSourceGroup.find_all_async())
        out = []
        seen = set()
        for group in groups or ():
            gid = str(getattr(group, "id", "") or "")
            gname = str(getattr(group, "display_name", "") or "")
            for info in getattr(group, "source_infos", None) or ():
                try:
                    kind = int(getattr(info, "source_kind", -1))
                except (TypeError, ValueError):
                    continue
                if kind != ir_kind:
                    continue
                sid = str(getattr(info, "id", "") or "")
                key = (gid, sid)
                if key in seen:
                    continue
                seen.add(key)
                dev = getattr(info, "device_information", None)
                dev_id = str(getattr(dev, "id", "") or "")
                profiles, width, height = self._profile_meta(info, capture_mod)
                out.append(IrSource(
                    group_id=gid,
                    source_id=sid,
                    display_name=gname or str(getattr(dev, "name", "") or sid),
                    source_kind=kind,
                    profiles=profiles,
                    device_id=dev_id,
                    width=width,
                    height=height,
                ))
        return out

    def open_reader(self, source):
        mods = self._load()
        if not mods:
            return None, "winrt unavailable"
        frames_mod, capture_mod, _imaging = mods
        groups = _run_async(frames_mod.MediaFrameSourceGroup.find_all_async())
        target = next(
            (g for g in (groups or ()) if str(getattr(g, "id", "")) == source.group_id),
            None,
        )
        if target is None:
            return None, "IR source group not found"

        settings = capture_mod.MediaCaptureInitializationSettings()
        settings.source_group = target
        # Exclusive control makes Windows refuse if another program owns the camera.
        settings.sharing_mode = getattr(
            getattr(capture_mod, "MediaCaptureSharingMode", None),
            "EXCLUSIVE_CONTROL",
            _DEFAULT_EXCLUSIVE_MODE,
        )
        settings.memory_preference = getattr(
            getattr(capture_mod, "MediaCaptureMemoryPreference", None),
            "CPU",
            _DEFAULT_CPU_MEMORY,
        )
        settings.streaming_capture_mode = getattr(
            getattr(capture_mod, "StreamingCaptureMode", None),
            "VIDEO",
            _DEFAULT_VIDEO_STREAMING,
        )

        capture = capture_mod.MediaCapture()
        reader = None
        try:
            _run_async(capture.initialize_async(settings))
            frame_sources = getattr(capture, "frame_sources", None) or {}
            fsrc = frame_sources.get(source.source_id) if hasattr(frame_sources, "get") else None
            if fsrc is None:
                try:
                    fsrc = frame_sources[source.source_id]
                except Exception:                        # noqa: BLE001
                    fsrc = None
            if fsrc is None:
                _safe_close(capture)
                return None, "IR frame source unavailable"
            reader = _run_async(capture.create_frame_reader_async(fsrc))
            acq = getattr(frames_mod, "MediaFrameReaderAcquisitionMode", None)
            if acq is not None and hasattr(reader, "acquisition_mode"):
                reader.acquisition_mode = getattr(acq, "REALTIME", _DEFAULT_REALTIME_ACQ)
            status = _run_async(reader.start_async())
            ok_code = int(getattr(
                getattr(frames_mod, "MediaFrameReaderStartStatus", None),
                "SUCCESS",
                _DEFAULT_START_SUCCESS,
            ))
            if int(status) != ok_code:
                self.close_reader({"capture": capture, "reader": reader})
                return None, "camera busy or start refused (%s)" % status
            return {"capture": capture, "reader": reader, "source": source}, ""
        except Exception as exc:                         # noqa: BLE001
            self.close_reader({"capture": capture, "reader": reader})
            return None, "open refused (%s)" % type(exc).__name__

    def acquire_frame(self, session, timeout_s=2.0):
        mods = self._load()
        if not mods or not session:
            return None
        _frames_mod, _capture_mod, imaging_mod = mods
        reader = session.get("reader")
        source = session.get("source")
        if reader is None or source is None:
            return None
        read_mode = getattr(
            getattr(imaging_mod, "BitmapBufferAccessMode", None),
            "READ",
            _DEFAULT_BUFFER_READ,
        )
        deadline = time.monotonic() + max(0.05, float(timeout_s or 2.0))
        while True:
            frame = reader.try_acquire_latest_frame()
            if frame is not None:
                return self._extract_frame(frame, source, read_mode)
            if time.monotonic() >= deadline:
                return None
            time.sleep(_POLL_STEP_S)

    @staticmethod
    def _extract_frame(frame, source, read_mode):
        sb = None
        buf = None
        ref = None
        try:
            vmf = getattr(frame, "video_media_frame", None)
            sb = getattr(vmf, "software_bitmap", None) if vmf is not None else None
            if sb is None:
                return None
            width = int(getattr(sb, "pixel_width", 0) or 0)
            height = int(getattr(sb, "pixel_height", 0) or 0)
            fmt = str(getattr(sb, "bitmap_pixel_format", "unknown"))
            buf = sb.lock_buffer(read_mode)
            stride = 0
            try:
                stride = int(buf.get_plane_description(0).stride)
            except Exception:                            # noqa: BLE001
                stride = 0
            ref = buf.create_reference()
            mv = memoryview(ref)
            try:
                raw = bytes(mv)
            finally:
                mv.release()
            if not stride and height > 0:
                stride = len(raw) // height
            return IrFrame(
                source_id=source.source_id,
                display_name=source.display_name,
                width=width,
                height=height,
                pixel_format=fmt,
                stride=stride,
                data=raw,
                timestamp=time.time(),
            )
        finally:
            _safe_close(ref)
            _safe_close(buf)
            _safe_close(sb)
            _safe_close(frame)

    def close_reader(self, session):
        if not session:
            return
        reader = session.get("reader")
        capture = session.get("capture")
        if reader is not None:
            try:
                _run_async(reader.stop_async())
            except Exception:                            # noqa: BLE001
                pass
            _safe_close(reader)
        _safe_close(capture)


class IrCameraReader:
    """Silent-no-op WinRT IR stream reader with ownership protection."""

    def __init__(self, backend=None, guard=None, owner_check=None,
                 claim_fn=None, release_fn=None, port=None,
                 external_busy_check=None, timeout_s=2.0):
        self.backend = backend if backend is not None else WinRtIrBackend()
        self.guard = guard if guard is not None else IrOwnershipGuard(
            owner_check=owner_check,
            claim_fn=claim_fn,
            release_fn=release_fn,
            port=port,
            external_busy_check=external_busy_check,
        )
        self.timeout_s = float(timeout_s)
        self._session = None
        self._source = None
        self.last_status = "idle"
        self.last_reason = ""

    @property
    def is_open(self):
        return self._session is not None

    @property
    def active_source(self):
        return self._source

    def available(self):
        try:
            return bool(self.backend.available())
        except Exception:                                # noqa: BLE001
            return False

    def list_sources(self):
        """Return Infrared (SourceKind == 2) sources, or [] when missing."""
        if not self.available():
            self.last_status = "unavailable"
            self.last_reason = "winrt unavailable"
            return []
        try:
            items = [
                src for src in (self.backend.list_sources() or [])
                if int(src.source_kind) == INFRARED_KIND
            ]
            self.last_status = "ready" if items else "no_ir"
            self.last_reason = "" if items else "no IR camera found"
            return items
        except Exception as exc:                         # noqa: BLE001
            self.last_status = "unavailable"
            self.last_reason = type(exc).__name__
            return []

    def pick_source(self, name=None):
        sources = self.list_sources()
        if not sources:
            return None
        if not name:
            return sources[0]
        needle = str(name).strip().lower()
        for src in sources:
            if (src.display_name.lower() == needle
                    or src.group_id.lower() == needle
                    or src.source_id.lower() == needle):
                return src
        for src in sources:
            if needle in src.display_name.lower() or needle in src.group_id.lower():
                return src
        return None

    def is_busy(self, source):
        return self.guard.owner_of(source) is not None

    def open(self, source=None, name=None):
        """Open an IR source unless winrt/IR is missing or another app owns it."""
        if self.is_open:
            self.close()
        if not self.available():
            self.last_status = "unavailable"
            self.last_reason = "winrt unavailable"
            return False
        chosen = source if isinstance(source, IrSource) else self.pick_source(name=name)
        if chosen is None or int(chosen.source_kind) != INFRARED_KIND:
            self.last_status = "no_ir"
            self.last_reason = "no IR source available"
            return False
        claimed, why = self.guard.claim(chosen)
        if not claimed:
            self.last_status = "busy"
            self.last_reason = why
            return False
        try:
            session, err = self.backend.open_reader(chosen)
        except Exception as exc:                         # noqa: BLE001
            session, err = None, type(exc).__name__
        if not session:
            self.guard.release()
            self.last_status = "busy" if "busy" in (err or "").lower() else "unavailable"
            self.last_reason = err or "open failed"
            return False
        self._session = session
        self._source = chosen
        self.last_status = "open"
        self.last_reason = ""
        return True

    def grab(self, timeout_s=None):
        """Grab one IrFrame from the open IR reader, or None silently."""
        if not self.is_open:
            return None
        wait = self.timeout_s if timeout_s is None else float(timeout_s)
        try:
            frame = self.backend.acquire_frame(self._session, timeout_s=wait)
            if frame is None:
                self.last_status = "timeout"
                self.last_reason = "no IR frame before timeout"
            else:
                self.last_status = "ok"
                self.last_reason = ""
            return frame
        except Exception as exc:                         # noqa: BLE001
            self.last_status = "error"
            self.last_reason = type(exc).__name__
            return None

    def grab_lit(self, frames=6, timeout_s=None):
        """Brightest of `frames` consecutive IR frames, or None silently.

        Measured on a real Logitech BRIO 2026-12-02: its IR emitter strobes, every other frame is lit
        (max pixel ~250) and the frames in between are dark (max ~5-13). A face finder wants the lit one.
        """
        best, best_mean = None, -1.0
        for _ in range(max(1, int(frames))):
            frame = self.grab(timeout_s=timeout_s)
            if frame is None:
                continue
            data = frame.data
            mean = sum(data[::61]) / max(1, len(data[::61]))
            if mean > best_mean:
                best, best_mean = frame, mean
        return best

    def grab_once(self, source=None, name=None, timeout_s=None):
        """Open, grab a single IR frame, and release immediately."""
        if not self.open(source=source, name=name):
            return None
        try:
            return self.grab(timeout_s=timeout_s)
        finally:
            self.close()

    def close(self):
        session = self._session
        self._session = None
        self._source = None
        if session is not None:
            try:
                self.backend.close_reader(session)
            except Exception:                            # noqa: BLE001
                pass
        self.guard.release()
        if self.last_status == "open":
            self.last_status = "idle"

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


def list_sources(backend=None):
    """Convenience helper returning discovered Infrared sources (or [])."""
    return IrCameraReader(backend=backend).list_sources()
