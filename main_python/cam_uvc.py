"""DirectShow UVC control applier for Windows PC cameras.

Applies planned UVC controls (``CapturePlan.uvc_controls``) through DirectShow
``IAMCameraControl`` and ``IAMVideoProcAmp`` using ``comtypes`` + ``pygrabber``.
Property ids, flag constants, and Logitech BRIO Extension Unit (XU) lab-item
stubs all live in ``config/camera_profiles.json`` — nothing is hardcoded here.

Silently skips when non-Windows, when COM/pygrabber is unavailable, when a
camera lacks a control (e.g. zoom/pan/tilt/focus on laptop FHD Camera), or
when a control is a lab-item XU stub. Logs read-back values and never raises
into the hub.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import threading

try:
    from . import cam_caps, cam_xu
except ImportError:
    import cam_caps
    import cam_xu

_LOG = logging.getLogger("mice.cam_uvc")

_IID_IAM_CAMERA_CONTROL = "{C6E13370-30AC-11d0-A18C-00A0C9118956}"
_IID_IAM_VIDEO_PROC_AMP = "{C6E13360-30AC-11d0-A18C-00A0C9118956}"


@dataclass(frozen=True)
class UvcRange:
    """Range and capability flags reported by DirectShow GetRange()."""

    min_val: int
    max_val: int
    step: int
    default: int
    caps_flags: int

    def clamp_and_snap(self, value):
        v = max(self.min_val, min(self.max_val, int(value)))
        step = max(1, int(self.step or 1))
        offset = v - self.min_val
        snapped = self.min_val + int(round(offset / float(step))) * step
        return max(self.min_val, min(self.max_val, snapped))

    def resolve(self, spec, auto_flag=1, manual_flag=2):
        """Turn a profile control spec into (value, flags) valid for this range."""
        if not isinstance(spec, dict):
            return self.clamp_and_snap(spec), manual_flag
        if spec.get("auto") is True:
            if self.caps_flags & auto_flag:
                return self.default, auto_flag
            return self.default, manual_flag
        mode = str(spec.get("mode") or "").lower()
        if mode == "min":
            return self.min_val, manual_flag
        if mode == "max":
            return self.max_val, manual_flag
        if mode == "center":
            mid = int(round((self.min_val + self.max_val) / 2.0))
            return self.clamp_and_snap(mid), manual_flag
        if mode == "default":
            return self.default, manual_flag
        if "value" in spec and spec["value"] is not None:
            return self.clamp_and_snap(spec["value"]), manual_flag
        return self.default, manual_flag


@dataclass(frozen=True)
class UvcResult:
    """Outcome of applying one UVC control (with read-back when applied)."""

    control: str
    applied: bool
    requested: object
    set_value: object = None
    set_flags: object = None
    readback_value: object = None
    readback_flags: object = None
    reason: str = ""


def _build_dshow_interfaces():
    """Define DirectShow IAMCameraControl and IAMVideoProcAmp comtypes interfaces."""
    from ctypes import POINTER, c_long
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

    def _methods():
        return [
            COMMETHOD(
                [], HRESULT, "GetRange",
                (["in"], c_long, "Property"),
                (["out"], POINTER(c_long), "pMin"),
                (["out"], POINTER(c_long), "pMax"),
                (["out"], POINTER(c_long), "pSteppingDelta"),
                (["out"], POINTER(c_long), "pDefault"),
                (["out"], POINTER(c_long), "pCapsFlags"),
            ),
            COMMETHOD(
                [], HRESULT, "Set",
                (["in"], c_long, "Property"),
                (["in"], c_long, "lValue"),
                (["in"], c_long, "Flags"),
            ),
            COMMETHOD(
                [], HRESULT, "Get",
                (["in"], c_long, "Property"),
                (["out"], POINTER(c_long), "lValue"),
                (["out"], POINTER(c_long), "Flags"),
            ),
        ]

    class IAMCameraControl(IUnknown):
        _iid_ = GUID(_IID_IAM_CAMERA_CONTROL)
        _methods_ = _methods()

    class IAMVideoProcAmp(IUnknown):
        _iid_ = GUID(_IID_IAM_VIDEO_PROC_AMP)
        _methods_ = _methods()

    return {
        "IAMCameraControl": IAMCameraControl,
        "IAMVideoProcAmp": IAMVideoProcAmp,
    }


class DirectShowUvcBackend:
    """Windows DirectShow backend backed by comtypes + pygrabber."""

    def __init__(self):
        self._ifaces = None

    def available(self):
        if os.name != "nt":
            return False
        try:
            import comtypes                                  # noqa: F401
            import pygrabber.dshow_graph                     # noqa: F401
            return True
        except Exception:                                    # noqa: BLE001
            return False

    def _interfaces(self):
        if self._ifaces is None:
            self._ifaces = _build_dshow_interfaces()
        return self._ifaces

    @contextmanager
    def open_device(self, device_name):
        """Yield {interface_name: com_ptr} for `device_name`, or None if unavailable."""
        if not device_name or not self.available():
            yield None
            return
        import comtypes
        from pygrabber.dshow_graph import SystemDeviceEnum
        from pygrabber.dshow_ids import DeviceCategories

        co_inited = False
        try:
            comtypes.CoInitialize()
            co_inited = True
        except OSError:
            co_inited = False

        enum = base_filter = ifaces = None
        try:
            enum = SystemDeviceEnum()
            names = enum.get_available_filters(DeviceCategories.VideoInputDevice)
            if device_name not in names:
                yield None
                return
            idx = names.index(device_name)
            base_filter, _ = enum.get_filter_by_index(DeviceCategories.VideoInputDevice, idx)
            ifaces = {}
            for key, cls in self._interfaces().items():
                try:
                    ifaces[key] = base_filter.QueryInterface(cls)
                except Exception:                            # noqa: BLE001
                    ifaces[key] = None
            yield ifaces
        except Exception:                                    # noqa: BLE001
            yield None
        finally:
            # A pointer let go after CoUninitialize calls into an unloaded driver
            # DLL: access violation, the whole hub gone (2026-12-24).
            if ifaces:
                ifaces.clear()
            enum = base_filter = None
            if co_inited:
                try:
                    comtypes.CoUninitialize()
                except Exception:                            # noqa: BLE001
                    pass

    def get_range(self, handle, interface_name, prop_id):
        iface = (handle or {}).get(interface_name)
        if iface is None:
            return None
        try:
            mn, mx, step, default, caps = iface.GetRange(int(prop_id))
            return UvcRange(int(mn), int(mx), int(step), int(default), int(caps))
        except Exception:                                    # noqa: BLE001
            return None

    def set_value(self, handle, interface_name, prop_id, value, flags):
        iface = (handle or {}).get(interface_name)
        if iface is None:
            return False
        try:
            iface.Set(int(prop_id), int(value), int(flags))
            return True
        except Exception:                                    # noqa: BLE001
            return False

    def get_value(self, handle, interface_name, prop_id):
        iface = (handle or {}).get(interface_name)
        if iface is None:
            return None
        try:
            val, flags = iface.Get(int(prop_id))
            return int(val), int(flags)
        except Exception:                                    # noqa: BLE001
            return None


class UvcControls:
    """Applies CapturePlan UVC controls via DirectShow without ever raising.

    Edit ``config/camera_profiles.json`` (``uvcControls``, ``uvcFlags``,
    ``uvcLabStubs``) to add or change controls with no Python edit.
    """

    def __init__(self, profiles=None, backend=None, log_fn=None, xu_backend=None):
        self.profiles = profiles if isinstance(profiles, cam_caps.ProfileCatalog) else cam_caps.ProfileCatalog(
            data=profiles if isinstance(profiles, dict) else None,
            path=profiles if isinstance(profiles, (str, Path)) else None,
        )
        self._backend = backend if backend is not None else DirectShowUvcBackend()
        self._log = log_fn if log_fn is not None else _LOG.info
        self._supported_cache = {}
        self._lock = threading.Lock()
        # Vendor Extension Unit controls (BRIO FOV): table in camera_profiles.json xuControls.
        self._xu = cam_xu.XuControls(profiles=self.profiles, backend=xu_backend if xu_backend is not None else (
            cam_xu.KsXuBackend() if backend is None else cam_xu.NullXuBackend()), log_fn=self._log)

    def _raw_data(self):
        return getattr(self.profiles, "_data", {}) or {}

    def control_table(self):
        raw = self._raw_data().get("uvcControls") or {}
        return {str(k).lower(): dict(v) for k, v in raw.items() if isinstance(v, dict)}

    def flags_config(self):
        flags = self._raw_data().get("uvcFlags") or {}
        return int(flags.get("auto", 1)), int(flags.get("manual", 2))

    def lab_stubs(self):
        raw = self._raw_data().get("uvcLabStubs") or {}
        return {str(k): dict(v) for k, v in raw.items() if isinstance(v, dict)}

    def clear_cache(self):
        with self._lock:
            self._supported_cache.clear()

    @staticmethod
    def _coerce_device(device):
        if isinstance(device, cam_caps.CameraDevice):
            return device
        return cam_caps.CameraDevice(name=str(device or ""))

    def _emit_log(self, msg):
        try:
            self._log(msg)
        except Exception:                                    # noqa: BLE001
            pass

    def probe_supported(self, device):
        """UVC (DirectShow) plus XU control names `device` answers (cached, never raises)."""
        found = self._probe_directshow(device)
        try:
            found |= self._xu.probe_supported(self._coerce_device(device))
        except Exception:                                    # noqa: BLE001
            pass
        return found

    def _probe_directshow(self, device):
        try:
            dev = self._coerce_device(device)
            if not dev.name:
                return set()
            key = dev.cache_key
            with self._lock:
                cached = self._supported_cache.get(key)
            if cached is not None:
                return set(cached)
            if not self._backend.available():
                return set()
            table = self.control_table()
            found = set()
            with self._backend.open_device(dev.name) as handle:
                if not handle:
                    return set()
                for name, entry in table.items():
                    iface = entry.get("interface")
                    prop_id = entry.get("property")
                    if iface is None or prop_id is None:
                        continue
                    if self._backend.get_range(handle, iface, prop_id) is not None:
                        found.add(name)
            with self._lock:
                self._supported_cache[key] = frozenset(found)
            return found
        except Exception:                                    # noqa: BLE001
            return set()

    def apply(self, device, controls):
        """Apply `{control: spec}` to `device`, log read-back values, never raise."""
        results = {}
        try:
            dev = self._coerce_device(device)
            if not dev.name or not controls or not isinstance(controls, dict):
                return results
            xu_done = self._xu.apply(dev, controls)
            for key, xr in xu_done.items():
                results[key] = UvcResult(key, xr.applied, xr.requested,
                                         set_value=xr.set_bytes.hex() if xr.set_bytes else None,
                                         readback_value=xr.readback_bytes.hex() if xr.readback_bytes else None,
                                         reason=xr.reason)
            controls = {k: v for k, v in controls.items() if str(k).lower() not in xu_done}
            if not controls:
                return results
            if not self._backend.available():
                for name, spec in controls.items():
                    key = str(name).lower()
                    results[key] = UvcResult(key, False, spec, reason="backend_unavailable")
                return results

            table = self.control_table()
            auto_flag, manual_flag = self.flags_config()

            with self._backend.open_device(dev.name) as handle:
                if not handle:
                    for name, spec in controls.items():
                        key = str(name).lower()
                        results[key] = UvcResult(key, False, spec, reason="device_unavailable")
                    return results

                for name, spec in controls.items():
                    key = str(name).lower()
                    entry = table.get(key)
                    if not entry:
                        results[key] = UvcResult(key, False, spec, reason="unmapped_or_lab_stub")
                        continue
                    iface = entry.get("interface")
                    prop_id = entry.get("property")
                    rng = self._backend.get_range(handle, iface, prop_id)
                    if rng is None:
                        results[key] = UvcResult(key, False, spec, reason="unsupported")
                        continue
                    target_val, target_flags = rng.resolve(spec, auto_flag=auto_flag, manual_flag=manual_flag)
                    if not self._backend.set_value(handle, iface, prop_id, target_val, target_flags):
                        results[key] = UvcResult(
                            key, False, spec,
                            set_value=target_val, set_flags=target_flags,
                            reason="set_failed",
                        )
                        continue
                    rb = self._backend.get_value(handle, iface, prop_id)
                    rb_val, rb_flags = rb if rb is not None else (None, None)
                    results[key] = UvcResult(
                        control=key,
                        applied=True,
                        requested=spec,
                        set_value=target_val,
                        set_flags=target_flags,
                        readback_value=rb_val,
                        readback_flags=rb_flags,
                    )
                    self._emit_log(
                        "[cam_uvc] %s %s: set=%s(flags=%s) readback=%s(flags=%s)"
                        % (dev.name, key, target_val, target_flags, rb_val, rb_flags)
                    )
        except Exception:                                    # noqa: BLE001
            return results
        return results

    def apply_plan(self, plan):
        """Apply `CapturePlan.uvc_controls` for `plan.device`; never raises."""
        try:
            if plan is None or not getattr(plan, "uvc_controls", None):
                return {}
            return self.apply(plan.device, plan.uvc_controls)
        except Exception:                                    # noqa: BLE001
            return {}
