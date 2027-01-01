"""Camera app HTTP stream and snapshot owner (/api/dev/cam.stream, /api/dev/cam.jpg).

Moved out of main_python/main.py into apps/camera/ so the camera app owns
capture (cam_sources.py), shared fan-out (cam_relay.py), and MJPEG/JPEG
delivery in one place. The hub keeps /api/dev/cam.stream and /api/dev/cam.jpg
working by delegating here with no duplicate functions.
"""
import io
import json
import re
import socket
import sys
import threading
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_MAIN_PYTHON = _HERE.parent.parent / "main_python"
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if _MAIN_PYTHON.is_dir() and str(_MAIN_PYTHON) not in sys.path:
    sys.path.insert(0, str(_MAIN_PYTHON))

import cam_relay                                           # noqa: E402
import cam_sources                                         # noqa: E402


def identify_viewer(handler, q, snapshot=False):
    """Classify a stream/snapshot viewer as (kind, detail) for the Cameras card."""
    who = ((q.get("who") or [""])[0] or "").strip().lower()
    stream = ((q.get("stream") or [""])[0] or "").strip().lower()
    headers = getattr(handler, "headers", None) or {}
    referer = str(headers.get("Referer") or "")
    ua = str(headers.get("User-Agent") or "")
    addr = getattr(handler, "client_address", None)
    host = str(addr[0]) if isinstance(addr, (tuple, list)) and addr else ""
    remote = host if host and host not in ("127.0.0.1", "::1", "localhost") else ""

    kind, detail = "", ""
    if who in ("live", "window", "faces", "virtual", "photobooth", "snapshot"):
        kind = who
    elif snapshot:
        kind = "snapshot"
    elif stream == "face":
        kind = "faces"
    elif "/app/camera/watch.html" in referer:
        kind = "window"
    elif "/app/camera/" in referer:
        kind = "live"
    elif "/app/faces/" in referer:
        kind = "faces"
    elif "photobooth" in referer.lower() or ":8121/" in referer or ":8131/" in referer:
        kind = "photobooth"
    else:
        ua_low = ua.lower()
        for needle, label in (
            ("python", "Python"),
            ("urllib", "Python"),
            ("requests", "Python"),
            ("httpx", "Python"),
            ("lavf", "FFmpeg"),
            ("ffmpeg", "FFmpeg"),
            ("vlc", "VLC"),
            ("obs", "OBS"),
            ("opencv", "OpenCV"),
            ("curl", "curl"),
        ):
            if needle in ua_low:
                kind, detail = "program", label
                break
        if not kind:
            if any(b in ua_low for b in ("mozilla", "chrome", "edg/", "safari", "firefox")):
                kind = "browser"
            else:
                kind = "program"
                first = ua.strip().split(" ", 1)[0].split("/", 1)[0][:24]
                if first:
                    detail = first

    if remote:
        detail = ("%s · %s" % (detail, remote)) if detail else remote
    return kind or "other", detail[:80]


def _relay_join(relay, who, detail):
    try:
        return relay.join(who=who, detail=detail)
    except TypeError:
        relay.join()
        return None


def _relay_leave(relay, token):
    try:
        relay.leave(token)
    except TypeError:
        relay.leave()


# A slow screen or weak WiFi (user 2027-01-01): a viewer that asks with
# fit=auto gets a smaller picture while the network cannot take the full one,
# the way a video site changes quality without restarting. Measured by how long
# sending takes. Without fit=auto nothing changes: programs keep the original.
FIT_SIZES = (None, (854, 70), (640, 60), (426, 55))   # (width, JPEG quality)
FIT_SNDBUF = 64 * 1024      # a big send buffer is old pictures waiting in line
FIT_WINDOW = 1.5            # seconds between decisions
FIT_DOWN = 0.6              # sending took this share of the time: go smaller
FIT_UP = 0.15               # this little: try one step bigger
FIT_UP_WAIT = 6.0           # seconds at one size before trying bigger

def smaller(relay, seq, jpeg, step):
    """`jpeg` at FIT_SIZES[step]; the original when it cannot be made smaller."""
    if not step:
        return jpeg
    # Kept on the relay itself: it goes when the relay goes, and one camera never waits for another.
    cache = relay.__dict__.setdefault("_small", {})
    with relay.__dict__.setdefault("_small_lock", threading.Lock()):
        got = cache.get(step)
        if got and got[0] == seq:
            return got[1]
        try:
            from PIL import Image
            width, quality = FIT_SIZES[step]
            buf = io.BytesIO()
            with Image.open(io.BytesIO(jpeg)) as img:
                # A camera already this narrow is only compressed harder.
                size = (min(width, img.width), max(1, img.height * min(width, img.width) // img.width))
                img.draft("RGB", size)
                img.convert("RGB").resize(size, Image.BILINEAR).save(buf, "JPEG", quality=quality)
            if buf.tell() < len(jpeg):
                jpeg = buf.getvalue()
        except Exception:                                  # noqa: BLE001 - no PIL, odd bytes
            pass
        cache[step] = (seq, jpeg)
        return jpeg


class Fit:
    """Which size ONE viewer gets, from how long its sends block."""

    def __init__(self, now=None):
        self.step = 0
        self.wait = FIT_UP_WAIT
        self.since = self.start = time.monotonic() if now is None else now
        self.busy = 0.0
        self.tried_up = False

    def sent(self, seconds, now=None):
        now = time.monotonic() if now is None else now
        self.busy += seconds
        span = now - self.start
        if span < FIT_WINDOW:
            return
        share, self.busy, self.start = self.busy / span, 0.0, now
        if self.tried_up and now - self.since >= self.wait:     # the bigger size held
            self.tried_up, self.wait = False, FIT_UP_WAIT
        if share > FIT_DOWN and self.step < len(FIT_SIZES) - 1:
            # Bigger did not hold: wait longer before trying it again.
            if self.tried_up:
                self.wait = min(60.0, self.wait * 2)
            self.step, self.since, self.tried_up = self.step + 1, now, False
        elif share < FIT_UP and self.step and now - self.since >= self.wait:
            self.step, self.since, self.tried_up = self.step - 1, now, True


# The Fit of each open view that gave itself an id (v=), so its page can ask how
# small its picture is now and change to video (cam_rtc.py).
VIEWS = {}
VIEWS_MAX = 200


def fit_step(view):
    fit = VIEWS.get(view)
    return fit.step if fit else 0


class CameraStreamService:
    """Serves MJPEG live streams and single JPEG frames for all camera types."""

    def __init__(self, hub=None):
        self._hub = hub

    def bind(self, hub):
        self._hub = hub

    def _pc_cfg(self):
        return self._hub.hub_api_faces.pc_camera()

    def _private(self, handler, dev):
        """Another device's camera shows a person: someone on the network logs
        in first. This PC (its pages, the face watcher) needs no login."""
        if (not dev.startswith("web:") or self._hub.is_self(handler.client_address[0])
                or handler.logged_in()):
            return False
        handler.send_bytes(json.dumps({"ok": False, "need_login": True,
                                       "error": "log in to see this camera"}).encode(), code=401)
        return True

    def serve_stream(self, handler, dev, q):
        """Stream MJPEG frames for a PC webcam, added link, or WiFi ESP32-CAM."""
        if self._private(handler, dev):
            return None
        if cam_sources.is_hub_read(dev):
            stream = (q.get("stream") or [""])[0]
            relay, why = cam_sources.relay_for(dev, self._pc_cfg(), stream=stream)
            if relay is None:
                return handler.send_err(why, 503)
            left = relay.cooling()
            if left > 0:
                return handler.send_bytes(
                    json.dumps({"ok": False, "busy": True, "error": relay.why()}).encode(),
                    code=503, headers=[("Retry-After", str(int(left) + 1))])
        else:
            kind, addr, _bus, peer = self._hub.parse_dev(dev)
            if kind != "wifi" or peer:
                return handler.send_err(
                    "a live view cannot come down the USB/RS485 cable — "
                    "open this module over WiFi", 501)
            relay = cam_relay.CamRelay.get(addr)

        who, detail = identify_viewer(handler, q)
        token = _relay_join(relay, who, detail)
        seen, jpeg = 0, b""
        try:                    # everything after join(), so a dropped caller always leaves
            if cam_sources.is_hub_read(dev):
                seen, jpeg = relay.next_frame(0)
                if jpeg is None:
                    return handler.send_bytes(
                        json.dumps({"ok": False, "busy": True, "error": relay.why()}).encode(),
                        code=503, headers=[("Retry-After", str(int(relay.retry_wait()) + 1))])

            handler.send_response(200)
            handler.send_header("Content-Type",
                                "multipart/x-mixed-replace; boundary=MICE")
            handler.send_header("Cache-Control", "no-store")
            handler.send_header("Connection", "close")
            handler.close_connection = True
            handler.end_headers()
            fit, view = None, (q.get("v") or [""])[0]
            try:
                if (q.get("fit") or [""])[0] == "auto":
                    fit = Fit()
                    if re.fullmatch(r"[A-Za-z0-9]{8,32}", view) and len(VIEWS) < VIEWS_MAX:
                        VIEWS[view] = fit
                    conn = getattr(handler, "connection", None)
                    if conn is not None:
                        try:
                            conn.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, FIT_SNDBUF)
                        except OSError:         # a smaller buffer only helps; the stream goes on
                            pass
                while True:
                    if not jpeg:
                        seen, jpeg = relay.next_frame(seen)
                    if jpeg is None:
                        break
                    if fit:
                        jpeg = smaller(relay, seen, jpeg, fit.step)
                        began = time.monotonic()
                    handler.wfile.write(
                        b"\r\n--MICE\r\nContent-Type: image/jpeg\r\n"
                        b"Content-Length: " + str(len(jpeg)).encode() +
                        b"\r\n\r\n" + jpeg)
                    if fit:
                        fit.sent(time.monotonic() - began)
                    jpeg = b""
            except Exception:                                  # noqa: BLE001
                pass
            finally:
                if fit is not None and VIEWS.get(view) is fit:
                    del VIEWS[view]
        finally:
            _relay_leave(relay, token)
        return None

    def serve_jpg(self, handler, dev, q):
        """Return one JPEG frame from the shared relay or WiFi ESP32-CAM."""
        if self._private(handler, dev):
            return None
        if cam_sources.is_hub_read(dev):
            stream = (q.get("stream") or [""])[0]
            relay, why = cam_sources.relay_for(dev, self._pc_cfg(), stream=stream)
            if relay is None:
                return handler.send_err(why, 503)
            who, detail = identify_viewer(handler, q, snapshot=True)
            token = _relay_join(relay, who, detail)
            try:
                _seen, jpeg = relay.next_frame(0)
            finally:
                _relay_leave(relay, token)
            if jpeg is None:
                return handler.send_err(relay.why(), 503)
            return handler.send_bytes(jpeg, "image/jpeg")

        kind, addr, _bus, peer = self._hub.parse_dev(dev)
        if kind != "wifi" or peer:
            return handler.send_err(
                "a picture cannot come down the USB/RS485 cable — "
                "open this module over WiFi to see the camera", 501)
        return handler.send_bytes(
            self._hub.wifi_get(addr, "/api/cam.jpg"), "image/jpeg")


_service = CameraStreamService()


def bind(hub):
    _service.bind(hub)


def serve_stream(handler, dev, q):
    return _service.serve_stream(handler, dev, q)


def refused(handler, dev):
    """True (and answered 401) when this viewer must log in for this camera."""
    return _service._private(handler, dev)


def serve_jpg(handler, dev, q):
    return _service.serve_jpg(handler, dev, q)
