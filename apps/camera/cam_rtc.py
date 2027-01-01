"""The Hub's side of the H.264 live view (/api/dev/cam.rtc): who may watch, and
the helper process that sends the video (rtc_service.py, user 2027-01-01)."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import voice_helper

BODY_MAX = 30000
RETRY_AFTER_FAIL = 60       # a helper that cannot run is not started for every viewer


class RtcHelper(voice_helper.VoiceHelper):
    SCRIPT = ("apps", "camera", "rtc_service.py")
    NAME = "camera video helper"


class Bridge:
    def __init__(self):
        self.hub = self.helper = None
        self._failed = 0.0

    def bind(self, hub):
        self.hub, self.helper = hub, None

    def settings(self):
        got = {"port": 8771, "autoStart": True, "startSeconds": 30,
               "log": ".local/camera/rtc.log"}
        try:
            cfg = self.hub.registry.load(self.hub.asset("config", "camera_rtc.json"))
            got.update(cfg)
        except Exception:                                   # noqa: BLE001 - defaults
            pass
        if os.environ.get("MICE_CAM_RTC_AUTOSTART") == "0":
            got["autoStart"] = False
        return got

    def url(self):
        port = os.environ.get("MICE_CAM_RTC_PORT") or self.settings()["port"]
        return "http://127.0.0.1:%d" % int(port), ""

    def start(self, hub_port):
        """The helper was not answering: start it, unless it just failed."""
        if self.helper is None:
            env = self.hub.hub_api_resources.child_environment
            self.helper = RtcHelper(
                self.url, self.settings,
                root=self.hub.asset(*RtcHelper.SCRIPT).parents[2], data=self.hub.DATA,
                env=lambda: dict(env(), MICE_HUB_PORT=str(hub_port)))
        if not self.helper.auto() or time.monotonic() - self._failed < RETRY_AFTER_FAIL:
            return False
        state = self.helper.state()
        if state.get("exited") is not None:
            self._failed = time.monotonic()
            self.helper._proc = None        # the next try, later, starts a new one
            return False
        return bool(self.helper.start().get("ok"))

    def offer(self, handler, method, q):
        """POST /api/dev/cam.rtc?dev= {sdp} -> {ok, sdp}. Anything else keeps MJPEG."""
        def no(code, why, **more):
            handler.close_connection = True
            handler.drain()
            return handler.send_json(dict({"ok": False, "error": why}, **more), code=code)

        dev = (q.get("dev") or [""])[0]
        ctype = (handler.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        try:
            length = int(handler.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if method != "POST" or ctype != "application/json" or not 0 < length <= BODY_MAX:
            return no(400, "not a video offer")
        if not handler.origin_is_hub():
            return no(403, "only this hub's pages may ask for video")
        if not dev or dev.startswith("hub:"):
            return no(501, "video is not sent for a camera on another PC")
        if self.hub.cam_stream.refused(handler, dev):       # same login rule as the picture
            return None
        client = handler.client_address[0]
        addresses = [client] + (list(self.hub.lan_ips()) if self.hub.is_self(client) else [])
        query = {"dev": dev, "address": ",".join(addresses)}
        stream = (q.get("stream") or [""])[0]
        if stream:
            query["stream"] = stream
        req = urllib.request.Request(
            self.url()[0] + "/offer?" + urllib.parse.urlencode(query), data=handler.body(),
            method="POST", headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return handler.send_bytes(r.read(), "application/json")
        except urllib.error.HTTPError as e:
            return handler.send_bytes(e.read(), "application/json", e.code)
        except (urllib.error.URLError, OSError) as e:
            starting = voice_helper.refused(e) and self.start(handler.server.server_address[1])
            return handler.send_json({"ok": False, "starting": starting,
                                      "error": "the video helper is not running"}, code=503)


_bridge = Bridge()
bind = _bridge.bind
offer = _bridge.offer
