"""UVC control application (DirectShow IAMCameraControl / IAMVideoProcAmp) with fakes.

Proves against fake DirectShow backends (no real webcam or COM calls):
  * laptop FHD Camera fake: supports exposure/backlight/wb/brightness/contrast/sharpness,
    lacks zoom/pan/tilt/focus -> applies supported controls, skips unsupported silently,
    logs read-back values;
  * BRIO-like fake: applies zoom-min (generic wide fallback), pan-center, backlight,
    exposure from CapturePlan.uvc_controls;
  * BRIO FOV 65/78/90 Logitech XU lab-item stub lives in config/camera_profiles.json
    as data and is silently skipped without any error-prone code path;
  * unavailable backend, missing device, and crashing COM calls never raise into the hub;
  * data-driven: adding a control in config data applies it with no Python edit.
"""
from contextlib import contextmanager
import copy
import sys
import types

import qc as F

AREA = "hub"
TITLE = "UVC controls apply supported DirectShow properties, log read-back, skip unsupported and XU stubs safely"
SOLO = False


class _FakeDirectShowBackend:
    """In-memory fake of DirectShowUvcBackend for deterministic QC."""

    def __init__(self, devices, available=True, explode_on=None):
        self._devices = devices                 # {name: {(iface, prop): UvcRange}}
        self._available = available
        self._explode_on = explode_on or ""
        self.values = {}                        # {(name, iface, prop): (val, flags)}
        self.set_calls = []
        self.open_calls = 0

    def available(self):
        if self._explode_on == "available":
            raise RuntimeError("COM available check failed")
        return self._available

    @contextmanager
    def open_device(self, device_name):
        self.open_calls += 1
        if self._explode_on == "open":
            raise RuntimeError("COM open_device failed")
        spec = self._devices.get(device_name)
        if spec is None:
            yield None
            return
        yield {"device": device_name, "ranges": spec}

    def get_range(self, handle, interface_name, prop_id):
        if self._explode_on == "get_range":
            raise RuntimeError("COM GetRange failed")
        return (handle or {}).get("ranges", {}).get((interface_name, int(prop_id)))

    def set_value(self, handle, interface_name, prop_id, value, flags):
        if self._explode_on == "set":
            raise RuntimeError("COM Set failed")
        dev = handle["device"]
        self.set_calls.append((dev, interface_name, int(prop_id), int(value), int(flags)))
        self.values[(dev, interface_name, int(prop_id))] = (int(value), int(flags))
        return True

    def get_value(self, handle, interface_name, prop_id):
        if self._explode_on == "get":
            raise RuntimeError("COM Get failed")
        dev = handle["device"]
        return self.values.get((dev, interface_name, int(prop_id)))


class _FakeXuBackend:
    """In-memory IKsControl: {device: {node: (guid, selector)}}; remembers one byte per node."""

    def __init__(self, devices, stuck=False):
        self._devices = devices
        self._stuck = stuck                    # True: device ignores writes (reads keep returning 0)
        self.mem = {}
        self.sets = []

    def available(self):
        return True

    @contextmanager
    def open_device(self, device_name):
        nodes = self._devices.get(device_name)
        if nodes is None:
            yield None
            return
        yield {"device": device_name, "nodes": sorted(nodes), "map": nodes}

    def get(self, handle, node, guid, selector, size):
        if handle["map"].get(node) != (guid, selector):
            return None
        return self.mem.get((handle["device"], node), b"\x00" * size)

    def set(self, handle, node, guid, selector, data):
        if handle["map"].get(node) != (guid, selector):
            return False
        if not self._stuck:
            self.mem[(handle["device"], node)] = bytes(data)
        self.sets.append((handle["device"], node, bytes(data)))
        return True


def _release_order(uvc_mod):
    """Fake COM stack -> the order pointers were let go vs CoUninitialize."""
    events = []

    class Ptr:
        def __del__(self):
            events.append("release")

    class Filter(Ptr):
        def QueryInterface(self, cls):
            return Ptr()

    class Enum(Ptr):
        def get_available_filters(self, category):
            return ["FHD Camera"]

        def get_filter_by_index(self, category, idx):
            return Filter(), "FHD Camera"

    fakes = {name: types.ModuleType(name) for name in
             ("comtypes", "pygrabber", "pygrabber.dshow_graph", "pygrabber.dshow_ids")}
    fakes["comtypes"].CoInitialize = lambda: None
    fakes["comtypes"].CoUninitialize = lambda: events.append("uninit")
    fakes["pygrabber.dshow_graph"].SystemDeviceEnum = Enum
    fakes["pygrabber.dshow_ids"].DeviceCategories = types.SimpleNamespace(VideoInputDevice=0)
    saved = {name: sys.modules.get(name) for name in fakes}
    sys.modules.update(fakes)
    try:
        backend = uvc_mod.DirectShowUvcBackend()
        backend.available = lambda: True
        backend._ifaces = {"IAMCameraControl": object, "IAMVideoProcAmp": object}
        with backend.open_device("FHD Camera") as ifaces:
            assert ifaces
    finally:
        for name, mod in saved.items():
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod
    return events


def _release_order_xu(xu_mod):
    """The same rule for the extension-unit backend (cam_xu)."""
    events = []

    class Ptr:
        def __del__(self):
            events.append("release")

    class Topo(Ptr):
        def get_NumNodes(self):
            return 0

    class Filter(Ptr):
        def QueryInterface(self, cls):
            return Topo()

    class Enum(Ptr):
        def get_available_filters(self, category):
            return ["FHD Camera"]

        def get_filter_by_index(self, category, idx):
            return Filter(), "FHD Camera"

    fakes = {name: types.ModuleType(name) for name in
             ("comtypes", "pygrabber", "pygrabber.dshow_graph", "pygrabber.dshow_ids")}
    fakes["comtypes"].CoInitialize = lambda: None
    fakes["comtypes"].CoUninitialize = lambda: events.append("uninit")
    fakes["pygrabber.dshow_graph"].SystemDeviceEnum = Enum
    fakes["pygrabber.dshow_ids"].DeviceCategories = types.SimpleNamespace(VideoInputDevice=0)
    saved = {name: sys.modules.get(name) for name in fakes}
    sys.modules.update(fakes)
    try:
        backend = xu_mod.KsXuBackend()
        backend.available = lambda: True
        backend._build = lambda: (object, None, None, None, None)
        with backend.open_device("FHD Camera") as handle:
            assert handle
    finally:
        for name, mod in saved.items():
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod
    return events


def run(t):
    if str(F.CODE) not in sys.path:
        sys.path.insert(0, str(F.CODE))
    from main_python import cam_caps, cam_uvc
    from tools import registry

    # A pointer let go after CoUninitialize calls into an unloaded driver DLL.
    order = _release_order(cam_uvc)
    t.ok(order.count("release") == 4 and order[-1] == "uninit",
         "every COM pointer is let go before CoUninitialize", order)
    import cam_xu
    order = _release_order_xu(cam_xu)
    t.ok(order.count("release") == 3 and order[-1] == "uninit",
         "the extension-unit backend lets go before CoUninitialize too", order)

    R = cam_uvc.UvcRange
    # Laptop FHD Camera: exposure/backlight/wb/brightness/contrast/sharpness ONLY (no zoom/pan/tilt/focus).
    laptop_ranges = {
        ("IAMCameraControl", 4): R(-11, -2, 1, -6, 3),        # exposure (auto + manual)
        ("IAMVideoProcAmp", 0): R(-64, 64, 1, 0, 2),          # brightness
        ("IAMVideoProcAmp", 1): R(0, 100, 1, 50, 2),          # contrast
        ("IAMVideoProcAmp", 4): R(0, 7, 1, 2, 2),             # sharpness
        ("IAMVideoProcAmp", 7): R(2800, 6500, 10, 4600, 3),   # wb (auto + manual)
        ("IAMVideoProcAmp", 8): R(0, 2, 1, 1, 2),             # backlight
    }
    # BRIO-like: adds zoom + pan on IAMCameraControl.
    brio_ranges = dict(laptop_ranges)
    brio_ranges[("IAMCameraControl", 3)] = R(100, 500, 10, 100, 2)   # zoom
    brio_ranges[("IAMCameraControl", 0)] = R(-10, 10, 1, 0, 2)       # pan

    backend = _FakeDirectShowBackend({
        "FHD Camera": laptop_ranges,
        "Logitech BRIO": brio_ranges,
    })
    logs = []
    uvc = cam_uvc.UvcControls(backend=backend, log_fn=logs.append)

    # 1. Laptop FHD Camera: probe_supported finds exact 6 controls and caches per (name, usb_id)
    laptop_dev = cam_caps.CameraDevice(name="FHD Camera", usb_id="5986:1193")
    supported = uvc.probe_supported(laptop_dev)
    t.eq(sorted(supported), ["backlight", "brightness", "contrast", "exposure", "sharpness", "wb"],
         "laptop FHD Camera reports only its 6 supported UVC controls")
    opens_after_first = backend.open_calls
    uvc.probe_supported(laptop_dev)
    t.eq(backend.open_calls, opens_after_first, "probe_supported caches by device cache_key")

    # 2. Laptop apply: skips zoom/pan/tilt/focus + fov/hdr silently; applies supported + logs read-back
    lap_res = uvc.apply(laptop_dev, {
        "zoom": {"mode": "min"},
        "pan": {"mode": "center"},
        "tilt": {"mode": "center"},
        "focus": {"auto": True},
        "exposure": {"auto": True},
        "backlight": {"value": 1},
        "wb": {"auto": True},
        "brightness": {"value": 999},      # clamps to max 64
        "contrast": {"value": 45},
        "sharpness": {"value": 3},
        "fov": {"prefer": "wide", "deg": 90},
        "hdr": {"enabled": True},
    })
    for absent in ("zoom", "pan", "tilt", "focus"):
        t.ok(not lap_res[absent].applied and lap_res[absent].reason == "unsupported",
             "laptop silently skips unsupported %s" % absent, lap_res[absent])
    for stub in ("fov", "hdr"):
        t.ok(not lap_res[stub].applied and lap_res[stub].reason == "unmapped_or_lab_stub",
             "non-DirectShow control %s skipped silently" % stub, lap_res[stub])
    t.ok(lap_res["exposure"].applied and lap_res["exposure"].readback_flags == 1,
         "laptop exposure applied in auto mode with read-back", lap_res["exposure"])
    t.ok(lap_res["backlight"].applied and lap_res["backlight"].readback_value == 1,
         "laptop backlight applied to 1 with read-back", lap_res["backlight"])
    t.ok(lap_res["brightness"].applied and lap_res["brightness"].readback_value == 64,
         "brightness clamped to range max with read-back", lap_res["brightness"])
    t.ok(any("FHD Camera backlight:" in m and "readback=1" in m for m in logs),
         "read-back value logged for applied control", logs)
    t.ok(not any("zoom" in m or "pan" in m for m in logs),
         "skipped unsupported controls produce no spurious apply logs", logs)

    # 3. BRIO plan + apply_plan: zoom-min wide fallback + pan center + XU lab-item stub in config
    brio_dev = cam_caps.CameraDevice(name="Logitech BRIO", usb_id="046d:085e")
    brio_uvc_supported = uvc.probe_supported(brio_dev)
    caps = cam_caps.CamCaps(runner=lambda cmd, to: "")
    brio_plan = caps.plan(brio_dev, job="realtime_face", uvc_supported=brio_uvc_supported, modes=[])
    brio_res = uvc.apply_plan(brio_plan)
    t.ok(brio_res["zoom"].applied and brio_res["zoom"].readback_value == 100 and brio_res["zoom"].readback_flags == 2,
         "BRIO generic wide fallback applies zoom-min (100, manual) with read-back", brio_res.get("zoom"))
    t.ok(brio_res["pan"].applied and brio_res["pan"].readback_value == 0,
         "BRIO pan-center applied to 0 with read-back", brio_res.get("pan"))

    stubs = uvc.lab_stubs()
    brio_stub = stubs.get("logitech_brio_fov") or {}
    t.eq(brio_stub.get("status"), "lab_item_stub", "BRIO XU FOV stub marked as lab_item_stub in config")
    t.eq(brio_stub.get("fovDegrees"), [65, 78, 90], "BRIO XU FOV stub documents 65/78/90 degrees")
    t.eq(brio_stub.get("fallbackUvcControl"), "zoom", "BRIO XU stub documents zoom as generic wide fallback")
    stub_res = uvc.apply(brio_dev, {"logitech_brio_fov": {"deg": 90}})
    t.ok(not stub_res["logitech_brio_fov"].applied and stub_res["logitech_brio_fov"].reason == "unmapped_or_lab_stub",
         "XU lab-item stub never executes a fragile code path", stub_res["logitech_brio_fov"])

    # 3b. Vendor XU (BRIO FOV 90/78/65) through config xuControls + a fake IKsControl backend.
    # Real BRIO 2026-12-02: XU node answers GUID {49E40215-...} selector 5, 1 byte 0/1/2.
    xu_cfg = (uvc._raw_data().get("xuControls") or {}).get("logitech_brio", {}).get("controls", {}).get("fov", {})
    t.eq((xu_cfg.get("guid"), xu_cfg.get("selector"), xu_cfg.get("values")),
         ("{49E40215-F434-47FE-B158-0E885023E51B}", 5, {"90": [0], "78": [1], "65": [2]}),
         "config xuControls maps BRIO FOV to videopipe XU selector 5 (0/1/2 = 90/78/65)")
    # Node 2 is another vendor unit (real BRIO has 8 XU nodes, only one answers the video-pipe GUID).
    xub = _FakeXuBackend({"Logitech BRIO": {2: ("{00000000-0000-0000-0000-000000000001}", 1),
                                            3: (xu_cfg.get("guid"), xu_cfg.get("selector"))}})
    xu_uvc = cam_uvc.UvcControls(backend=backend, xu_backend=xub, log_fn=logs.append)
    t.ok("fov" in xu_uvc.probe_supported(brio_dev), "BRIO XU probe reports fov (node answers the GUID/selector)")
    t.ok("fov" not in xu_uvc.probe_supported(laptop_dev), "laptop (no XU match) never reports fov")
    for deg, raw in ((65, "02"), (78, "01"), (90, "00")):
        r = xu_uvc.apply(brio_dev, {"fov": {"deg": deg}})["fov"]
        t.ok(r.applied and r.set_value == raw and r.readback_value == raw,
             "BRIO FOV %d deg is sent as byte %s and read back" % (deg, raw), r)
    t.eq(xub.sets[-1], ("Logitech BRIO", 3, b"\x00"), "XU set reached the node that answered (what the module saw)")
    lap_xu = xu_uvc.apply(laptop_dev, {"fov": {"deg": 90}})["fov"]
    t.ok(not lap_xu.applied and lap_xu.reason == "unmapped_or_lab_stub" and all(x[0] == "Logitech BRIO" for x in xub.sets),
         "laptop fov request is skipped and never reaches an XU node", lap_xu)
    t.ok(not xu_uvc.apply(brio_dev, {"fov": {"deg": 33}})["fov"].applied, "unknown FOV degrees are refused, not guessed")
    # A camera that accepts the write but keeps the old value must not be reported as applied.
    xub_stuck = _FakeXuBackend({"Logitech BRIO": {3: (xu_cfg.get("guid"), xu_cfg.get("selector"))}}, stuck=True)
    stuck = cam_uvc.UvcControls(backend=backend, xu_backend=xub_stuck, log_fn=logs.append).apply(
        brio_dev, {"fov": {"deg": 65}})["fov"]
    t.ok(not stuck.applied and stuck.reason == "readback_mismatch",
         "XU write that does not read back is reported as not applied", stuck)

    # 4. Unavailable backend, missing device, and crashing COM calls NEVER raise into hub
    unavail = cam_uvc.UvcControls(backend=_FakeDirectShowBackend({}, available=False), log_fn=logs.append)
    t.eq(unavail.probe_supported(laptop_dev), set(), "unavailable backend returns empty supported set")
    unavail_res = unavail.apply(laptop_dev, {"exposure": {"auto": True}})
    t.eq(unavail_res["exposure"].reason, "backend_unavailable", "unavailable backend skips silently")

    missing_res = uvc.apply("Ghost Camera", {"exposure": {"auto": True}})
    t.eq(missing_res["exposure"].reason, "device_unavailable", "missing camera skips silently")

    for boom in ("available", "open", "get_range", "set", "get"):
        bad = cam_uvc.UvcControls(
            backend=_FakeDirectShowBackend({"FHD Camera": laptop_ranges}, explode_on=boom),
            log_fn=logs.append,
        )
        t.ok(isinstance(bad.probe_supported(laptop_dev), set), "probe never raises on %s crash" % boom)
        t.ok(isinstance(bad.apply(laptop_dev, {"exposure": {"auto": True}}), dict),
             "apply never raises on %s crash" % boom)

    # 5. Data-driven: adding a new UVC control in config applies it without editing Python
    raw = registry.load(F.CODE / "config" / "camera_profiles.json") or {}
    custom = copy.deepcopy(raw)
    custom["uvcControls"]["custom_roll"] = {"interface": "IAMCameraControl", "property": 2}
    custom_ranges = {("IAMCameraControl", 2): R(0, 180, 15, 0, 2)}
    custom_be = _FakeDirectShowBackend({"Custom Cam": custom_ranges})
    custom_uvc = cam_uvc.UvcControls(profiles=custom, backend=custom_be, log_fn=logs.append)
    c_res = custom_uvc.apply("Custom Cam", {"custom_roll": {"value": 32}})   # snaps to 30
    t.ok(c_res["custom_roll"].applied and c_res["custom_roll"].readback_value == 30,
         "new UVC control in config data applies + snaps to step with no Python edit", c_res.get("custom_roll"))
