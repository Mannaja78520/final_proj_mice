"""The hub's one list of cameras (user 2026-11-23), and adding / removing them.

    GET  /api/cameras                every camera: ESP32-CAM boards, this PC's
                                     webcams, links and demo cameras people added
         ?face=1                     only the ones the face watcher reads
    GET  /api/cameras/kinds          what kinds can be added (config/cameras.json)
    POST /api/cameras/add            {name, kind, value}  (login)
    POST /api/cameras/remove         {id}                 (login)
    POST /api/cameras/face           {dev, on}            (login)
    POST /api/cameras/turn           {dev, deg}           (login)
    POST /api/cameras/mirror         {dev, on}            (login)
    POST /api/cameras/live           {dev, on}            (login; start live view on open)
    POST /api/cameras/use-old        {dev, from}          (login; settings of a camera that moved)
    GET  /api/cameras/virtual        virtual camera status and driver readiness
    POST /api/cameras/virtual        {dev, on}            (login, default OFF)
    GET  /api/cameras/health         versioned camera app status/health (standalone or integrated)
    POST /api/cameras/push?id=&name= one JPEG from another device's browser (login)
    GET  /api/cameras/web            the https address that device opens (send.html)

Pictures are not here: any camera in the list is watched at
/api/dev/cam.stream?dev=<dev> (live) and /api/dev/cam.jpg?dev=<dev> (one
picture), the same URLs boards always had, so every page and program reads
every camera the same way.
"""
import json
import threading
import time

import cam_relay
import cam_sources
import cam_web
import hub_https
import camera_share
import virtual_cam

NOT_MINE = object()
_hub = None


def bind(hub):
    global _hub
    _hub = hub
    cam_sources.bind(hub)
    virtual_cam.bind(hub)


def boards():
    """ESP32 cameras by WiFi, and the ones only a cable reaches."""
    out, seen = [], set()
    try:
        mods = _hub.scan_modules(False)
    except Exception:                                        # noqa: BLE001
        mods = []
    for m in mods:
        if m.get("type") == "cam" and m.get("ip"):
            seen.add(str(m.get("chip") or m.get("id")))
            out.append({"dev": "wifi:" + m["ip"], "name": m.get("name"), "id": m.get("id"),
                        "chip": m.get("chip")})
    try:
        for u in _hub.probe_usb_all(False):
            m = u.get("module")
            if m and m.get("type") == "cam" and str(m.get("chip") or m.get("id")) not in seen:
                out.append({"dev": "usb:" + u["port"], "name": m.get("name"), "id": m.get("id"),
                            "chip": m.get("chip")})
    except Exception:                                        # noqa: BLE001
        pass
    return out


def cameras():
    return cam_sources.listing(boards(), cam_relay.pc_devices(_hub.hub_api_faces.pc_camera()))


_watcher_tried = [0.0]


def keep_once():
    """Switch back on what was left on (user 2026-12-23): the virtual camera and
    face recognition, with no page open. A camera plugged back in counts too."""
    data = cam_sources.load()
    kept = data["cams"].values()
    if not data["face"] and not any(c.get("share") or c.get("face") for c in kept):
        return
    rows = cameras()
    share = next((r for r in rows if r["share"] and r["live"]), None)
    if share:
        now = virtual_cam.status()
        if not now.get("enabled") or now.get("dev") != share["dev"]:
            virtual_cam.start(share["dev"])
    if any(r["face"] for r in rows) and time.time() - _watcher_tried[0] > 60:
        _watcher_tried[0] = time.time()
        _hub.hub_api_faces.start_watcher(wait=0)


def keep_loop(every=10.0):
    while True:
        try:
            keep_once()
        except Exception as e:                               # noqa: BLE001
            print("  cameras: could not switch one back on: %s" % e)
        time.sleep(every)


def start_keeper():
    threading.Thread(target=keep_loop, name="mice-camera-keep", daemon=True).start()


class CamerasRoutes:
    def _viewer_details_allowed(self):
        """This PC, or someone logged in. Anything unsure hides the detail."""
        try:
            return bool(_hub.is_self(self.client_address[0]) or self.logged_in())
        except (AttributeError, IndexError, TypeError):
            return False

    def api_cameras(self, method, path, q):
        if not path.startswith("/api/cameras"):
            return NOT_MINE
        if path == "/api/cameras" and method == "GET":
            rows = cameras()
            if (q.get("face") or [""])[0] == "1":
                rows = [r for r in rows if r["face"]]
            if not self._viewer_details_allowed():
                # who and how long is for everyone; addresses are not
                for r in rows:
                    r["viewerList"] = [dict(v, detail="") for v in r.get("viewerList") or []]
            return self.send_json({"ok": True, "cameras": rows})
        if path == "/api/cameras/kinds" and method == "GET":
            kinds = cam_sources.config().get("kinds") or {}
            return self.send_json({"ok": True, "kinds": [
                {"kind": k, "label": v.get("label", k), "hint": v.get("hint", ""),
                 "needs": v.get("needs", "")} for k, v in kinds.items()]})
        if path == "/api/cameras/virtual" and method == "GET":
            return self.send_json(virtual_cam.status())
        if path == "/api/cameras/people" and method == "GET":
            dev, name = ((q.get(k) or [""])[0][:200] for k in ("dev", "name"))
            if not dev:
                return self.send_err("which camera?")
            return self.send_json(_hub.hub_api_faces.people_at(dev, name, self.logged_in()))
        if path == "/api/cameras/health" and method == "GET":
            alone_ref = getattr(_hub, "ALONE", None)
            is_standalone = bool(alone_ref[0] if isinstance(alone_ref, list) and alone_ref else alone_ref)
            return self.send_json(camera_share.health(
                "camera",
                port=getattr(_hub, "PORT", 0),
                standalone=is_standalone,
                extra={"virtualCamera": bool(virtual_cam.status().get("active"))}))
        if path == "/api/cameras/push" and method == "POST":
            sid, name = ((q.get(k) or [""])[0][:200] for k in ("id", "name"))
            if int(self.headers.get("Content-Length") or 0) > cam_web.MAX_FRAME:
                # read it first: closing on an unread body breaks the pipe on the sender
                self.close_connection = True
                self.drain()
                return self.send_err("that picture is too big", 413)
            jpeg = self.body(limit=cam_web.MAX_FRAME)
            why = cam_web.push(sid, name, jpeg)
            if why:
                return self.send_err(why)
            return self.send_json({"ok": True})
        if path == "/api/cameras/web" and method == "GET":
            return self.send_json({"ok": True, "url": hub_https.sender_url()})
        if method != "POST" or path not in ("/api/cameras/add", "/api/cameras/remove",
                                             "/api/cameras/face", "/api/cameras/turn",
                                             "/api/cameras/virtual", "/api/cameras/live",
                                             "/api/cameras/use-old",
                                             "/api/cameras/mirror"):
            return NOT_MINE
        try:
            d = json.loads(self.body().decode() or "{}")
        except ValueError:
            return self.send_err("that request was not readable")
        if not isinstance(d, dict):
            return self.send_err("that request was not readable")
        if path == "/api/cameras/virtual":
            if not bool(d.get("on")):
                cam_sources.stop_sharing()
                virtual_cam.stop()
                return self.send_json(virtual_cam.status())
            dev = str(d.get("dev") or "")
            if not dev or len(dev) > 200:
                return self.send_err("which camera?")
            ok, why = virtual_cam.start(dev)
            if not ok:
                return self.send_err(why, 503)
            cam_sources.set_pref(dev, "share", True)
            return self.send_json(virtual_cam.status())
        if path == "/api/cameras/add":
            src, why = cam_sources.add(d.get("name"), str(d.get("kind") or ""),
                                       str(d.get("value") or ""))
            if why:
                return self.send_err(why)
            return self.send_json({"ok": True, "dev": "cam:" + src["id"], "id": src["id"]})
        if path == "/api/cameras/remove":
            if not cam_sources.remove(str(d.get("id") or "")):
                return self.send_err("no added camera has that id", 404)
            return self.send_json({"ok": True})
        dev = str(d.get("dev") or "")
        if not dev or len(dev) > 200:
            return self.send_err("which camera?")
        if path == "/api/cameras/turn":
            if not cam_sources.set_turn(dev, d.get("deg")):
                return self.send_err("turn by 0, 90, 180 or 270")
            return self.send_json({"ok": True})
        if path == "/api/cameras/mirror":
            cam_sources.set_mirror(dev, bool(d.get("on")))
            return self.send_json({"ok": True})
        if path == "/api/cameras/use-old":
            if not cam_sources.use_old(dev, str(d.get("from") or "")):
                return self.send_err("no earlier settings to use for this camera", 404)
            return self.send_json({"ok": True})
        if path == "/api/cameras/live":
            cam_sources.set_pref(dev, "live", bool(d.get("on")))
            return self.send_json({"ok": True})
        cam_sources.set_face(dev, bool(d.get("on")))
        return self.send_json({"ok": True})
