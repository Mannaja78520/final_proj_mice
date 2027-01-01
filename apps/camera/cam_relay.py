"""One connection to a camera, many people watching it.

Asked for 2026-08-21: *now it cannot use 1 cam more than 1 viewer fix that
too*. The second person to open the live view was told *someone is already
watching — one live view at a time*.

WHY THE BOARD IS RIGHT TO REFUSE
--------------------------------
It has ONE frame buffer. PSRAM is deliberately off for the camera build
(platformio.ini records it being measured twice: with PSRAM any large HTTP
response kills the board), so there is no room for a second frame, and
CamModule::take() reclaims whatever frame is out on loan. Two streams would
pull frames out from under each other and both would tear. The limit is not a
bug to remove — it is the hardware, said honestly.

SO THE HUB WATCHES ONCE, AND EVERYONE WATCHES THE HUB
-----------------------------------------------------
This holds a single connection to the board and hands the newest frame to
every viewer. The board sees one watcher however many people are looking, and
nobody is told to wait their turn.

THE TWO FAILURES IT IS BUILT AROUND
-----------------------------------
* A SLOW VIEWER MUST NOT HOLD ANYONE UP. There is no queue per viewer: each
  one is handed whatever frame is current when it is ready for another. A
  phone on bad WiFi therefore drops frames instead of building a backlog that
  costs memory and delays everybody else.
* THE BOARD CAN GO QUIET WITHOUT CLOSING. A module that loses power or WiFi
  mid-frame leaves a socket that is open and silent, and a plain read would
  wait on it forever. A frame that does not arrive within `STALL` seconds ends
  the connection, and the viewers are told rather than left staring at a
  picture that has quietly stopped being now.
"""
import http.client
import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

_MAIN_PYTHON = Path(__file__).resolve().parent.parent.parent / "main_python"
if _MAIN_PYTHON.is_dir() and str(_MAIN_PYTHON) not in sys.path:
    sys.path.insert(0, str(_MAIN_PYTHON))

try:
    from . import cam_caps, cam_uvc
except ImportError:
    import cam_caps
    import cam_uvc

STALL = 8.0          # no frame for this long: the board has gone quiet
IDLE_CLOSE = 2.0     # last viewer left; hold the board briefly for a reload
FRAME_WAIT = 12.0    # a viewer waiting this long with nothing is told so


class CamRelay:
    """The live view of ONE camera, shared. Use `get(address)`."""

    _all = {}
    _all_lock = threading.Lock()

    @classmethod
    def get(cls, addr, **how):
        with cls._all_lock:
            relay = cls._all.get(addr)
            if relay is None:
                relay = cls(addr, **how)
                cls._all[addr] = relay
            return relay

    @classmethod
    def watching(cls):
        """{address: viewers} — what the hub is holding open right now."""
        with cls._all_lock:
            return {a: r.total_viewers() for a, r in cls._all.items() if r.total_viewers()}

    def total_viewers(self):
        return self.viewers

    def __init__(self, addr, path="/api/cam.stream"):
        self.addr = addr
        # The face watcher reads the HUB's relay of a board (A13-2), not the
        # board: the board takes one stream, and the hub already holds it.
        self.path = path
        self.cond = threading.Condition()
        self.frame = b""
        self.seq = 0                  # counts frames, so a viewer knows what is new
        self.viewers = 0
        self._viewer_seq = 0
        self._viewer_entries = {}
        self.error = ""
        self.thread = None
        self.hold = 0.0               # the far end's Retry-After, in seconds
        self.since = 0                # frames up to this one predate the viewers

    # ---------------------------------------------------------- viewers
    def _add_viewer_locked(self, who="", detail=""):
        self._viewer_seq += 1
        tok = self._viewer_seq
        self._viewer_entries[tok] = {
            "kind": str(who or "other")[:40],
            "detail": str(detail or "")[:80],
            "since": time.time(),
        }
        return tok

    def _remove_viewer_locked(self, token=None):
        if token is not None:
            self._viewer_entries.pop(token, None)
        elif self._viewer_entries:
            # a caller that gave no name has no token: drop an unnamed entry
            # first, so a named viewer is not the one that disappears
            keys = list(self._viewer_entries)
            unnamed = [k for k in keys if self._viewer_entries[k]["kind"] == "other"]
            self._viewer_entries.pop((unnamed or keys)[-1], None)
        if not self.viewers:
            self._viewer_entries.clear()

    def viewer_list(self):
        """Active viewers as [{kind, detail, seconds}] for the Cameras page."""
        now = time.time()
        with self.cond:
            return [
                {"kind": e["kind"], "detail": e["detail"],
                 "seconds": max(0, int(now - e["since"]))}
                for e in self._viewer_entries.values()
            ]

    def join(self, who="", detail=""):
        with self.cond:
            if not self.viewers:
                # The last picture was taken while nobody watched, maybe
                # minutes ago: the first viewer back waits for a new one. It
                # was handed out as "now" - an old face to the face app, and
                # a 200 with it before a busy webcam's 503 (2026-10-19).
                self.since = self.seq
            self.viewers += 1
            tok = self._add_viewer_locked(who, detail)
            self.error = ""
            self.cond.notify_all()        # wake a puller holding on for a reload
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._pull, daemon=True)
                self.thread.start()
            return tok

    def leave(self, token=None):
        with self.cond:
            if token is not None and token not in self._viewer_entries:
                return                    # left already: do not take another's place
            self.viewers = max(0, self.viewers - 1)
            self._remove_viewer_locked(token)
            self.cond.notify_all()

    def next_frame(self, seen, timeout=FRAME_WAIT):
        """The newest frame once it is newer than `seen`.

        -> (seq, jpeg) or (seen, None) when nothing arrived in time. Never a
        backlog: a viewer that was away for ten frames gets the tenth, not the
        first, because the only frame worth showing is the current one.
        """
        end = time.time() + timeout
        with self.cond:
            while self.seq <= max(seen, self.since) and not self.error:
                left = end - time.time()
                if left <= 0:
                    return seen, None
                self.cond.wait(min(left, 0.5))
            if self.error:
                return seen, None
            return self.seq, self.frame

    # ------------------------------------------------------------ puller
    def _pull(self):
        """Hold one connection to the board and publish every frame."""
        while True:
            with self.cond:
                if not self.total_viewers():
                    # Hold on a moment: a browser reload drops the last viewer
                    # and adds one again immediately, and reconnecting to the
                    # board for that costs a visible stall.
                    self.cond.wait(IDLE_CLOSE)
                    if not self.total_viewers():
                        self.thread = None
                        return
            try:
                self._read_stream()
            except Exception as e:                    # noqa: BLE001
                with self.cond:
                    self.error = "%s: %s" % (type(e).__name__, e)
                    self.cond.notify_all()
                # Do not hammer a board that is down; a viewer still waiting
                # will be told, and a new one starts this loop again.
                time.sleep(self.retry_wait())

    def _read_stream(self):
        up = http.client.HTTPConnection(self.addr, timeout=STALL)
        try:
            up.request("GET", self.path)
            r = up.getresponse()
            if r.status != 200:
                # The hub's busy webcam says how long to wait; asking sooner
                # only gets the same 503 (the face watcher reads it this way).
                try:
                    self.hold = min(30.0, float(r.getheader("Retry-After") or 0))
                except ValueError:
                    self.hold = 0.0
                body = r.read().decode(errors="replace")
                try:
                    body = json.loads(body).get("error") or body
                except (ValueError, AttributeError):
                    pass
                raise RuntimeError(body[:150] or ("the camera answered %d" % r.status))
            self.hold = 0.0
            buf = b""
            idle_since = None
            while True:
                # THE RELOAD GRACE HOLDS THE BOARD, not just the thread. This
                # returned the moment the last viewer left, so _pull's wait
                # below held a closed connection and every reload reconnected;
                # under a loaded QC gate a viewer joining a beat late did too
                # (check_cam_viewers read "opened 2", 2026-10-10).
                with self.cond:
                    if self.viewers:
                        idle_since = None
                    elif idle_since is None:
                        idle_since = time.time()
                    elif time.time() - idle_since > IDLE_CLOSE:
                        return                        # nobody came back; free the board
                # READ1, NOT READ. `read(n)` waits until it has all n bytes,
                # so frames arrived in batches and every viewer saw the live
                # view lurch: measured 1.68 s per frame against a fake sending
                # one every 50 ms, because 4096 bytes took that long to
                # accumulate. read1 hands over whatever has arrived.
                chunk = r.read1(4096)
                if not chunk:
                    raise RuntimeError("the camera stopped sending")
                buf += chunk
                buf = self._take_frames(buf)
                # A part header names the length, so a runaway buffer means the
                # stream is not what it claims to be. Better to reconnect than
                # to grow without limit on a board that is misbehaving.
                if len(buf) > 512 * 1024:
                    raise RuntimeError("the camera sent a frame that never ended")
        finally:
            up.close()

    def _take_frames(self, buf):
        """Publish every complete part in `buf`; return what is left over."""
        while True:
            head_end = buf.find(b"\r\n\r\n")
            if head_end < 0:
                return buf
            head = buf[:head_end].decode(errors="replace")
            length = 0
            for line in head.splitlines():
                if line.lower().startswith("content-length:"):
                    try:
                        length = int(line.split(":", 1)[1].strip())
                    except ValueError:
                        length = 0
            if not length:
                # No length on this part: wait for more rather than guessing
                # where the picture ends.
                return buf
            start = head_end + 4
            if len(buf) < start + length:
                return buf
            self._publish(buf[start:start + length])
            buf = buf[start + length:]

    def retry_wait(self):
        """Seconds before trying the camera again after a failure."""
        return max(1.0, self.hold)

    def _publish(self, jpeg):
        with self.cond:
            self.frame = jpeg
            self.seq += 1
            self.error = ""
            self.cond.notify_all()


# ---------------------------------------------------------------- this PC
# User 2026-10-15: *every camera usable by the other apps too*. Windows lets
# ONE program hold a webcam: with the Voice tab holding it, the face app's
# frames came back black (PC, real camera). So the hub opens it once, like a
# board, and every page watches the hub. Nobody watching = the reader ends =
# the webcam is free again for any other app.

_found = {}           # list command -> (when, names): listing is an ffmpeg launch too
_found_devices = {}   # list command -> {name: CameraDevice} (with USB id)
_caps = cam_caps.CamCaps()
_uvc = cam_uvc.UvcControls()


def pc_devices(cfg):
    """This PC's webcams, by name, from the `list` command in
    config/faces.json pcCamera. Virtual ones (cfg `skip`) last. Kept a
    minute: each viewer of "pc:" asked again, one more ffmpeg each time."""
    key = repr(cfg.get("list"))
    when, names = _found.get(key, (0.0, None))
    if names is not None:
        # An empty list is re-checked sooner, so a webcam plugged in shows up.
        # Past that, the last list is returned at once and re-read behind it
        # (2026-12-01: /api/cameras waited one ffmpeg run, ~50 ms here and
        # seconds on Windows, on every call while no webcam was found).
        age = time.time() - when
        fresh = PC_LIST_FRESH if names else PC_LIST_EMPTY_FRESH
        if age < fresh:
            return list(names)
        if age < fresh + PC_LIST_SERVE_STALE:
            if _list_lock.acquire(blocking=False):
                threading.Thread(target=_relist, args=(cfg, key), daemon=True).start()
            return list(names)
    return _list_now(cfg, key)


PC_LIST_FRESH, PC_LIST_EMPTY_FRESH, PC_LIST_SERVE_STALE = 60, 5, 600
_list_lock = threading.Lock()


def _relist(cfg, key):
    try:
        _list_now(cfg, key)
    finally:
        _list_lock.release()


# This hub's own shared picture is a "camera" to Windows. Watching it feeds the
# output back into itself (user 2026-12-24). faces.json pcCamera.hide wins; this
# default matches the driver label in config/virtual_camera.json (QC checks it).
OWN_OUTPUT = ["Unity Video Capture"]


def own_output(cfg, name):
    return name in (cfg.get("hide", OWN_OUTPUT) or [])


def _list_now(cfg, key):
    """Run the `list` command now and remember what it named."""
    try:
        r = subprocess.run(cfg.get("list") or [], capture_output=True, timeout=10,
                           creationflags=NO_WINDOW)
        text = (r.stdout + r.stderr).decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    devices = [d for d in cam_caps.DShowParser.parse_devices(text) if not own_output(cfg, d.name)]
    skip = [w.lower() for w in cfg.get("skip") or []]
    devices = sorted(devices, key=lambda d: any(w in d.name.lower() for w in skip))
    names = [d.name for d in devices]
    _found[key] = (time.time(), names)
    _found_devices[key] = {d.name: d for d in devices}
    return list(names)


def pc_device_info(cfg, name):
    """Cached CameraDevice (including USB id when listed) for `name`."""
    key = repr(cfg.get("list"))
    dev = (_found_devices.get(key) or {}).get(name)
    return dev if dev is not None else cam_caps.CameraDevice(name=name)


def listed_device(name):
    """The CameraDevice any `list` command last named `name`, or None."""
    for found in list(_found_devices.values()):
        if name in found:
            return found[name]
    return None


def build_pc_run(cfg, device, job=None, caps=None, uvc=None, face_sink=None):
    """Build pcCamera run command with CamCaps mode args; fall back to baseline on miss.

    When pcCamera.faceStream.enabled is true (default false), plans with the
    faceStream.profileJob (realtime_face) and emits a single-ffmpeg two-output
    command (preview on stdout + full-res or ROI-tiled face stream on face_sink).
    """
    if isinstance(device, cam_caps.CameraDevice):
        dev = device
    elif hasattr(device, "name") and hasattr(device, "usb_id") and hasattr(device, "alt_name"):
        dev = cam_caps.CameraDevice(name=device.name, alt_name=device.alt_name, usb_id=device.usb_id,
                                    open_name=getattr(device, "open_name", ""))
    else:
        dev = cam_caps.CameraDevice(name=str(device or ""))
    run_template = cfg.get("run") or []
    probe_cmd = cfg.get("probe")
    dual_on = cam_caps.DualOutputBuilder.is_enabled(cfg)
    engine = caps or _caps
    use_job = cam_caps.DualOutputBuilder.job_name(cfg, explicit_job=job)

    if probe_cmd:
        uvc_supported = uvc.probe_supported(dev) if uvc is not None else None
        run, plan = engine.apply_to_run(
            run_template, dev, job=use_job, probe_cmd=probe_cmd, uvc_supported=uvc_supported
        )
    else:
        run = [str(a).replace("{device}", dev.input_name) for a in run_template if str(a) != "{mode_args}"]
        plan = None

    # A mode this large cannot be re-encoded at the full rate (3840x2160 reached
    # 13 fps on two cores, measured 2026-12-24), so it keeps a lower rate.
    large = cfg.get("largeModeFps") or {}
    mode = getattr(plan, "mode", None)
    if large and mode is not None and mode.width > int(large.get("overWidth", 0)) and "-vf" in run:
        run[run.index("-vf") + 1] = "fps=%d" % int(large["fps"])

    if dual_on:
        sink = face_sink or "tcp://127.0.0.1:{face_port}"
        run = cam_caps.DualOutputBuilder.build(
            run, plan, cam_caps.DualOutputBuilder.config(cfg), sink,
            profiles=engine.profiles if probe_cmd else None,
        )
    return run, plan


def pc_relay(cfg, name="", job=None, caps=None, stream="", uvc=None):
    """(relay, why-not) for this PC's webcam `name` ("" = the first real one).

    When pcCamera.faceStream.enabled is true and `stream` matches its
    streamName, returns the secondary FaceStreamChannel attached to the SAME
    single PcCamRelay (never opens the webcam twice).
    """
    if not cfg.get("run"):
        return None, "config/faces.json has no pcCamera.run to read this PC's camera with"
    if not name:
        # A remembered "none" is read again: someone may have just plugged one in.
        found = pc_devices(cfg) or _list_now(cfg, repr(cfg.get("list")))
        if not found:
            return None, "no camera was found on this PC"
        name = found[0]
    if own_output(cfg, name):
        return None, "that is this hub's own shared picture, not a camera"
    dev = pc_device_info(cfg, name)
    use_uvc = uvc if uvc is not None else (_uvc if cfg.get("probe") else None)
    run, plan = build_pc_run(cfg, dev, job=job, caps=caps, uvc=use_uvc)
    face_name = cam_caps.DualOutputBuilder.stream_name(cfg)
    relay = PcCamRelay.get("pc:" + name, run=run, plan=plan, face_stream=face_name, uvc=use_uvc)
    # Twin cameras can swap "#2" after a replug: the next start opens the right one.
    relay.run, relay.plan = list(run), plan
    if stream and face_name and stream == face_name and relay.face_channel is not None:
        return relay.face_channel, ""
    return relay, ""


# What a viewer is told when the webcam gives nothing. On Windows that is
# almost always another app (a browser tab) holding it.
PC_CAMERA_BUSY = "this PC's camera is in use by another app (a browser tab, or an older MICE window that is still open), or unplugged - close it and try again"

# No console window flashing up on Windows for each read (check_no_console_window).
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def extract_jpegs(buf):
    """Extract every whole JPEG (FFD8 ... FFD9) from `buf`; return (frames, tail)."""
    frames = []
    while True:
        start = buf.find(b"\xff\xd8")
        if start < 0:
            return frames, b""
        end = buf.find(b"\xff\xd9", start + 2)
        if end < 0:
            return frames, buf[start:]
        frames.append(buf[start:end + 2])
        buf = buf[end + 2:]


# A webcam now and then hands over a picture with a flat grey bar across it
# (user 2026-12-26). The bars are already there in what Windows' own camera API
# delivers, so they are mended here: the bar is painted over with the same strip
# of the picture before.
BAR_RUN = 8             # this many flat grey 8x8 blocks in a row make a bar
BAR_PART = 4            # a picture with over 1/4 of its lines grey is left alone
BAR_REPEAT = 3          # a line grey for longer than this is part of the room


def grey_lines(jpeg):
    """(rows, columns) of 8x8 blocks holding a run of flat mid grey.

    A lost block decodes to exactly 128, 128, 128. A real grey wall is near that
    but not exact eight blocks in a row (measured on this PC: 62 bar lines of 62
    found, none wrong, where "126 to 130" also marked 462 lines of wall)."""
    from PIL import Image
    with Image.open(io.BytesIO(jpeg)) as img:
        img.draft("YCbCr", (img.width // 8, img.height // 8))   # one pixel a block: cheap
        planes = img.convert("YCbCr").split()
    try:
        return _grey_runs_np(planes)
    except ImportError:
        return _grey_runs_py(planes)


def _grey_runs_np(planes):
    """The same search as _grey_runs_py in numpy (C), several times quicker."""
    import numpy as np
    y, u, v = (np.asarray(p) == 128 for p in planes)
    flat = y & u & v

    def lines(a):                              # lines holding BAR_RUN in a row
        if a.shape[1] < BAR_RUN:
            return set()
        run = a[:, BAR_RUN - 1:].copy()
        for k in range(BAR_RUN - 1):
            run &= a[:, k:k + run.shape[1]]
        return set(np.flatnonzero(run.any(axis=1)).tolist())
    return lines(flat), lines(flat.T)


def _grey_runs_py(planes):
    mask = [bytearray(p.point([1 if v == 128 else 0 for v in range(256)]).tobytes())
            for p in planes]
    w, h = planes[0].size
    flat = bytes(y & u & v for y, u, v in zip(*mask))
    run = b"\x01" * BAR_RUN
    return ({r for r in range(h) if run in flat[r * w:(r + 1) * w]},
            {c for c in range(w) if run in flat[c::w]})


class Mender:
    """Paints a passing grey bar over with the picture before; one per stream."""

    def __init__(self):
        self.last = None                    # the picture last shown
        self.seen = ({}, {})                # pictures in a row each line has been grey

    def mend(self, jpeg):
        try:
            from PIL import Image
            rows, cols = grey_lines(jpeg)
            self.seen = tuple({n: seen.get(n, 0) + 1 for n in now}
                              for seen, now in zip(self.seen, (rows, cols)))
            new_rows, new_cols = ([n for n, times in seen.items() if times <= BAR_REPEAT]
                                  for seen in self.seen)
            out = jpeg
            if self.last is not None and (new_rows or new_cols):
                with Image.open(io.BytesIO(jpeg)) as img, Image.open(io.BytesIO(self.last)) as old:
                    w, h = img.size
                    boxes = [(0, r * 8, w, min(h, r * 8 + 8)) for r in new_rows
                             if len(rows) * 8 * BAR_PART <= h]
                    boxes += [(c * 8, 0, min(w, c * 8 + 8), h) for c in new_cols
                              if len(cols) * 8 * BAR_PART <= w]
                    if boxes and old.size == img.size:
                        fixed = img.convert("RGB")
                        before = old.convert("RGB")
                        for box in boxes:
                            fixed.paste(before.crop(box), box)
                        buf = io.BytesIO()
                        fixed.save(buf, "JPEG", quality=92, subsampling=1)
                        out = buf.getvalue()
            self.last = out
            return out
        except Exception:                                    # noqa: BLE001 - no PIL, odd bytes
            return jpeg


class FaceStreamChannel:
    """Secondary full-res/ROI stream channel sharing one PcCamRelay's single ffmpeg."""

    def __init__(self, parent):
        self.parent = parent
        self.frame = b""
        self.seq = 0
        self.viewers = 0
        self._viewer_seq = 0
        self._viewer_entries = {}
        self.since = 0

    def viewer_list(self):
        now = time.time()
        with self.parent.cond:
            return [
                {"kind": e["kind"], "detail": e["detail"],
                 "seconds": max(0, int(now - e["since"]))}
                for e in self._viewer_entries.values()
            ]

    def join(self, who="faces", detail=""):
        with self.parent.cond:
            if not self.viewers:
                self.since = self.seq
            self.viewers += 1
            self._viewer_seq += 1
            tok = self._viewer_seq
            self._viewer_entries[tok] = {
                "kind": str(who or "faces")[:40],
                "detail": str(detail or "")[:80],
                "since": time.time(),
            }
            self.parent.error = ""
            self.parent._ensure_puller_locked()
            return tok

    def leave(self, token=None):
        with self.parent.cond:
            if token is not None and token not in self._viewer_entries:
                return
            self.viewers = max(0, self.viewers - 1)
            CamRelay._remove_viewer_locked(self, token)
            self.parent.cond.notify_all()

    def next_frame(self, seen, timeout=FRAME_WAIT):
        end = time.time() + timeout
        with self.parent.cond:
            while self.seq <= max(seen, self.since) and not self.parent.error:
                left = end - time.time()
                if left <= 0:
                    return seen, None
                self.parent.cond.wait(min(left, 0.5))
            if self.parent.error:
                return seen, None
            return self.seq, self.frame

    def _publish(self, jpeg):
        with self.parent.cond:
            self.frame = jpeg
            self.seq += 1
            self.parent.error = ""
            self.parent.cond.notify_all()

    def cooling(self):
        return self.parent.cooling()

    def why(self):
        return self.parent.why()

    def retry_wait(self):
        return self.parent.retry_wait()


# A camera mounted sideways: the one reader turns the picture, so every viewer
# gets it upright (user 2026-12-04). Degrees clockwise -> ffmpeg filter.
TURNS = {90: "transpose=1", 180: "hflip,vflip", 270: "transpose=2"}


def turned(run, deg, mirror=False):
    """`run` (an ffmpeg command) with every output turned `deg` degrees, then
    flipped left to right when `mirror` (user 2026-12-25). It is done here, at
    the one reader, so the views, the face boxes and saved pictures agree."""
    how = ",".join(f for f in (TURNS.get(deg), "hflip" if mirror else None) if f)
    if not how:
        return list(run)
    out = list(run)
    if "-filter_complex" in out:       # tiled face stream: change its one input
        at = out.index("-filter_complex") + 1
        out[at] = out[at].replace("[0:v]", "[0:v]%s," % how, 1)
        return out
    spots = [i + 1 for i, a in enumerate(out[:-1]) if a == "-vf"]
    for i in spots:
        out[i] = "%s,%s" % (out[i], how)
    if not spots:
        at = len(out) - 1 - out[::-1].index("-f") if "-f" in out else len(out)
        out[at:at] = ["-vf", how]
    return out


class PcCamRelay(CamRelay):
    """This PC's webcam, read by one program (`run`, ffmpeg on the PC) that
    writes JPEG after JPEG. Viewers are handled exactly as for a board."""

    GONE = PC_CAMERA_BUSY          # what a viewer is told when it gives nothing

    def __init__(self, addr, run=None, plan=None, face_stream="", uvc=None):
        super().__init__(addr)
        self.run = list(run or [])
        self.plan = plan
        self.face_stream = str(face_stream or "")
        self.face_channel = FaceStreamChannel(self) if self.face_stream else None
        self.menders = {"main": Mender(), "face": Mender()}
        self.uvc = uvc
        self.turn = 0                  # degrees clockwise (cam_sources sets it)
        self.mirror = False            # left to right (cam_sources sets it)
        self.got_at = 0.0
        self.fails = 0                 # starts in a row that gave no picture
        self.failed_at = 0.0

    def total_viewers(self):
        return self.viewers + (self.face_channel.viewers if self.face_channel else 0)

    def viewer_list(self):
        out = super().viewer_list()
        if self.face_channel:
            out.extend(self.face_channel.viewer_list())
        return out

    def _ensure_puller_locked(self):
        self.cond.notify_all()
        if self.thread is None or not self.thread.is_alive():
            self.thread = threading.Thread(target=self._pull, daemon=True)
            self.thread.start()

    def retry_wait(self):
        # A webcam another app holds stays busy until that app lets go: one
        # try a second relaunched ffmpeg over and over (PC, 2026-10-15).
        return min(10.0, 2.0 ** self.fails)

    def cooling(self):
        """Seconds until the webcam may be tried again (0 = now). The hub
        answers 503 meanwhile instead of starting a reader: a page coming
        back every 7 s launched ffmpeg every 3 s (PC, 2026-10-15)."""
        if not self.fails or self.total_viewers():
            return 0.0
        return max(0.0, self.failed_at + self.retry_wait() - time.time())

    def why(self):
        """The reader's last failure in plain words, without the class name."""
        return self.error.split(": ", 1)[-1] if self.error else self.GONE

    def _apply_uvc_safe(self):
        if self.uvc is not None and self.plan is not None and self.plan.uvc_controls:
            try:
                self.uvc.apply_plan(self.plan)
            except Exception:                                # noqa: BLE001
                pass

    def _start_face_listener(self, stop):
        """Open a loopback TCP listener for ffmpeg's secondary face stream output."""
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        srv.listen(1)
        srv.settimeout(1.0)
        holder = {"conn": None}

        def reader():
            conn = None
            try:
                while not stop.is_set():
                    try:
                        conn, _ = srv.accept()
                        break
                    except socket.timeout:
                        continue
                    except OSError:
                        return
                if conn is None:
                    return
                holder["conn"] = conn
                conn.settimeout(1.0)
                buf = b""
                while not stop.is_set():
                    try:
                        chunk = conn.recv(65536)
                    except socket.timeout:
                        continue
                    except OSError:
                        return
                    if not chunk:
                        return
                    buf += chunk
                    frames, buf = extract_jpegs(buf)
                    for jpeg in frames:
                        self.got_at = time.time()
                        self.fails = 0
                        self.face_channel._publish(self.menders["face"].mend(jpeg))
                    if len(buf) > 8 * 1024 * 1024:
                        buf = b""
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except OSError:
                        pass

        t = threading.Thread(target=reader, daemon=True)
        t.start()
        return srv, port, holder

    def _read_stream(self):
        # A page that keeps coming back must not relaunch it faster either.
        wait = self.failed_at + self.retry_wait() - time.time() if self.fails else 0
        if wait > 0:
            time.sleep(wait)
        self._apply_uvc_safe()
        stop = threading.Event()
        turn, mirror = self.turn, self.mirror
        cmd = turned(self.run, turn, mirror)
        face_srv = None
        face_holder = {}
        if self.face_channel is not None:
            face_srv, port, face_holder = self._start_face_listener(stop)
            sink = "tcp://127.0.0.1:%d" % port
            cmd = [str(a).replace("{face_port}", str(port)).replace("{face_sink}", sink) for a in cmd]

        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        self.got_at = time.time()
        self.fails += 1                # until a picture arrives
        # A camera that stops sending leaves the read waiting forever, and
        # nothing else would end the reader: this ends it after STALL.

        def watchdog():
            while not stop.wait(1.0):
                if time.time() - self.got_at > STALL:
                    proc.kill()
                    return
        threading.Thread(target=watchdog, daemon=True).start()
        try:
            buf = b""
            idle_since = None
            while True:
                with self.cond:                # the same reload grace as a board
                    if self.total_viewers():
                        idle_since = None
                    elif idle_since is None:
                        idle_since = time.time()
                    elif time.time() - idle_since > IDLE_CLOSE:
                        return                 # nobody watching: let the webcam go
                if self.turn != turn or self.mirror != mirror:
                    self.fails = 0
                    return                 # _pull starts it again, turned
                chunk = proc.stdout.read1(65536)
                if not chunk:
                    raise RuntimeError(self.GONE)
                buf += chunk
                buf = self._take_jpegs(buf)
                if len(buf) > 4 * 1024 * 1024:
                    raise RuntimeError("the PC camera sent a picture that never ended")
        finally:
            if self.fails:
                self.failed_at = time.time()
            stop.set()
            if face_holder.get("conn") is not None:
                try:
                    face_holder["conn"].close()
                except OSError:
                    pass
            if face_srv is not None:
                try:
                    face_srv.close()
                except OSError:
                    pass
            proc.kill()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                pass

    def _take_jpegs(self, buf):
        """Publish every whole JPEG (FFD8 ... FFD9) in `buf`; return the rest."""
        frames, tail = extract_jpegs(buf)
        for jpeg in frames:
            self.got_at = time.time()
            self.fails = 0
            self._publish(self.menders["main"].mend(jpeg))
        return tail
