"""Camera app HTTP stream and snapshot owner (/api/dev/cam.stream, /api/dev/cam.jpg).

Moved out of main_python/main.py into apps/camera/ so the camera app owns
capture (cam_sources.py), shared fan-out (cam_relay.py), and MJPEG/JPEG
delivery in one place. The hub keeps /api/dev/cam.stream and /api/dev/cam.jpg
working by delegating here with no duplicate functions.
"""
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_MAIN_PYTHON = _HERE.parent.parent / "main_python"
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if _MAIN_PYTHON.is_dir() and str(_MAIN_PYTHON) not in sys.path:
    sys.path.insert(0, str(_MAIN_PYTHON))

import cam_relay                                           # noqa: E402
import cam_sources                                         # noqa: E402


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

        relay.join()
        seen, jpeg = 0, b""
        if cam_sources.is_hub_read(dev):
            seen, jpeg = relay.next_frame(0)
            if jpeg is None:
                relay.leave()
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
        try:
            while True:
                if not jpeg:
                    seen, jpeg = relay.next_frame(seen)
                if jpeg is None:
                    break
                handler.wfile.write(
                    b"\r\n--MICE\r\nContent-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(jpeg)).encode() +
                    b"\r\n\r\n" + jpeg)
                jpeg = b""
        except Exception:                                  # noqa: BLE001
            pass
        finally:
            relay.leave()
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
            relay.join()
            try:
                _seen, jpeg = relay.next_frame(0)
            finally:
                relay.leave()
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


def serve_jpg(handler, dev, q):
    return _service.serve_jpg(handler, dev, q)
