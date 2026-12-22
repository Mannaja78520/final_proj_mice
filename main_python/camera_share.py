"""Shared standalone/integrated camera-sharing helper for camera, faces, and voice.

One small module imported by all three apps so there is no copied claim or
health-reporting code. Delegates all peer/claim storage to main_python/peers.py.

Rules:
- With no camera app running, the first app takes the physical camera; a second
  app sees the live owner and receives a clear 4-language busy notice (install
  or open the MICE Camera app to share), never a raw open error.
- When the camera app (or full hub with cap "camera") is running, callers get
  its shared /api/dev/cam.stream URL instead of opening the webcam twice.
- Every app exposes a versioned health payload (schemaVersion "1") without
  making circular HTTP calls to other apps.
"""
import urllib.parse

import peers

SCHEMA_VERSION = "1"
BUSY_CODE = "camera_busy_install_camera_app"

BUSY_NOTICE = {
    "en": "Camera is in use by another app. Install or open the MICE Camera app to share one camera across apps.",
    "th": "กล้องกำลังถูกใช้งานโดยแอปอื่น กรุณาติดตั้งหรือเปิดแอป MICE Camera เพื่อแชร์กล้องให้ใช้ร่วมกันได้",
    "zh": "摄像头正被其他应用占用。请安装或打开 MICE Camera 应用以在多个应用之间共享摄像头。",
    "ja": "カメラは別のアプリが使用中です。複数のアプリで共有するには MICE Camera アプリをインストールまたは開いてください。",
}


def _stream_url(base_url, dev, stream=""):
    url = base_url.rstrip("/") + "/api/dev/cam.stream?dev=" + urllib.parse.quote(str(dev))
    if stream:
        url += "&stream=" + urllib.parse.quote(str(stream))
    return url


class CameraShare:
    """Coordinates single-owner physical camera claims and versioned app health."""

    def __init__(self, peers_mod=None):
        self._peers = peers_mod or peers

    def hub_peer(self, skip_port=None):
        found = self._peers.peers(app="hub", skip_port=skip_port)
        return found[0] if found else None

    def camera_peer(self, skip_port=None):
        return self._peers.find("camera", skip_port=skip_port)

    def busy_notice(self, lang="en", owner=None):
        code = str(lang or "en").split("-")[0].lower()
        msg = BUSY_NOTICE.get(code, BUSY_NOTICE["en"])
        return {
            "code": BUSY_CODE,
            "message": msg,
            "messages": dict(BUSY_NOTICE),
            "owner": owner or {},
        }

    def _owner_serves_stream(self, owner):
        if not isinstance(owner, dict) or not owner.get("port"):
            return False
        port = int(owner["port"])
        for peer in self._peers.peers(cap="camera"):
            if int(peer.get("port") or 0) == port:
                return True
        return False

    def acquire(self, dev, port, app_id="app", stream="", can_share_stream=False):
        """Acquire `dev` as owner, attach to a live camera-sharing peer, or return a busy notice."""
        port = int(port)
        if app_id != "camera":
            cam = self.camera_peer(skip_port=port)
            if cam and cam.get("url"):
                return {
                    "ok": True,
                    "mode": "shared",
                    "owner": cam,
                    "streamUrl": _stream_url(cam["url"], dev, stream=stream),
                    "code": "",
                    "notice": None,
                    "error": "",
                }
        mine, owner = self._peers.claim_camera(dev, port)
        if mine:
            return {
                "ok": True,
                "mode": "owner",
                "owner": {"app": app_id, "port": port},
                "streamUrl": "",
                "code": "",
                "notice": None,
                "error": "",
            }
        if owner and owner.get("url") and (can_share_stream or self._owner_serves_stream(owner)):
            return {
                "ok": True,
                "mode": "shared",
                "owner": owner,
                "streamUrl": _stream_url(owner["url"], dev, stream=stream),
                "code": "",
                "notice": None,
                "error": "",
            }
        notice = self.busy_notice(owner=owner)
        return {
            "ok": False,
            "mode": "busy",
            "owner": owner or {},
            "streamUrl": "",
            "code": BUSY_CODE,
            "notice": notice,
            "error": notice["message"],
        }

    def release(self, dev, port):
        self._peers.release_camera(dev, int(port))

    def health(self, app_id, port=0, *, standalone=False, extra=None):
        """Versioned status/health payload; reads local peer files only (no circular HTTP calls)."""
        port = int(port or 0)
        hub_present = (not standalone) or bool(self.hub_peer(skip_port=port or None))
        camera_present = (app_id == "camera") or (not standalone) or bool(self.camera_peer(skip_port=port or None))
        out = {
            "ok": True,
            "schemaVersion": SCHEMA_VERSION,
            "app": str(app_id),
            "port": port,
            "standalone": bool(standalone),
            "mode": "standalone" if standalone else "integrated",
            "hubPresent": bool(hub_present),
            "cameraAppPresent": bool(camera_present),
        }
        if extra:
            out.update(extra)
        return out


_default = CameraShare()


def hub_peer(skip_port=None):
    return _default.hub_peer(skip_port=skip_port)


def camera_peer(skip_port=None):
    return _default.camera_peer(skip_port=skip_port)


def busy_notice(lang="en", owner=None):
    return _default.busy_notice(lang=lang, owner=owner)


def acquire(dev, port, app_id="app", stream="", can_share_stream=False):
    return _default.acquire(dev, port, app_id=app_id, stream=stream, can_share_stream=can_share_stream)


def release(dev, port):
    return _default.release(dev, port)


def health(app_id, port=0, *, standalone=False, extra=None):
    return _default.health(app_id, port=port, standalone=standalone, extra=extra)
