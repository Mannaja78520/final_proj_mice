"""The hub's door to the face watcher's rules (system A8-1).

    GET  /api/faces/rules     the words, cameras and milestones, as the watcher has them
    POST /api/faces/rules     {rules}: save them (login - hub_auth GATED_POST)
    GET  /api/faces/enroll/link   the sign-up page's address for a phone (for the QR)
    GET  /api/faces/backup    is the Sheet/Drive backup on (never the address or secret)
    POST /api/faces/backup    {on, url, secret}: set it (login - hub_auth GATED_POST)
    GET  /api/faces/keep      cameras whose pictures the face app may keep
    POST /api/faces/keep      {camera, on} (login - hub_auth GATED_POST)
    GET  /api/faces/log-store where the sighting log is, and its second copy
    POST /api/faces/log-store {copyTo} (login - hub_auth GATED_POST)
    GET  /api/faces/sightings           the newest sightings (signed in only)
    GET  /api/faces/sightings/picture   the picture of one of them (signed in only)
    POST /api/faces/start     start Reconize (their start file) AND our watcher (A11-1)
                              ?only=watcher: just ours (Voice, A42-4)

The watcher (apps/faces/service.py) listens on this PC only and is the ONE
writer of apps/faces/rules.json: it checks the rules before it writes, and it
reads them again on the next arrival, so a save needs no restart. A page
anywhere on the WiFi saves through here, where the login is, and never talks
to the watcher itself.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode
from pathlib import Path

NOT_MINE = object()
_hub = None


def bind(hub):
    global _hub
    _hub = hub


def watcher():
    """Where the watcher answers: config/faces.json, read per call (MICE_FACES_CONFIG
    points a check at its own watcher)."""
    path = Path(os.environ.get("MICE_FACES_CONFIG") or _hub.asset("config", "faces.json"))
    try:
        cfg = _hub.registry.load(path)
    except Exception:                                        # noqa: BLE001
        cfg = {}
    return str((cfg or {}).get("service") or "http://127.0.0.1:8769").rstrip("/")


def pc_camera():
    """config/faces.json pcCamera: how this PC's webcam is read (cam_relay)."""
    path = Path(os.environ.get("MICE_FACES_CONFIG") or _hub.asset("config", "faces.json"))
    try:
        return (_hub.registry.load(path) or {}).get("pcCamera") or {}
    except Exception:                                        # noqa: BLE001
        return {}


def people_at(dev, name, staff):
    """Who the face watcher sees at one Cameras-page card right now. It only
    reads their answer: no picture is looked at a second time (user
    2026-12-24). Counts are for everyone; names and codenames only for a
    logged-in person, as in the command room."""
    none = {"ok": True, "watching": False, "known": 0, "unknown": 0, "people": []}
    got, code = ask("GET", what="/present", timeout=2)
    if code != 200 or not isinstance(got, dict):
        return none
    watched = got.get("cameras") or []
    # config/faces.json look.cameras keeps its own name for a camera, and
    # "pc:" there means this PC's first webcam.
    path = Path(os.environ.get("MICE_FACES_CONFIG") or _hub.asset("config", "faces.json"))
    try:
        fixed = ((_hub.registry.load(path) or {}).get("look") or {}).get("cameras") or []
    except Exception:                                        # noqa: BLE001
        fixed = []
    first = ""
    if dev.startswith("pc:") and any(c.get("dev") == "pc:" for c in fixed):
        first = next(iter(_hub.cam_relay.pc_devices(pc_camera())), "")
    names = [c.get("name") for c in fixed
             if c.get("dev") == dev or (c.get("dev") == "pc:" and first and dev == "pc:" + first)]
    # The card's own name counts only when faces.json has not given that
    # name to another camera.
    if name not in [c.get("name") for c in fixed]:
        names.append(name)
    camera = next((n for n in names if n and n in watched), "")
    if not camera:
        return none
    query = {"camera": camera}
    if staff:
        query["codenames"] = "1"
    got, code = ask("GET", what="/present?" + urlencode(query), timeout=4)
    if (code != 200 or not isinstance(got, dict) or got.get("from") != "look"
            or not got.get("looking")):
        return none
    unknown = int(got.get("unknownNow") or 0)
    known = max(0, int(got.get("facesNow") or 0) - unknown)
    people = []
    if staff:
        # A codename comes from their list, so only a registered person has one.
        codes = got.get("codenames") or {}
        for p in got.get("people") or []:
            people.append({"name": p.get("callAs") or p.get("who") or "",
                           "codename": codes.get(p.get("who"), "")})
    return {"ok": True, "watching": True, "known": known, "unknown": unknown,
            "people": people, "named": bool(staff)}


def ask(method, body=None, what="/rules", timeout=5):
    """(answer, http code). The hub is a program on this PC to the watcher:
    JSON, and no Origin, which is exactly what the watcher lets in."""
    req = urllib.request.Request(watcher() + what, method=method,
                                 data=json.dumps(body).encode("utf-8") if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8")), 200
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8")), e.code
        except Exception:                                    # noqa: BLE001
            return {"ok": False, "error": "the face helper refused (%s)" % e.code}, 502
    except Exception as e:                                   # noqa: BLE001
        return {"ok": False, "watcherDown": True,
                # The command is for the technical switch, not the surface
                # (A41-2): the page's button starts it for a designer.
                "error": "the face helper is not running on this PC, so the rules "
                         "cannot be read or saved. Press Start following Reconize.",
                "detail": "python apps/faces/service.py · %s" % e}, 503


def watcher_up(timeout=0.8):
    try:
        with urllib.request.urlopen(watcher() + "/health", timeout=timeout) as r:
            return r.getcode() == 200
    except Exception:                                        # noqa: BLE001
        return False


def _cloud_enroll_url():
    root = Path(sys.executable).parent.parent if getattr(sys, "frozen", False) else _hub.HERE.parent
    apps_parent = str(_hub.asset("apps", "faces").parents[1])
    if apps_parent not in sys.path:
        sys.path.append(apps_parent)
    try:
        from apps.faces.enroll_cloud import public_enroll_url
        return public_enroll_url(root)
    except Exception:                                        # noqa: BLE001
        return ""


_started = {}


def start_watcher(wait=15.0):
    """(state, why, detail). Our watcher, hidden, on the port config/faces.json
    names - so the hub and the watcher can never disagree about where it is.
    One at a time: a second press while it is starting does not start two
    (two would log in twice and greet everybody twice)."""
    if watcher_up():
        return "running", "", ""
    proc = _started.get("proc")
    spawned = False
    if proc is None or proc.poll() is not None:
        root = Path(sys.executable).parent.parent if getattr(sys, "frozen", False) else _hub.HERE.parent
        script = root / "apps" / "faces" / "service.py"
        if not script.is_file():
            return "missing", "the face helper is not on this PC (%s)" % script, ""
        # The exe has no python of its own to lend; the PC's python runs it.
        py = sys.executable if not getattr(sys, "frozen", False) else (
            shutil.which("python") or shutil.which("python3") or "python")
        port = watcher().rsplit(":", 1)[-1]
        log = _hub.partner_launch.TMP / "mice_faces_watcher.log"
        with open(log, "ab") as out:
            proc = subprocess.Popen([py, str(script), "--port", port], cwd=str(root),
                                    stdout=out, stderr=subprocess.STDOUT,
                                    creationflags=_hub.NO_WINDOW,
                                    **_hub.children.session_flags())
        _hub.children.CHILDREN.adopt("face watcher", proc)
        _started.update(proc=proc, log=str(log))
        spawned = True
    until = time.time() + wait
    while time.time() < until:
        if watcher_up(0.5):
            return "started" if spawned else "running", "", "pid %d" % proc.pid
        if proc.poll() is not None:
            return "failed", "the face helper stopped as soon as it started", _started.get("log", "")
        time.sleep(0.3)
    return "starting", "", "pid %d" % proc.pid


class FacesRoutes:
    def api_faces(self, method, path, q):
        if path == "/api/faces/start":
            # The same rule as Open Reconize (user 2026-09-17): no hub login at
            # this PC from the hub's own page, a login from anywhere else, POST only.
            refused = self.start_refused(method)
            if refused is not None:
                return refused
            if (q.get("only") or [""])[0] == "watcher":
                # Voice only needs OUR watcher to read their live feed
                # (A42-4); it must not start the face app nobody asked for.
                state, why, detail = start_watcher()
                return self.send_json({"ok": state in ("running", "started", "starting"),
                                       "watcher": state, "watcherError": why,
                                       "detail": detail})
            entry = (_hub.read_partners().get("partners") or {}).get("reconize") or {}
            theirs = (_hub.partner_launch.start("reconize", entry) if entry else
                      {"ok": False, "error": "config/partners.json has no entry called reconize"})
            state, why, detail = start_watcher()
            ours = state in ("running", "started", "starting")
            return self.send_json({"ok": ours and bool(theirs.get("ok")),
                                   "watcher": state, "watcherError": why, "detail": detail,
                                   "reconize": theirs})
        if path == "/api/faces/state":
            # What the watcher sees, asked by the hub (A41-2). The page used to
            # fetch localhost:8769 itself, which from a phone is the phone.
            got, code = ask("GET", what="/state")
            return self.send_json(got, code)
        if path == "/api/faces/present":
            from urllib.parse import urlencode
            qs = urlencode({k: v[0] for k, v in (q or {}).items() if v})
            got, code = ask("GET", what="/present" + ("?" + qs if qs else ""))
            return self.send_json(got, code)
        if path == "/api/faces/zones":
            got, code = ask("GET", what="/zones")
            return self.send_json(got, code)
        if path == "/api/faces/enroll/link":
            ip = _hub.lan_ip()
            lan = not ip.startswith("127.")
            local_url = "http://%s:%d/app/faces/enroll.html" % (ip, _hub.PORT)
            google_url = _cloud_enroll_url()
            return self.send_json({"ok": True, "google": bool(google_url), "lan": lan,
                                   "url": google_url or local_url, "localUrl": local_url})
        if path == "/api/faces/backup":
            if method != "POST":
                got, code = ask("GET", what="/backup")
                return self.send_json(got, code)
            try:
                d = json.loads(self.body().decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError):
                return self.send_err("that request was not readable")
            got, code = ask("POST", d if isinstance(d, dict) else {}, what="/backup")
            return self.send_json(got, code)
        if path == "/api/faces/keep":
            if method != "POST":
                got, code = ask("GET", what="/keep")
                return self.send_json(got, code)
            # The login cookie also travels from a page on another port of this
            # PC, so the Origin must be this hub and the body must be JSON.
            ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
            if not self.origin_is_hub() or ctype != "application/json":
                self.drain()
                return self.send_err("only the hub's own page may change this", 403)
            try:
                d = json.loads(self.body().decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError):
                return self.send_err("that request was not readable")
            got, code = ask("POST", d if isinstance(d, dict) else {}, what="/keep")
            return self.send_json(got, code)
        if path == "/api/faces/log-store":
            if method != "POST":
                got, code = ask("GET", what="/log-store")
                # Folder paths of this PC are not for every visitor on the WiFi.
                if code == 200 and not self.logged_in():
                    got = {"ok": True, "hidden": True}
                return self.send_json(got, code)
            # The login cookie also travels from a page on another port of this
            # PC, so the Origin must be this hub and the body must be JSON.
            ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
            if not self.origin_is_hub() or ctype != "application/json":
                self.drain()
                return self.send_err("only the hub's own page may change this", 403)
            try:
                d = json.loads(self.body().decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError):
                return self.send_err("that request was not readable")
            got, code = ask("POST", d if isinstance(d, dict) else {}, what="/log-store")
            return self.send_json(got, code)
        if path == "/api/faces/sightings":
            # Faces and names: never for every visitor on the WiFi.
            if not self.logged_in():
                return self.send_json({"ok": True, "hidden": True})
            got, code = ask("GET", what="/sightings")
            return self.send_json(got, code)
        if path == "/api/faces/sightings/picture":
            if not self.logged_in():
                return self.send_err("sign in on the hub page first", 403)
            from urllib.parse import urlencode
            url = watcher() + "/sightings/picture?" + urlencode({"id": (q.get("id") or [""])[0]})
            try:
                with urllib.request.urlopen(url, timeout=5) as r:
                    return self.send_bytes(r.read(), "image/jpeg")
            except OSError:
                return self.send_err("that picture is not there", 404)
        if path == "/api/faces/enroll/config":
            got, code = ask("GET", what="/enroll/config", timeout=10)
            return self.send_json(got, code)
        if path == "/api/faces/enroll/random":
            from urllib.parse import urlencode
            style = (q.get("style") or [""])[0]
            lang = (q.get("lang") or ["th"])[0]
            got, code = ask("GET", what="/enroll/random?" + urlencode({"style": style, "lang": lang}), timeout=10)
            return self.send_json(got, code)
        if path == "/api/faces/enroll/check":
            from urllib.parse import urlencode
            alias = (q.get("alias") or [""])[0]
            got, code = ask("GET", what="/enroll/check?" + urlencode({"alias": alias}), timeout=10)
            return self.send_json(got, code)
        if path == "/api/faces/enroll":
            if method != "POST":
                return self.send_err("use POST to enroll", 405)
            try:
                d = json.loads(self.body().decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError):
                return self.send_err("that request was not readable")
            got, code = ask("POST", d if isinstance(d, dict) else {}, what="/enroll", timeout=25)
            return self.send_json(got, code)
        if path != "/api/faces/rules":
            return NOT_MINE
        if method == "POST":
            try:
                d = json.loads(self.body().decode() or "{}")
            except ValueError:
                return self.send_err("that request was not readable")
            got, code = ask("POST", d if isinstance(d, dict) else {})
        else:
            got, code = ask("GET")
        return self.send_json(got, code)
