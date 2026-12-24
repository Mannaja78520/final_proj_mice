"""Logitech-style UVC Extension Unit (XU) controls over Windows IKsControl.

Standard DirectShow zoom/exposure live in ``cam_uvc.py``. Vendor-only controls
(BRIO field of view 90/78/65) are XU properties: ``KSPROPERTY`` with the XU's
GUID as property set, the control selector as id, sent to the XU node of the
camera's KS topology. No vendor app is needed. The GUID, selector, size and
value table per camera live in ``config/camera_profiles.json`` (``xuControls``);
nothing is hardcoded here.

Measured on a real Logitech BRIO (046d:085e), 2026-12-02: node with GUID
{49E40215-...} selector 5 answers GET/SET (1 byte, 0/1/2 = 90/78/65 deg) and
the picture changes (face width 192 / 239 / 314 px at 1080p).

Silent and never raises into the hub: not Windows, comtypes/pygrabber missing,
camera absent or without the XU -> empty result.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import logging
import threading

try:
    from . import cam_caps
except ImportError:
    import cam_caps

_LOG = logging.getLogger("mice.cam_xu")

_IID_KS_TOPOLOGY_INFO = "{720D4AC0-7533-11D0-A5D6-28DB04C10000}"
_IID_KS_CONTROL = "{28F54685-06FD-11D2-B27A-00A0C9223196}"
_NODE_DEV_SPECIFIC = "{941C7AC0-C559-11D0-8A2B-00A0C9255AC1}"   # KSNODETYPE_DEV_SPECIFIC = an XU node
_KSPROPERTY_TYPE_GET = 0x1
_KSPROPERTY_TYPE_SET = 0x2
_KSPROPERTY_TYPE_TOPOLOGY = 0x10000000


@dataclass(frozen=True)
class XuResult:
    control: str
    applied: bool
    requested: object = None
    set_bytes: object = None
    readback_bytes: object = None
    reason: str = ""


class KsXuBackend:
    """Real backend: IKsTopologyInfo -> XU node -> IKsControl.KsProperty (comtypes + pygrabber)."""

    def __init__(self):
        self._types = None

    def available(self):
        try:
            import comtypes                                   # noqa: F401
            import pygrabber.dshow_graph                      # noqa: F401
            import ctypes
            return hasattr(ctypes, "windll")
        except Exception:                                     # noqa: BLE001
            return False

    def _build(self):
        if self._types is not None:
            return self._types
        import ctypes
        from ctypes import POINTER, Structure, c_ulong, c_void_p
        from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

        class IKsTopologyInfo(IUnknown):
            _iid_ = GUID(_IID_KS_TOPOLOGY_INFO)
            _methods_ = [
                COMMETHOD([], HRESULT, "get_NumCategories", (["out"], POINTER(c_ulong), "n")),
                COMMETHOD([], HRESULT, "get_Category", (["in"], c_ulong, "i"), (["out"], POINTER(GUID), "g")),
                COMMETHOD([], HRESULT, "get_NumConnections", (["out"], POINTER(c_ulong), "n")),
                COMMETHOD([], HRESULT, "get_ConnectionInfo", (["in"], c_ulong, "i"), (["in"], c_void_p, "p")),
                COMMETHOD([], HRESULT, "get_NodeName", (["in"], c_ulong, "i"), (["in"], c_void_p, "buf"),
                          (["in"], c_ulong, "len"), (["out"], POINTER(c_ulong), "w")),
                COMMETHOD([], HRESULT, "get_NumNodes", (["out"], POINTER(c_ulong), "n")),
                COMMETHOD([], HRESULT, "get_NodeType", (["in"], c_ulong, "i"), (["out"], POINTER(GUID), "g")),
                COMMETHOD([], HRESULT, "CreateNodeInstance", (["in"], c_ulong, "i"),
                          (["in"], POINTER(GUID), "riid"), (["out"], POINTER(POINTER(IUnknown)), "p")),
            ]

        class IKsControl(IUnknown):
            _iid_ = GUID(_IID_KS_CONTROL)
            _methods_ = [
                COMMETHOD([], HRESULT, "KsProperty", (["in"], c_void_p, "prop"), (["in"], c_ulong, "plen"),
                          (["in"], c_void_p, "data"), (["in"], c_ulong, "dlen"), (["out"], POINTER(c_ulong), "ret")),
            ]

        class KSP_NODE(Structure):
            _fields_ = [("Set", GUID), ("Id", c_ulong), ("Flags", c_ulong),
                        ("NodeId", c_ulong), ("Reserved", c_ulong)]

        self._types = (IKsTopologyInfo, IKsControl, KSP_NODE, GUID, ctypes)
        return self._types

    @contextmanager
    def open_device(self, device_name):
        """Yield a handle (topology + XU node ids) or None when unavailable."""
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
        enum = base = topo = handle = None
        try:
            top_cls, _, _, GUID, _ = self._build()
            enum = SystemDeviceEnum()
            names = enum.get_available_filters(DeviceCategories.VideoInputDevice)
            if device_name not in names:
                yield None
                return
            base, _ = enum.get_filter_by_index(DeviceCategories.VideoInputDevice, names.index(device_name))
            topo = base.QueryInterface(top_cls)
            xu_nodes = [i for i in range(int(topo.get_NumNodes()))
                        if str(topo.get_NodeType(i)).upper() == _NODE_DEV_SPECIFIC]
            handle = {"topo": topo, "nodes": xu_nodes, "filter": base}
            yield handle
        except Exception:                                     # noqa: BLE001
            yield None
        finally:
            if handle:
                handle.clear()      # let go before CoUninitialize, as cam_uvc does
            enum = base = topo = None
            if co_inited:
                try:
                    comtypes.CoUninitialize()
                except Exception:                             # noqa: BLE001
                    pass

    def _call(self, handle, node, guid, selector, flags, data, size):
        _, ctl_cls, ksp_cls, GUID, ctypes = self._build()
        unk = handle["topo"].CreateNodeInstance(node, ctypes.byref(ctl_cls._iid_))
        ctl = unk.QueryInterface(ctl_cls)
        prop = ksp_cls(GUID(guid), int(selector), int(flags) | _KSPROPERTY_TYPE_TOPOLOGY, int(node), 0)
        buf = ctypes.create_string_buffer(int(size))
        if data is not None:
            buf.raw = bytes(data)[:int(size)].ljust(int(size), b"\0")
        ctl.KsProperty(ctypes.byref(prop), ctypes.sizeof(prop), buf, int(size))
        return bytes(buf.raw)

    def get(self, handle, node, guid, selector, size):
        try:
            return self._call(handle, node, guid, selector, _KSPROPERTY_TYPE_GET, None, size)
        except Exception:                                     # noqa: BLE001
            return None

    def set(self, handle, node, guid, selector, data):
        try:
            self._call(handle, node, guid, selector, _KSPROPERTY_TYPE_SET, data, len(data))
            return True
        except Exception:                                     # noqa: BLE001
            return False


class NullXuBackend:
    """No XU hardware: used when a test injects its own DirectShow backend (a QC run never touches a real camera)."""

    def available(self):
        return False

    @contextmanager
    def open_device(self, device_name):
        yield None

    def get(self, *a, **k):
        return None

    def set(self, *a, **k):
        return False


class XuControls:
    """Applies XU controls described in ``camera_profiles.json`` ``xuControls``; never raises."""

    def __init__(self, profiles=None, backend=None, log_fn=None):
        self.profiles = profiles if isinstance(profiles, cam_caps.ProfileCatalog) else cam_caps.ProfileCatalog(
            data=profiles if isinstance(profiles, dict) else None)
        self._backend = backend if backend is not None else KsXuBackend()
        self._log = log_fn if log_fn is not None else _LOG.info
        self._cache = {}
        self._lock = threading.Lock()

    def _entries(self):
        return (getattr(self.profiles, "_data", {}) or {}).get("xuControls") or {}

    def controls_for(self, device):
        """``{control_name: spec}`` of the first xuControls entry matching this camera (USB id or name)."""
        usb = str(getattr(device, "usb_id", "") or "").lower()
        name = str(getattr(device, "name", device) or "").lower()
        for entry in self._entries().values():
            if not isinstance(entry, dict):
                continue
            match = entry.get("match") or {}
            ids = [str(x).lower() for x in match.get("usbIds") or []]
            names = [str(x).lower() for x in match.get("names") or []]
            if (usb and usb in ids) or (name and any(n in name for n in names)):
                return {str(k).lower(): dict(v) for k, v in (entry.get("controls") or {}).items()
                        if isinstance(v, dict)}
        return {}

    def _find_node(self, handle, spec):
        guid, sel, size = spec.get("guid"), spec.get("selector"), int(spec.get("size") or 1)
        for node in handle["nodes"]:
            if self._backend.get(handle, node, guid, sel, size) is not None:
                return node
        return None

    def probe_supported(self, device):
        """Names of XU controls this camera really answers (cached, never raises)."""
        try:
            table = self.controls_for(device)
            if not table:
                return set()
            key = (getattr(device, "name", str(device)), getattr(device, "usb_id", ""))
            with self._lock:
                if key in self._cache:
                    return set(self._cache[key])
            found = set()
            with self._backend.open_device(getattr(device, "name", str(device))) as handle:
                if handle:
                    for name, spec in table.items():
                        if self._find_node(handle, spec) is not None:
                            found.add(name)
            with self._lock:
                self._cache[key] = frozenset(found)
            return found
        except Exception:                                     # noqa: BLE001
            return set()

    @staticmethod
    def _value_bytes(spec, requested):
        """Map a plan value (``{"deg": 90}`` or ``{"value": n}``) to the bytes to send."""
        values = spec.get("values") or {}
        req = requested if isinstance(requested, dict) else {"value": requested}
        if req.get("deg") is not None and str(req["deg"]) in values:
            return bytes(values[str(req["deg"])])
        if req.get("value") is not None:
            return bytes([int(req["value"]) & 0xFF]) * int(spec.get("size") or 1)
        return None

    def apply(self, device, controls):
        """Apply ``{name: requested}`` for XU controls only; returns ``{name: XuResult}``."""
        results = {}
        try:
            table = self.controls_for(device)
            wanted = {str(k).lower(): v for k, v in (controls or {}).items() if str(k).lower() in table}
            if not wanted:
                return results
            with self._backend.open_device(getattr(device, "name", str(device))) as handle:
                if not handle:
                    return {k: XuResult(k, False, v, reason="device_unavailable") for k, v in wanted.items()}
                for name, req in wanted.items():
                    spec = table[name]
                    data = self._value_bytes(spec, req)
                    node = self._find_node(handle, spec)
                    if data is None:
                        results[name] = XuResult(name, False, req, reason="no_value_for_request")
                    elif node is None:
                        results[name] = XuResult(name, False, req, reason="unsupported")
                    elif not self._backend.set(handle, node, spec.get("guid"), spec.get("selector"), data):
                        results[name] = XuResult(name, False, req, set_bytes=data, reason="set_failed")
                    else:
                        rb = self._backend.get(handle, node, spec.get("guid"), spec.get("selector"), len(data))
                        ok = rb is not None and bytes(rb) == data
                        results[name] = XuResult(name, ok, req, set_bytes=data, readback_bytes=rb,
                                                 reason="" if ok else "readback_mismatch")
                        self._log("[cam_xu] %s %s: set=%s readback=%s" % (
                            getattr(device, "name", device), name, data.hex(), rb.hex() if rb else None))
        except Exception:                                     # noqa: BLE001
            return results
        return results
