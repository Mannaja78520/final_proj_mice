#!/usr/bin/env python3
"""The watcher: reads who an outside app recognised, and says what it can see.

Run it beside the hub:

    python apps/faces/service.py

WHY THIS IS A SEPARATE PROGRAM, AND NOT PART OF THE HUB

The hub is one stdlib program frozen into MiceHub.exe. This is the piece that
has to keep up with an app that updates about every day, so it must be able to
change without a rebuild. It will also hold a login for that app, and a login
belongs beside the process that uses it. `apps/voice/service.py` is the same
shape and the same reason.

LOOPBACK ONLY, AND IT REFUSES ANYTHING ELSE

The voice helper warns when it is shared beyond this PC. This one refuses.
The difference is what it holds: a login for an outside app, and - once the
later steps land - the ability to make the rig move and speak. Anything that
could reach this port could do both without a password. Remote callers come
through the hub, where the login gate already is.

WHAT IT DOES

It logs in to the face app, reads its live feed and its history, and answers
/health and /state. Each new arrival goes to rules.py, which decides whether
the rig greets them and with which words (system A5). Greeting stays off until
somebody turns it on in rules.json from the Reconize screen.
"""
import argparse
import base64
import json
import math
import os
import sys
import threading
import time
import urllib.error
import urllib.request

from collections import OrderedDict
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wsclient                                          # noqa: E402
import rules                                             # noqa: E402
import peers                                             # noqa: E402,F401  (rules puts main_python on the path)
import camera_share                                      # noqa: E402
import timelog                                           # noqa: E402
import friend_api                                        # noqa: E402
from face_history import HistoryCursor, local_when        # noqa: E402
from sight_log import GAP_SECONDS, SightLog                # noqa: E402

HERE = Path(__file__).resolve().parent
# The tree this copy belongs to. A working copy runs its own copy of this file
# and reads the config beside it, which is what lets QC boot the real thing.
CODE = HERE.parent.parent
sys.path.append(str(CODE))          # enroll.py is imported as apps.faces.enroll

STARTED = time.time()
LOOPBACK = ("127.0.0.1", "localhost", "::1")

# THE LOGIN LIVES HERE, AND NOWHERE NEAR apps/.
# Every file in an app folder is served by the hub with NO login at all, so a
# credentials file under apps/faces/ would be handed to anyone on the venue
# WiFi who asked for it. A plan review caught that placement before it shipped.
# This sits beside hub_auth.json instead: out of the served tree, out of
# promotion (promote.py SKIP_FILES) and out of the exe.
LOGIN_FILE = "main_python/faces_login.json"
# The app's FACTORY login, tracked on purpose (it is their public default, not a
# secret). A customer who changes it writes LOGIN_FILE, which is git-ignored and
# wins; so a changed password never goes to the cloud and a fresh clone works.
LOGIN_DEFAULT = "main_python/faces_login.default.json"

# Which milestones fired today (A6-2). Written by the watcher alone, beside
# the login and for the same reason: out of the served tree and out of git.
FIRED_FILE = "main_python/faces_fired.json"

# Cameras whose pictures the face app MAY keep. Off for every camera until an
# admin ticks it on the Faces page; this PC's own choice, not in git.
KEEP_FILE = "main_python/faces_keep.json"

# Ask for a new token this long before the old one dies, so a greeting is
# never the thing that discovers the session expired.
RENEW_MARGIN = 300


def _jwt_expiry(token):
    """When this token dies, read from the token itself.

    Their lifetime is an ENVIRONMENT SETTING - `JWT_EXPIRE_MINUTES`, default
    480 (their backend/app/config.py:96) - so hardcoding eight hours is a
    guess that is wrong on any machine where somebody changed it. The payload
    carries `exp`; read that instead.

    The signature is deliberately NOT checked. We are not validating their
    token - only asking when to go and get another one.
    """
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        got = json.loads(base64.urlsafe_b64decode(payload).decode("utf-8"))
        return float(got.get("exp") or 0)
    except Exception:                                        # noqa: BLE001
        return 0.0


def _when(text):
    """Both legacy local timestamps and their new offset-bearing API."""
    return local_when(text)


def load(rel, default=None):
    """A config file, or a default. A broken file is reported, never fatal."""
    path = CODE / rel
    try:
        sys.path.insert(0, str(CODE / "tools"))
        import registry
        return registry.load(path), ""
    except Exception as e:                                   # noqa: BLE001
        return (default if default is not None else {}), "%s: %s" % (rel, e)


def faces_config():
    """config/faces.json as it is now ({} if unreadable); MICE_FACES_CONFIG wins."""
    return load(os.environ.get("MICE_FACES_CONFIG") or "config/faces.json", {})[0] or {}


class State:
    """What the watcher knows. Today: which partner it would watch, and that
    it is not watching. Every later step adds to this rather than to a
    screen, so one place answers *what does the rig think is happening*."""

    def __init__(self, partner):
        self._events_lock = threading.RLock()
        self._auth_lock = threading.RLock()
        self._rules_lock = threading.Lock()
        self._keep_lock = threading.RLock()
        self.partner_id = partner
        self.partners, self.partners_error = load("config/partners.json")
        self.watching = False
        self.last_error = ""
        self.token = ""
        self.token_dies = 0.0
        self.login_error = ""
        # "machine" (robot-hub, read-only on what we use) or "admin"; "" = unknown.
        self.role = ""
        self.login_is_factory = False
        # The cursor. `seen` is what decides what is new; `checkpoint` only
        # decides how far back to look. See poll_once for why it is that way
        # round and not the other.
        self.seen = OrderedDict()
        # person key -> the arrival we already reported, for accept()
        self.recent = OrderedDict()
        self.checkpoint = None
        self._history_cursor = HistoryCursor()
        self._history_key = None
        self.people = []
        self.poll_error = ""
        self.polls = 0
        self.live = False
        self.live_error = ""
        # Set by main(): who to greet and with which words (rules.py, A5).
        self.greeter = None
        self.upgraded = None
        # What their payloads really carried, per source (A9-2): it TELLS,
        # it never changes what the watcher does.
        self.contract = {}
        # Who is in front of each camera NOW (A13): camera -> {at, faces,
        # source, last}. Filled by our own cameras' looks and by their
        # stranger events. `look` is config/faces.json look; `lookers` are
        # the cameras being asked (look.py), for the screen.
        self.scenes = {}
        self.look = {}
        self.lookers = []
        # A report a source was not known for, seen arriving (their feed
        # starts sending strangers): shown, so the screen stops promising less.
        self.seen_reports = set()
        # Set by main(): the who-was-seen folders (sight_log.py).
        self.sight_log = None

    def front_cfg(self):
        """The "who gets called" setting, read again when rules.json changes."""
        path = rules.rules_file()
        try:
            stamp = path.stat().st_mtime_ns
        except OSError:
            stamp = None
        if getattr(self, "_front_at", (None,))[0] != (path, stamp):
            got, why = rules.load(path)
            self._front_at = ((path, stamp), {} if why else got.get("front") or {})
        return self._front_at[1]

    def greet(self, event):
        """Hand one new arrival to the greeter, off this thread: the hub call
        can take seconds and the live feed must keep reading meanwhile."""
        if self.greeter is not None and event is not None:
            # Their feed and history carry no box: while our own look is
            # choosing the front person at a camera, only its choice is greeted.
            if event.get("source") != "look" and self.front_cfg().get("on"):
                sc = self.scenes.get(event.get("camera")) or {}
                if time.time() - sc.get("judged", -1e12) <= float(self.look.get("holdSeconds") or 10):
                    return
            threading.Thread(target=self.greeter.consider, args=(dict(event),),
                             daemon=True).start()

    def partner(self):
        entry = (self.partners or {}).get(self.partner_id) or {}
        # Their port can change with any update: follow where the hub last saw
        # it answer (main_python/partner_launch.py). Re-probed every 10 s at most.
        now = time.time()
        if entry and now - getattr(self, "_live_at", 0) > 10:
            self._live_at = now
            try:
                sys.path.insert(0, str(CODE / "main_python"))
                import partner_launch
                self._live = partner_launch.live(self.partner_id, entry)
            except Exception:                                # noqa: BLE001
                self._live = entry
        return getattr(self, "_live", None) or entry

    def entry(self):
        """Their registry entry WITHOUT the re-probe partner() may do (over a
        second on the PC): what the routes asked for are called by."""
        return (getattr(self, "_live", None) or (self.partners or {}).get(self.partner_id)
                or {})

    # ---- logging in to the outside app -------------------------------

    def credentials(self):
        """(who, why-not). A missing login is normal on a fresh machine, so
        the answer says exactly what to write and where."""
        # MICE_FACES_LOGIN points this at a throwaway file, the same way
        # MICE_HUB_AUTH does for the hub password: QC must never read, write
        # or overwrite the real credentials on somebody's machine.
        path = Path(os.environ.get("MICE_FACES_LOGIN") or (CODE / LOGIN_FILE))
        self.login_is_factory = False
        if not os.environ.get("MICE_FACES_LOGIN") and not path.is_file():
            path = CODE / LOGIN_DEFAULT                  # no local change: factory login
            self.login_is_factory = True
        if not path.is_file():
            return None, (
                "no login yet: write %s as "
                '{"%s": {"username": "...", "password": "..."}}. '
                "Never put it under apps/ - every file there is served with "
                "no login at all." % (LOGIN_FILE, self.partner_id))
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:                               # noqa: BLE001
            return None, "%s could not be read (%s)" % (LOGIN_FILE, e)
        who = data.get(self.partner_id) or {}
        if not who.get("username") or not who.get("password"):
            return None, ("%s has no username and password for %r"
                          % (LOGIN_FILE, self.partner_id))
        return who, ""

    def token_now(self):
        with self._auth_lock:
            return self._token_now()

    def _token_now(self):
        """A usable token, fetching a new one before the old one runs out."""
        if self.token and time.time() < self.token_dies - RENEW_MARGIN:
            return self.token, ""
        return self.login()

    def login(self):
        with self._auth_lock:
            return self._login()

    def _login(self):
        who, why = self.credentials()
        if not who:
            self.token, self.login_error = "", why
            return "", why
        p = self.partner()
        name = p.get("name") or self.partner_id
        cfg = p.get("login") or {}
        url = (p.get("api") or "").rstrip("/") + (cfg.get("path")
                                                  or "/api/auth/login")
        body = json.dumps({"username": who["username"],
                           "password": who["password"]}).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                got = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            # Their own words are the useful half here: 401 means the password
            # is wrong, and saying so beats saying the request failed.
            self.token = ""
            self.login_error = ("%s refused the login (%s). Check the user "
                                "and password in %s." % (name, e.code, LOGIN_FILE))
            if self.login_is_factory and e.code in (400, 401, 403):
                # Their 2026-11-26 setup no longer creates admin/admin123 (a
                # public default). The way in for the hub is their robot account.
                self.login_error += (" A new Reconize install has no admin/admin123 any more: "
                                     "make the robot account there (backend\\scripts\\"
                                     "manage_machine_user.py create --username robot-hub) "
                                     "and write it in %s." % LOGIN_FILE)
            return "", self.login_error
        except Exception as e:                               # noqa: BLE001
            self.token = ""
            self.login_error = ("%s is not answering at %s (%s). Start it "
                                "first, and give it about fifteen seconds to "
                                "load its face model." % (name, url, e))
            return "", self.login_error

        tok = got.get("access_token") or ""
        if not tok:
            self.token = ""
            self.login_error = ("%s answered the login without a token - the "
                                "shape of its answer has changed" % name)
            return "", self.login_error

        self.token = tok
        # Their setting, our fallback: read the token's own `exp` and only
        # fall back to the number in the registry when it has none.
        exp = _jwt_expiry(tok)
        self.token_dies = exp or (time.time()
                                  + float(cfg.get("expires_min") or 480) * 60)
        self.login_error = ""
        self.role = self._account_role(p, tok)
        return tok, ""

    @staticmethod
    def _account_role(p, tok):
        """Who the app says we are ("machine" for robot-hub). Only for telling:
        a failed or missing answer is "" and changes nothing."""
        try:
            req = urllib.request.Request(
                (p.get("api") or "").rstrip("/") + "/api/auth/me",
                headers={"Authorization": "Bearer " + tok})
            with urllib.request.urlopen(req, timeout=3) as r:
                return str((json.loads(r.read().decode("utf-8")) or {}).get("role") or "")[:20]
        except Exception:                                    # noqa: BLE001
            return ""

    # ---- one person, seen twice, is one arrival ----------------------

    def invalidate_token(self, rejected):
        """An old request must not erase a newer login."""
        with self._auth_lock:
            if self.token == rejected:
                self.token = ""

    def real_camera(self, camera):
        """Is this a PLACE, or only a label?

        Their kiosk publishes with `node_id` set to the literal string
        "kiosk" (their api/recognition.py:139-145), and their own comment
        above it says the kiosk never registers itself as a node - it is a
        tag, not a station. A greeting placed at it would put somebody at a
        door that does not exist.

        Which labels are not places is DATA: the next one will not be called
        kiosk, and finding out should cost one entry in the registry.
        """
        if not camera:
            return False
        return camera not in (self.partner().get("notACamera") or [])

    def accept(self, event):
        with self._events_lock:
            return self._accept(event)

    def _accept(self, event):
        """The one door every source passes through.

        Returns (event_or_None, was_duplicate).

        THEIR APP PUBLISHES THE SAME MATCH TWICE. A central-inference match
        goes out under the real camera (their api/nodes.py:332-338), and the
        background persistence publishes it again with `node_id` set to the
        literal string `"kiosk"` (their api/recognition.py:139-145). Greeting
        somebody twice, or naming the wrong door, are both worse than being a
        second late, so the two copies are merged and the one that knows a
        real camera wins.

        A STRANGER IS NEVER MERGED. An unknown face has no identity at all -
        no participant id and no name - so merging on timing alone would fold
        two different strangers into one person. `known` is what decides,
        because an id on a face nobody recognised identifies nobody.
        """
        # Normalise first: no source gets to DECLARE that it knows a place.
        event["hasCamera"] = self.real_camera(event.get("camera"))

        key = event.get("id") or event.get("who") or ""
        if not event.get("known") or not key:
            return event, False

        window = float(self.partner().get("dedupeSeconds") or 20)
        now = _when(event.get("when")) or datetime.now()
        old = self.recent.get(key)
        if old and abs((now - old["when"]).total_seconds()) <= window:
            if event.get("hasCamera") and not old["event"].get("hasCamera"):
                # Same arrival, better information. The stored event is the
                # same object `people` holds, so improving it here shows up
                # on the screen without reporting the person again.
                old["event"]["camera"] = event.get("camera")
                old["event"]["hasCamera"] = True
                old["event"]["source"] = event.get("source")
                for field in ("node_id", "seq", "recordSource"):
                    if field in event:
                        old["event"][field] = event[field]
                # The first copy was only counted (no camera), so this one is
                # the arrival a greeting can be placed at. _note hands it on.
                self.upgraded = old["event"]
            return None, True

        self.recent[key] = {"when": now, "event": event}
        while len(self.recent) > 500:
            self.recent.popitem(last=False)
        return event, False

    # ---- their live feed ---------------------------------------------

    def ws_source(self):
        for s in (self.partner().get("events") or []):
            if s.get("kind") == "ws":
                return s
        return None

    def observe(self, kind, wanted, raw):
        """Record which of the fields we read were missing from one of their
        payloads (A9-2). Checked on what they really SENT, because their
        OpenAPI page does not describe a websocket or a row's contents. A
        changed name shows up here the first time it arrives - not as a rig
        that quietly stops greeting. Only reports; never changes behaviour."""
        got = set(raw) if isinstance(raw, dict) else set()
        missing = sorted(f for f in set(wanted) if f and f not in got)
        with self._events_lock:
            c = self.contract.setdefault(kind, {"seen": 0, "missing": [], "at": ""})
            c["seen"] += 1
            c["missing"] = missing
            c["at"] = datetime.now().isoformat(timespec="seconds")
        return missing

    def from_ws(self, src, raw):
        """One of their live frames, in our shape.

        Every field name comes from the registry's `map`, never from here:
        when their payload changes, that is one line in config/partners.json.
        """
        m = src.get("map") or {}
        who = raw.get(m.get("who") or "name") or ""
        # Their feed publishes ONLY matched faces today (api/nodes.py:331 and
        # api/recognition.py:130), so a frame with no status is known. The
        # brief asks for {"status": "unknown", "faces": 1} too (3.5 item 3):
        # that one is a stranger, never given the name that rode along.
        status = str(raw.get(m.get("status") or "status") or "matched")
        known = status == (friend_api.asks(self.entry(), "person").get("matched") or "matched")
        # A stranger has no name or id to be missing - and their presence
        # message (include=presence, 657f396) carries no time either.
        self.observe("ws", [m.get(k) or d for k, d in (("who", "name"), ("id", "participant_id"),
                     ("when", "at"), ("camera", "node_id")) if known or k == "camera"],
                     raw)
        if not known:
            with self._events_lock:
                self.seen_reports.add(("ws", "unknown"))
        # Their presence message counts strangers in `unknown` and says 0 when
        # they walk away: 0 is "gone", never one more stranger (657f396).
        n = raw.get(m.get("unknown") or "unknown")
        if n is None:
            n = raw.get(m.get("faces") or "faces")
        try:
            faces = 1 if n is None or n == "" else min(20, max(0, int(n)))
        except (TypeError, ValueError):
            faces = 1
        return {
            "who": who if known else "",
            "id": (raw.get(m.get("id") or "participant_id") or "") if known else "",
            "known": known,
            "status": status,
            "faces": faces,
            "callAs": str(raw.get(m.get("callAs") or "call_as") or "") if known else "",
            "title": str(raw.get(m.get("title") or "title") or "") if known else "",
            "lang": str(raw.get(m.get("lang") or "language") or ""),
            "when": str(raw.get(m.get("when") or "at") or ""),
            "camera": str(raw.get(m.get("camera") or "node_id") or ""),
            # accept() decides this: a camera field can hold a label that is
            # not a place, and no source gets to declare otherwise.
            "hasCamera": False,
            "repeat": raw.get(m.get("repeat") or "checkin") or "",
            "source": "ws",
        }

    def arrive_ws(self, src, raw):
        """One live frame -> the arrivals to consider greeting. A stranger
        event goes through sighting(), so somebody standing there while
        their feed repeats them every frame is one arrival, not dozens."""
        ev = self.from_ws(src, raw)
        if ev["known"]:
            return [e for e in [self.note(ev)] if e]
        stranger = friend_api.person(self.entry(), {})
        return self.sighting(ev["camera"], [stranger] * ev["faces"], "ws", ev["when"])

    def sighting(self, camera, faces, source, when="", jpeg=None):
        """Who one camera sees in one frame -> the NEW arrivals among them.

        Kept per camera as the scene /present answers from. A face counts as
        arriving when it was not in this camera's picture for `holdSeconds`:
        a known face by its id, strangers by how many there are - a second
        stranger stepping in beside the first is a second arrival, so two
        strangers are never folded into one (check_faces_dedupe)."""
        now = time.time()
        hold = float(self.look.get("holdSeconds") or 10)
        stamp = when or datetime.now().isoformat(timespec="seconds")
        fresh, n = [], 0
        with self._events_lock:
            sc = self.scenes.setdefault(camera, {"last": {}})
            for f in faces:
                if f.get("known"):
                    key = "id:" + (f.get("id") or f.get("who") or "")
                else:
                    key, n = "unknown#%d" % n, n + 1
                if now - sc["last"].get(key, -1e12) > hold:
                    fresh.append(f)
                sc["last"][key] = now
            sc["last"] = {k: v for k, v in sc["last"].items() if now - v <= hold * 6}
            sc.update(at=now, when=stamp, source=source,
                      faces=[{k: v for k, v in f.items() if k != "codename"} for f in faces])
            judged, who = friend_api.front(faces, self.front_cfg()) if source == "look" else (False, None)
            stepped = None
            if judged:
                sc["judged"] = now
            if who:
                key = "id:" + (who.get("id") or who.get("who") or "") if who.get("known") else "unknown"
                seen = sc.setdefault("front", {})
                # Newly at the front, even if seen at the back for a while.
                if now - seen.get(key, -1e12) > hold:
                    stepped = who
                seen[key] = now
        if self.sight_log is not None:
            # The switch is read again: it may have gone off during the look.
            if jpeg is not None and camera not in self.kept_cameras():
                jpeg = None
            for f in faces:
                self.sight_log.see(camera, f, when, source, jpeg)  # `when` empty: finer than stamp
        def arrival(f):
            return {"who": f.get("who") or "", "id": f.get("id") or "",
                    "known": bool(f.get("known")), "status": f.get("status") or "",
                    "when": stamp, "camera": camera, "hasCamera": False, "source": source,
                    "callAs": f.get("callAs") or "", "title": f.get("title") or "",
                    "lang": f.get("lang") or "", "box": f.get("box")}

        out = []
        for f in fresh:
            # judged: this camera calls only its front person, so the
            # who-was-here-lately fallback in present() must not name these.
            kept = self.note(dict(arrival(f), judged=judged))
            if kept:
                out.append(kept)
        if not judged:
            return out
        # Everybody is counted above; only the one who stepped to the front is
        # returned for greeting. The Greeter's own wait stops repeats.
        return [dict(arrival(stepped), hasCamera=self.real_camera(camera))] if stepped else []

    def present(self, camera="", seconds=10.0, theirs=True):
        """Who is in front of `camera` now (A13-3), from the best source:

        1. our own camera's latest look (look.py) - a picture, so it is NOW;
        2. their GET /api/node/{id}/present, once their app offers it;
        3. today's behaviour: who their feed reported there lately.
        `people` is the known ones, nearest first; strangers are only counted.
        """
        now = time.time()
        stale = min(float(seconds), float(self.look.get("staleSeconds") or 5))
        ours = sorted(lk.camera for lk in self.lookers)
        out = {"camera": camera, "cameras": ours, "from": "", "facesNow": 0,
               "unknownNow": 0, "people": []}
        with self._events_lock:
            scenes = {c: dict(sc) for c, sc in self.scenes.items()
                      if (not camera or c == camera) and now - sc.get("at", 0) <= stale}
        looks = [sc for sc in scenes.values() if sc.get("source") == "look"]
        if looks or camera in ours:
            faces = [f for sc in looks for f in sc.get("faces") or []]
            known = [f for f in faces if f.get("known")]
            # False = their app is off or refused us: 0 faces then means
            # "not counted", not "nobody there".
            looking = bool(looks) or any(lk.status.get("state") == "looking"
                                         for lk in self.lookers if lk.camera == camera)
            judged, who = friend_api.front(faces, self.front_cfg())
            return dict(out, **{"from": "look", "facesNow": len(faces), "looking": looking,
                                "unknownNow": len(faces) - len(known),
                                "people": friend_api.nearest_first(known)},
                        **({"front": who} if judged else {}))
        entry = self.entry()
        if theirs and camera and friend_api.offers(entry, "present", timeout=1.0)[0]:
            token, _why = self.token_now()
            got, _why = friend_api.present(entry, token, camera, seconds) if token else (None, "")
            if got:
                return dict(out, **{"from": "theirs"}, **got)
        local_now = datetime.now()
        cut = local_now - timedelta(seconds=float(seconds))
        seen, people = set(), []
        with self._events_lock:
            for e in self.people:
                when = _when(e.get("when"))
                key = e.get("id") or e.get("who")
                if e.get("judged"):
                    continue
                if "seq" in e and (not e.get("hasCamera") or not when or when > local_now):
                    continue
                # Any camera at all counts only when no camera was asked for -
                # what Voice has always read (a history row says no door).
                if (e.get("known") and key not in seen and when and cut <= when <= local_now
                        and (e.get("hasCamera") and e.get("camera") == camera or not camera)):
                    seen.add(key)
                    people.append({k: e.get(k) for k in ("who", "id", "known", "callAs",
                                                         "title", "lang", "box")})
        strangers = sum(1 for sc in scenes.values() for f in sc.get("faces") or []
                        if not f.get("known"))
        return dict(out, **{"from": "feed", "facesNow": len(people) + strangers,
                            "unknownNow": strangers, "people": people})

    def codenames(self, seconds=30.0):
        """{name: codename} of registered people, asked at most every
        `seconds`. It reads their list: nothing is scanned again."""
        at, got = getattr(self, "_codes", (0.0, {}))
        if time.time() - at < seconds:
            return got
        entry, got = self.entry(), {}
        if friend_api.offers(entry, "visitors", timeout=1.0)[0]:
            token, _why = self.token_now()
            if token:
                got = friend_api.codenames(entry, token, timeout=2.0) or {}
        self._codes = (time.time(), got)
        return got

    def place(self, zone, seconds=10.0, codename=False):
        """Who is at a PLACE now, whichever camera saw them. The places and what
        each camera sees there belong to their app, so there is no fallback: a
        game must never be told about somebody at another place."""
        out = {"camera": "", "zone": zone, "cameras": sorted(lk.camera for lk in self.lookers),
               "from": "", "facesNow": 0, "unknownNow": 0, "people": [], "why": ""}
        entry = self.entry()
        ok, why = friend_api.offers(entry, "zonePresent", timeout=1.0)
        token = ""
        if ok:
            token, why = self.token_now()
        if not token:
            return dict(out, why=why or "the face app is not ready")
        if codename:
            # Asking for a codename is what makes their app give one, and what it
            # saw is logged under the camera's place before we read that place.
            self.visitors("")
        got, why = friend_api.zone_present(entry, token, zone, seconds)
        if not got:
            if why.endswith("answered 401"):
                self.invalidate_token(token)
            return dict(out, why=why)
        everyone = got.pop("people")
        out.update(got, **{"from": "zone", "people": [p for p in everyone if p["known"]]})
        if codename:
            out["visitors"] = [p for p in everyone if p["known"] or p["codename"]]
        return out

    def players(self, zone, seconds=10.0):
        """The people a "who is playing?" screen may offer at a place. Off (and
        empty) whenever anything is missing, so the game simply starts."""
        off = {"zone": zone, "picker": {"enabled": False, "timeout_s": 10},
               "people": [], "why": ""}
        entry = self.entry()
        ok, why = friend_api.offers(entry, "zonePlayers", timeout=1.0)
        token = ""
        if ok:
            token, why = self.token_now()
        if not zone or not token:
            return dict(off, why=why or "no place chosen")
        got, why = friend_api.zone_players(entry, token, zone, seconds)
        if not got:
            if why.endswith("answered 401"):
                self.invalidate_token(token)
            return dict(off, why=why)
        return dict(off, **got)

    def play(self, d):
        """Pass one start/end of a game to their app. -> (answer, http code)."""
        play, why = friend_api.play_event(d)
        if not play:
            return {"ok": False, "error": why}, 400
        entry = self.entry()
        ok, why = friend_api.offers(entry, "zonePlays", timeout=1.0)
        token = ""
        if ok:
            token, why = self.token_now()
        if token:
            ok, why = friend_api.zone_play(entry, token, play)
            if why.endswith("answered 401"):
                self.invalidate_token(token)
            if ok:
                return {"ok": True}, 200
        return {"ok": False, "error": why or "the face app is not ready"}, 502

    def zones(self):
        """The places set up in their app, for a game or photobooth to pick from."""
        entry = self.entry()
        ok, why = friend_api.offers(entry, "zoneNames", timeout=1.0)
        if not ok:
            return {"zones": [], "why": why}
        token, why = self.token_now()
        if not token:
            return {"zones": [], "why": why}
        names, why = friend_api.zone_names(entry, token)
        if why.endswith("answered 401"):
            self.invalidate_token(token)
        return {"zones": names, "why": why}

    def visitors(self, camera=""):
        """Who is at `camera` now, with codenames (their /api/visitors/identify).

        One request per camera, only when a caller asks. Empty when their app
        has no such route yet, no camera has a fresh picture, or nothing
        answers: a game then simply has no name to show.
        """
        entry = self.entry()
        stale = float(self.look.get("staleSeconds") or 5)
        fresh = [(lk.camera, lk.last[0]) for lk in list(self.lookers)
                 if (not camera or lk.camera == camera)
                 and lk.last[0] and time.time() - lk.last[1] <= stale]
        if not fresh or not friend_api.offers(entry, "identify", timeout=1.0)[0]:
            return []
        token, _why = self.token_now()
        if not token:
            return []
        out = []
        for name, jpeg in fresh:
            faces = friend_api.identify(entry, token, jpeg, name) or []
            out += [f for f in faces if f["codename"] or f["known"]]
        return friend_api.nearest_first(out)

    def note(self, event):
        with self._events_lock:
            got = self._note(event)
        # Their own cameras. Ours are logged by sighting(), with the picture.
        if (self.sight_log is not None and got and got.get("known")
                and got.get("hasCamera") and got.get("source") != "look"):
            self.sight_log.see(got.get("camera"), got, got.get("when"), got.get("source"))
        return got

    def _note(self, event):
        """One arrival from any source, through the same door as the poll.
        Returns the event to consider greeting, or None."""
        self.upgraded = None
        kept, dup = self.accept(event)
        if kept is not None and not dup:
            self.people = ([kept] + self.people)[:200]
            return kept
        return self.upgraded

    # ---- reading their history ---------------------------------------

    def poll_source(self):
        for s in (self.partner().get("events") or []):
            if s.get("kind") == "poll":
                return s
        return None

    def _fetch(self, src, token, page):
        path = (src.get("path") or "").replace("{page}", str(page))
        got, why = self._fetch_history(token, path)
        items = got.get(src.get("items") or "items") if isinstance(got, dict) else []
        return (items if isinstance(items, list) else []), why

    def _fetch_history(self, token, path):
        p = self.partner()
        url = (p.get("api") or "").rstrip("/") + path
        req = urllib.request.Request(
            url, headers={"Authorization": "Bearer " + token})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                got = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                # The session ended under us. Say so plainly; the next poll
                # logs in again rather than looping on a dead token.
                self.invalidate_token(token)
                return {}, "the session ended - logging in again next time"
            return {}, "their history refused the request (%s)" % e.code
        except Exception as e:                               # noqa: BLE001
            return {}, "their history is not answering (%s)" % e
        return got, ""

    def _poll_cursor(self, src, token, max_pages):
        mapping = src.get("map") or {}
        fresh = []

        def consume(row):
            field = lambda name, default: row.get(mapping.get(name) or default)
            rid = field("row", "id")
            if rid is None:
                raise ValueError("history row has no identity")
            if rid in self.seen:
                return
            when = _when(field("when", "detected_at"))
            node = str(field("camera", "node_id") or "") if src.get("hasCamera") else ""
            age = (datetime.now() - when).total_seconds() if when else None
            recent = float(self.partner().get("dedupeSeconds") or 20)
            who = str(field("who", "name") or "")
            status = str(field("status", "status") or "")
            known = bool(who) and status == (
                friend_api.asks(self.entry(), "person").get("matched") or "matched")
            event = {"who": who if known else "", "id": field("id", "participant_id") or "",
                     "known": known, "status": status,
                     "when": when.isoformat() if when else "",
                     "node_id": node, "seq": row[src["cursor"]["seq"]],
                     "recordSource": field("origin", "source") or "unknown",
                     "camera": node if age is not None and 0 <= age <= recent else "",
                     "hasCamera": False, "source": "poll",
                     "callAs": str(field("callAs", "call_as") or "") if known else ""}
            kept = self.note(event)
            self.seen[rid] = time.time()
            if kept is not None:
                fresh.append(kept)

        why = self._history_cursor.poll(
            src, lambda path: self._fetch_history(token, path), consume, max_pages)
        self.polls += 1
        self.poll_error = why
        while len(self.seen) > 4000:
            self.seen.popitem(last=False)
        return fresh, why

    def poll_once(self, max_pages=20):
        """Read their history and return only the rows we had not seen.

        THREE THINGS MAKE THIS MORE THAN ONE GET, and each was paid for by
        reading their code rather than guessing:

        * Their history is NEWEST FIRST and pages from 1
          (their api/history.py:30,68). A burst of arrivals spreads over
          pages, so stopping at page one drops the older half of a rush -
          which is exactly the moment it matters.

        * `detected_at` is stamped when the row is BUILT, not when it commits
          (their models/models.py:64). A row can therefore appear carrying a
          time OLDER than one already read. A cursor that trusts the newest
          time it has seen would step straight over that person. So the
          checkpoint only decides how far back to look, and the window
          reaches `lagSeconds` behind it.

        * The window means rows come back more than once, so a SEEN-SET of
          row ids decides what is actually new. Their ids are random
          (`new_id()`), so a range would mean nothing - only the set works.
        """
        # These two early exits must record the reason like any other. They
        # did not, and the caller reads `poll_error` to decide whether it is
        # watching - so with no login at all the watcher reported itself as
        # watching, which is the one thing this whole helper exists to be
        # honest about. Caught by check_faces_loopback, 2026-09-10.
        src = self.poll_source()
        if not src:
            self.poll_error = "this app has no history to read"
            return [], self.poll_error
        if src.get("cursor"):
            key = (self.partner().get("api"), json.dumps(src, sort_keys=True))
            if key != self._history_key:
                if self._history_key is not None:
                    self.invalidate_token(self.token)
                    self.seen.clear()
                    with self._events_lock:
                        self.recent.clear()
                        self.people.clear()
                self._history_cursor = HistoryCursor()
                self._history_key = key
        token, why = self.token_now()
        if not token:
            self.poll_error = why
            return [], why

        if src.get("cursor"):
            return self._poll_cursor(src, token, max_pages)

        mapping = src.get("map") or {}
        k_when = mapping.get("when") or "detected_at"
        k_row = mapping.get("row") or "id"
        k_who = mapping.get("who") or "name"
        k_id = mapping.get("id") or "participant_id"
        k_status = mapping.get("status") or "status"
        # Their rows carry no camera today. Once they do (brief item 4), the
        # registry's hasCamera turns this on; a row older than the merge
        # window is a catch-up and is still only counted.
        k_camera = mapping.get("camera") if src.get("hasCamera") else ""
        recent = float(self.partner().get("dedupeSeconds") or 20)
        lag = float(src.get("lagSeconds") or 120)
        floor = (self.checkpoint - timedelta(seconds=lag)
                 if self.checkpoint else None)

        fresh, newest, why = [], self.checkpoint, ""
        for page in range(1, max_pages + 1):
            rows, why = self._fetch(src, token, page)
            if why or not rows:
                break
            older_than_window = False
            for row in rows:
                self.observe("poll", [k_when, k_row, k_who, k_id, k_status], row)
                when = _when(row.get(k_when))
                if floor and when and when < floor:
                    # Newest first, so everything below this is older too.
                    older_than_window = True
                    continue
                rid = row.get(k_row)
                if rid is None or rid in self.seen:
                    continue
                self.seen[rid] = time.time()
                who = row.get(k_who) or ""
                event = {
                    "who": who,
                    "id": row.get(k_id) or "",
                    "known": bool(who),
                    "status": row.get(k_status) or "",
                    "when": when.isoformat() if when else "",
                    # HISTORY ROWS CARRY NO CAMERA. Their row is built at
                    # api/history.py:71-84 and has no node_id in it, so this
                    # can be counted and must never be read as somebody
                    # standing at a particular door.
                    "camera": (str(row.get(k_camera) or "") if k_camera and when and
                               abs((datetime.now() - when).total_seconds()) <= recent
                               else ""),
                    "hasCamera": False,
                    "callAs": str(row.get(mapping.get("callAs") or "call_as") or "")
                    if who else "",
                    "source": "poll",
                }
                kept, _dup = self.accept(event)
                if kept is not None:
                    fresh.append(kept)
                if when and (newest is None or when > newest):
                    newest = when
            if older_than_window:
                break

        self.polls += 1
        self.poll_error = why
        if newest:
            self.checkpoint = newest
        # Keep the seen-set bounded: it exists to drop repeats inside the
        # window, so anything far older than the window is dead weight.
        while len(self.seen) > 4000:
            self.seen.popitem(last=False)
        if fresh:
            with self._events_lock:
                self.people = (fresh + self.people)[:200]
        return fresh, why

    # ---- how many people today (A6-1) ---------------------------------

    def count_today(self):
        """{today, from, means}. THEIR count is the truth: distinct recognised
        people since midnight (their api/reports.py:25). Ours - distinct known
        people this watcher saw today - is the fallback, and says so, because
        it forgets on a restart and misses anyone seen before it started."""
        now = time.time()
        cached = getattr(self, "_count", None)
        if cached and now - cached[0] < 10:
            return cached[1]
        cfg = self.partner().get("count") or {}
        out = None
        token, _why = self.token_now() if cfg else ("", "")
        if cfg and token:
            url = (self.partner().get("api") or "").rstrip("/") + cfg.get("path", "")
            req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    got = json.loads(r.read().decode("utf-8"))
                self.observe("count", [cfg.get("field") or "detected_today"], got)
                n = got.get(cfg.get("field") or "detected_today")
                if isinstance(n, (int, float)) and not isinstance(n, bool):
                    out = {"today": int(n), "from": "theirs",
                           "means": cfg.get("means") or ""}
            except Exception:                                # noqa: BLE001
                out = None
        if out is None:
            today = datetime.now().date()
            with self._events_lock:
                ids = {e.get("id") or e.get("who") for e in self.people
                       if e.get("known") and (_when(e.get("when")) or datetime.now()).date() == today}
            out = {"today": len(ids), "from": "ours",
                   "means": "distinct recognised people this watcher saw today"}
        self._count = (now, out)
        return out

    # ---- the rules editor's two halves (A8-1) ---------------------------

    def rules_view(self):
        """What the screen edits, plus what it needs to offer a choice: the
        cameras this app has actually reported, so a new door is one click."""
        got, why = rules.load()
        if why:
            try:        # show what is there, so the screen can mend it
                got = json.loads(rules.rules_file().read_text(encoding="utf-8"))
            except Exception:                                # noqa: BLE001
                got = {}
        with self._events_lock:
            seen = sorted({e.get("camera") for e in self.people if e.get("hasCamera")})
            # Titles are set per person by their code, but the screen shows names.
            who = {e.get("id"): e.get("who") for e in self.people
                   if e.get("known") and e.get("id")}
        return {"ok": True, "rules": got, "error": why, "camerasSeen": seen,
                "peopleSeen": [{"id": k, "who": v} for k, v in sorted(who.items())],
                "count": getattr(self, "_count", (0, None))[1]}

    def save_rules(self, new):
        """(ok, why). The watcher is the ONE writer of rules.json: checked
        first, written whole (temp file, then replace) so a reader never sees
        half a file, and read again on the next arrival - no restart."""
        if not isinstance(new, dict):
            return False, "send the rules as {\"rules\": {...}}"
        why = rules.check(new) or rules.milestones_check(new.get("milestones") or [])
        if why:
            return False, why
        with self._rules_lock:
            where = rules.rules_file()
            tmp = where.with_suffix(".tmp")
            tmp.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
            tmp.replace(where)
        return True, ""

    def presence(self, camera="", seconds=60.0):
        """Is somebody standing in front of a camera right now? (A7-1)

        `known` says whether this app CAN tell at all: with no source that
        reports a camera, nobody can be seen standing anywhere, so the answer
        is "cannot tell" and the asker must carry on as if somebody is there
        (presence fails OPEN - a broken camera never silences the rig)."""
        # Not self.partner(): its re-probe of their app can take over a second,
        # longer than the voice helper waits (1 s), so every tenth second the
        # gate failed open - seen on the PC with Reconize running, 2026-10-10.
        # `events` comes from config/partners.json, not from that probe.
        p = self.entry()
        # Our own cameras' looks are pictures of NOW (A13-2): one of them
        # answers for itself, and any of them can say somebody is there.
        got = self.present(camera, seconds, theirs=False) if self.lookers else {}
        if got.get("from") == "look" and (got["facesNow"] or camera):
            return {"known": True, "present": bool(got["facesNow"]),
                    "why": "%s in front of %s now" % (
                        "somebody is" if got["facesNow"] else "nobody is", camera or "a camera")}
        if not self.lookers and not any(s.get("hasCamera") for s in (p.get("events") or [])):
            return {"known": False, "present": None,
                    "why": "this app has no camera that says who is standing where"}
        now = datetime.now()
        with self._events_lock:
            for e in self.people:
                if not e.get("hasCamera") or (camera and e.get("camera") != camera):
                    continue
                when = _when(e.get("when"))
                if when and abs((now - when).total_seconds()) <= seconds:
                    return {"known": True, "present": True,
                            "why": "somebody was seen at %s" % e.get("camera")}
        return {"known": True, "present": False,
                "why": "nobody was seen at %s in the last %d s"
                       % (camera or "any camera", seconds)}

    def health(self):
        p = self.partner()
        port = int(getattr(self, "port", 0) or 0)
        hub_present = bool(camera_share.hub_peer(skip_port=port or None))
        busy = [lk.status["notice"] for lk in self.lookers
                if lk.status.get("state") == "busy" and lk.status.get("notice")]
        return camera_share.health(
            "faces", port=port, standalone=not hub_present,
            extra={
                "watching": self.watching,
                "partner": self.partner_id,
                "partnerKnown": bool(p),
                "seenPeople": len(self.people),
                "polls": self.polls,
                "pollError": self.poll_error,
                "upSeconds": round(time.time() - STARTED, 1),
                # Whether we are logged in, and how long that lasts - never the
                # token and never the password. This answer is read by a page.
                "loggedIn": bool(self.token),
                "tokenExpiresIn": (max(0, round(self.token_dies - time.time()))
                                   if self.token else 0),
                "loginError": self.login_error,
                # "machine" = their robot account (can only read what we read);
                # "admin" works but can change everything in their app.
                "accountRole": self.role if self.token else "",
                "live": self.live,
                "liveError": self.live_error,
                "cameraBusy": bool(busy),
                "cameraNotice": busy[0] if busy else None,
                # Say what is wrong in the same answer, rather than leaving a
                # screen to guess from a healthy-looking silence.
                "error": self.partners_error or self.last_error or "",
            },
        )

    def snapshot(self):
        with self._events_lock:
            return self._snapshot()

    def _snapshot(self):
        p = self.partner()
        return {
            "ok": True,
            "watching": self.watching,
            "partner": self.partner_id,
            "name": p.get("name") or self.partner_id,
            # WHAT EACH SOURCE CAN AND CANNOT REPORT, copied from the registry
            # rather than restated here. A screen that shows this cannot
            # promise the rig sees strangers when the only live source is
            # known-faces-only.
            "sources": [
                {"kind": s.get("kind"),
                 "reports": sorted(set(s.get("reports") or []) | {
                     r for k, r in self.seen_reports if k == s.get("kind")}),
                 "hasCamera": bool(s.get("hasCamera"))}
                for s in (p.get("events") or [])
            ],
            # Our own cameras asked through their /api/look (A13-2).
            "look": [dict(lk.status) for lk in self.lookers],
            "people": [dict(event) for event in self.people],
            "polls": self.polls,
            "live": self.live,
            "liveError": self.live_error,
            "since": self.checkpoint.isoformat() if self.checkpoint else "",
            # What the rig said, or why it kept quiet, newest first (A5).
            "greetings": list(self.greeter.recent) if self.greeter else [],
            "count": getattr(self, "_count", (0, None))[1],
            "rulesError": self.greeter.error if self.greeter else "",
            "contract": {k: dict(v) for k, v in self.contract.items()},
            "pollError": self.poll_error,
            "error": self.partners_error or self.last_error or "",
        }

    def enroller(self):
        """Lazy FaceEnroller bound to the partner API and live config/faces.json."""
        from apps.faces.enroll import BackupSettings, EnrollConfig, FaceEnroller
        p = self.partner()
        api = str((p or {}).get("api") or "http://127.0.0.1:8000").rstrip("/")
        return FaceEnroller(api, lambda: self.token_now()[0],
                            config=BackupSettings().apply(EnrollConfig(faces_config())))

    def kept_cameras(self):
        """Names of the cameras an admin let the face app keep pictures from."""
        path = os.environ.get("MICE_FACES_KEEP") or (CODE / KEEP_FILE)
        try:
            with self._keep_lock:      # Windows cannot replace a file being read
                text = Path(path).read_text(encoding="utf-8")
            names = json.loads(text).get("cameras")
        except (OSError, ValueError, AttributeError):
            return []                  # unreadable means off, never on
        return [n for n in names if isinstance(n, str)] if isinstance(names, list) else []

    def keep_settings(self, body=None):
        """(answer, code): read the keep switches, or set one {camera, on}."""
        if body is not None:
            name = body.get("camera") if isinstance(body, dict) else None
            if not isinstance(name, str) or not name.strip() or not isinstance(body.get("on"), bool):
                return {"ok": False, "error": "send camera (its name) and on (true or false)"}, 400
            with self._keep_lock:             # two ticks at once must not lose one
                names = [n for n in self.kept_cameras() if n != name]
                path = Path(os.environ.get("MICE_FACES_KEEP") or (CODE / KEEP_FILE))
                temp = path.with_suffix(".tmp")
                try:
                    temp.write_text(json.dumps({"cameras": names + ([name] if body["on"] else [])}),
                                    encoding="utf-8")
                    os.replace(temp, path)
                except OSError as e:
                    return {"ok": False, "error": "could not save: %s" % e}, 500
        return {"ok": True, "cameras": self.kept_cameras()}, 200

    def backup_settings(self, body=None):
        """(answer, code): read the Sheet backup switch, or save it (body)."""
        from apps.faces.enroll import BackupSettings, EnrollConfig
        config = EnrollConfig(faces_config())
        if body is None:
            return BackupSettings().view(config), 200
        return BackupSettings().save(body, config)


class Handler(BaseHTTPRequestHandler):
    state = None

    def _json(self, body, code=200, cors_origin=""):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        if cors_origin:
            self.send_header("Access-Control-Allow-Origin", cors_origin)
            self.send_header("Vary", "Origin")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _present_cors_origin(self):
        origin = (self.headers.get("Origin") or "").strip()
        if not origin:
            return ""
        allowed = faces_config().get("presentCorsOrigins") or []
        return origin if origin in allowed and origin != "*" else ""

    def _rebound(self, path):
        """A website can point its own name at 127.0.0.1 (DNS rebinding) and then
        call us with no Origin. Face pictures and the picture switch answer only
        a request that asked for this PC by its own name."""
        if path not in ("/players", "/plays", "/keep", "/log-store", "/sightings",
                        "/sightings/picture"):
            return False
        try:
            host = urlparse("//" + (self.headers.get("Host") or "")).hostname
        except ValueError:
            host = None
        return host not in LOOPBACK

    def do_GET(self):                                        # noqa: N802
        path = urlparse(self.path).path
        if self._rebound(path):
            return self._json({"ok": False, "error": "not allowed"}, 403)
        if path == "/health":
            return self._json(self.state.health())
        if path == "/state":
            return self._json(self.state.snapshot())
        if path == "/rules":
            return self._json(self.state.rules_view())
        if path == "/presence":
            from urllib.parse import parse_qs
            q = parse_qs(urlparse(self.path).query)
            try:
                secs = float((q.get("seconds") or ["60"])[0])
            except ValueError:
                secs = 60.0
            return self._json(dict({"ok": True}, **self.state.presence(
                (q.get("camera") or [""])[0], secs)))
        if path == "/present":
            from urllib.parse import parse_qs
            q = parse_qs(urlparse(self.path).query)
            try:
                secs = float((q.get("seconds") or ["10"])[0])
            except ValueError:
                secs = 10.0
            cors = self._present_cors_origin()
            cam = (q.get("camera") or [""])[0]
            zone = (q.get("zone") or [""])[0].strip()
            want = (q.get("codename") or [""])[0] == "1"
            if zone:
                res = dict({"ok": True}, **self.state.place(zone, secs, want))
            else:
                res = dict({"ok": True}, **self.state.present(cam, secs))
                if want:
                    res["visitors"] = self.state.visitors(cam)
            if want:
                res["visitors"] = [
                    {"codename": v["codename"], "who": v["who"], "id": v["id"], "known": v["known"]}
                    for v in res.get("visitors") or []]
            if (q.get("codenames") or [""])[0] == "1" and not cors:
                codes = self.state.codenames()
                res["codenames"] = {p["who"]: codes[p["who"]] for p in res.get("people") or []
                                    if p.get("who") in codes}
            if cors:
                # Cross-origin callers (e.g. APOE) receive alias/id only, never boxes/photos.
                res.pop("front", None)
                res["people"] = [
                    {"who": p.get("who") or "", "id": p.get("id") or "", "known": bool(p.get("known"))}
                    for p in (res.get("people") or []) if isinstance(p, dict) and p.get("known")
                ]
            return self._json(res, cors_origin=cors)
        if path == "/players":
            from urllib.parse import parse_qs
            q = parse_qs(urlparse(self.path).query)
            try:
                secs = float((q.get("seconds") or ["10"])[0])
            except ValueError:
                secs = 10.0
            if not math.isfinite(secs):
                secs = 10.0
            # Carries face pictures: a website gets them only when it is listed
            # in presentCorsOrigins (the game's own address).
            return self._json(dict({"ok": True}, **self.state.players(
                (q.get("zone") or [""])[0].strip(), secs)),
                cors_origin=self._present_cors_origin())
        if path == "/zones":
            return self._json(dict({"ok": True}, **self.state.zones()),
                              cors_origin=self._present_cors_origin())
        if path == "/backup":
            got, code = self.state.backup_settings()
            return self._json(got, code)
        if path == "/keep":
            return self._json(*self.state.keep_settings())
        if path == "/log-store":
            log = self.state.sight_log
            return self._json(log.view() if log else {"ok": False, "error": "no log"}, 200 if log else 503)
        if path == "/sightings":
            log = self.state.sight_log
            return self._json(log.recent() if log else {"ok": False, "error": "no log"}, 200 if log else 503)
        if path == "/sightings/picture":
            from urllib.parse import parse_qs
            log = self.state.sight_log
            raw = log.picture((parse_qs(urlparse(self.path).query).get("id") or [""])[0]) if log else None
            if raw is None:
                return self._json({"ok": False, "error": "no such picture"}, 404)
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path in ("/enroll", "/enroll.html"):
            page = Path(__file__).resolve().parent / "enroll.html"
            if not page.is_file():
                return self._json({"ok": False, "error": "enroll page missing"}, 404)
            raw = page.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path == "/enroll/link":
            from apps.faces.enroll_cloud import public_enroll_url
            local_url = "http://127.0.0.1:%d/enroll" % self.server.server_port
            google_url = public_enroll_url()
            return self._json({"ok": True, "google": bool(google_url),
                               "url": google_url or local_url, "localUrl": local_url})
        if path == "/enroll/config":
            return self._json({"ok": True, "form": self.state.enroller().config.form_config()})
        if path == "/enroll/random":
            from urllib.parse import parse_qs
            q = parse_qs(urlparse(self.path).query)
            style = (q.get("style") or [""])[0]
            lang = (q.get("lang") or ["th"])[0]
            got, code = self.state.enroller().random_alias(style=style, lang=lang)
            return self._json(got, code)
        if path == "/enroll/check":
            from urllib.parse import parse_qs
            q = parse_qs(urlparse(self.path).query)
            alias = (q.get("alias") or [""])[0]
            got, code = self.state.enroller().check_alias(alias)
            return self._json(got, code)
        return self._json({"ok": False, "error": "no such address: %s" % path,
                           "try": ["/health", "/state", "/presence", "/present", "/zones", "/players",
                                   "/rules", "/enroll", "/enroll/link", "/enroll/config", "/enroll/random",
                                   "/enroll/check"]}, 404)

    def do_OPTIONS(self):                                    # noqa: N802
        """The browser asks first before a listed game may POST /plays. Every
        other path, and every other website, stays refused."""
        origin = self._present_cors_origin()
        if urlparse(self.path).path != "/plays" or not origin or self._rebound("/plays"):
            return self._json({"ok": False, "error": "not allowed"}, 403)
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Vary", "Origin")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):                                       # noqa: N802
        """A6-3: another Python program on this PC needs ONE address and ONE
        verb. POST /count reads how many people today; POST /act makes the rig
        say or do something, through the hub's one speaking queue.

        Loopback already keeps the venue WiFi out. What is left is a web page
        open on this PC: it may not send JSON here without asking first, and
        nothing here answers that asking, so it is refused by the browser; a
        request that names a website as its origin is refused here too."""
        path = urlparse(self.path).path
        origin = self.headers.get("Origin") or ""
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        same_loopback = (
            path == "/enroll"
            and origin in (
                "http://127.0.0.1:%d" % self.server.server_port,
                "http://localhost:%d" % self.server.server_port,
            )
        )
        def _reject_early(body):
            # Drain a small unread POST body before closing so Winsock sends FIN, not RST (WinError 10053).
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if 0 < n <= 65536:
                    old_to = self.connection.gettimeout()
                    self.connection.settimeout(0.2)
                    try:
                        self.rfile.read(n)
                    finally:
                        self.connection.settimeout(old_to)
            except (OSError, ValueError):
                pass
            return self._json(body, 403)

        if self._rebound(path):
            return _reject_early({"ok": False, "error": "not allowed"})
        game = self._present_cors_origin() if path == "/plays" else ""
        if (origin and not same_loopback and not game) or ctype != "application/json":
            return _reject_early({"ok": False, "error": "only a program on this PC, "
                                 "sending JSON, may ask this"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 6 * 1024 * 1024:
                return self._json({"ok": False, "error": "request body too large"}, 413)
            d = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
        except (ValueError, UnicodeDecodeError):
            return self._json({"ok": False, "error": "that request was not readable"}, 400)
        if path == "/plays":
            got, code = self.state.play(d)
            return self._json(got, code, cors_origin=game)
        if path == "/enroll":
            got, code = self.state.enroller().enroll(d)
            return self._json(got, code)
        if path == "/backup":
            got, code = self.state.backup_settings(d)
            return self._json(got, code)
        if path == "/keep":
            return self._json(*self.state.keep_settings(d))
        if path == "/log-store":
            if not self.state.sight_log:
                return self._json({"ok": False, "error": "no log"}, 503)
            d = d if isinstance(d, dict) else {}
            if "camera" in d:
                return self._json(*self.state.sight_log.set_rule(
                    d.get("camera"), d.get("mode"), d.get("seconds"), d.get("size")))
            return self._json(*self.state.sight_log.set_copy_to(d.get("copyTo")))
        if path == "/count":
            return self._json(dict({"ok": True}, **self.state.count_today()))
        if path == "/rules":
            ok, why = self.state.save_rules((d or {}).get("rules") if isinstance(d, dict) else None)
            if not ok:
                return self._json({"ok": False, "error": why}, 400)
            return self._json(self.state.rules_view())
        if path == "/act":
            if not isinstance(d, dict) or not (str(d.get("say") or "").strip() or d.get("move")):
                return self._json({"ok": False, "error": "send say (words) or move "
                                   "(a saved move), and optionally module and to"}, 400)
            g = self.state.greeter
            if g is None:
                return self._json({"ok": False, "error": "the watcher is not set up to speak"}, 503)
            state, why = g.post({"text": str(d.get("say") or ""), "move": str(d.get("move") or ""),
                                 "module": str(d.get("module") or ""), "to": str(d.get("to") or ""),
                                 "whenBusy": "skip" if d.get("whenBusy") == "skip" else "queue"})
            return self._json({"ok": state == "queued", "state": state, "why": why},
                              200 if state in ("queued", "skipped") else 502)
        return self._json({"ok": False, "error": "no such address: %s" % path,
                           "try": ["/count", "/act", "/rules"]}, 404)

    def log_message(self, *a):
        """Quiet by default: this is polled, and a line per poll buries the
        one message that matters."""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--partner", default="reconize",
                    help="which entry in config/partners.json to watch")
    ap.add_argument("--port", type=int, help="override the configured port")
    ap.add_argument("--interval", type=float, default=3.0,
                    help="seconds between reads of their history")
    ap.add_argument("--catchup", type=float, default=30.0,
                    help="seconds between reads while the live feed is up - the poll is only filling gaps then")
    a = ap.parse_args(argv)

    cfg, why = load("config/faces.json", {})
    if why:
        print("[faces] %s" % why)
    svc = (cfg or {}).get("service") or "http://127.0.0.1:8769"
    u = urlparse(svc)
    host = u.hostname or "127.0.0.1"
    port = a.port or u.port or 8769

    # THE REFUSAL, not a warning. This process holds a login for an outside
    # app and can reach the hub; a port open to the venue WiFi is a way to
    # move the robot without a password.
    if host not in LOOPBACK:
        print("[faces] REFUSING to answer on %s." % host)
        print("[faces] This helper holds a login and can drive the rig, so it")
        print("[faces] listens only on this PC. Callers from anywhere else go")
        print("[faces] through the hub, which asks for a password first.")
        print("[faces] Fix config/faces.json: service must be 127.0.0.1.")
        return 2

    state = State(a.partner)
    state.port = port
    state.sight_log = SightLog(
        os.environ.get("MICE_FACES_LOG") or CODE / "cctv" / "activity", state.codenames,
        float(((cfg or {}).get("look") or {}).get("logGapSeconds") or GAP_SECONDS),
        os.environ.get("MICE_FACES_LOG_SETTINGS") or CODE / ".local" / "faces_log.json").start()
    state.greeter = rules.Greeter(hub=(cfg or {}).get("hub") or "http://127.0.0.1:8642")
    fired = Path(os.environ.get("MICE_FACES_FIRED") or (CODE / FIRED_FILE))
    milestones = rules.Milestones(fired, state.greeter.post)
    Handler.state = state
    # Our own cameras, each asked of their /api/look once it exists (A13-2).
    # No hub on this PC: read them from whichever program shows cameras (the
    # Cameras app by itself, say) - or claim the physical webcam directly via
    # main_python/camera_share.py.
    state.look = (cfg or {}).get("look") or {}
    import look
    state.face_stream = look.face_stream_name(cfg)
    cam_hub = peers.where(state.greeter.hub, "camera")
    pc_cfg = (cfg or {}).get("pcCamera") or {}
    for cam in state.look.get("cameras") or []:
        if cam.get("name") and cam.get("dev"):
            state.lookers.append(look.Looker(
                state, cam["name"],
                look.CameraFrameSource(cam["dev"], port, fallback_hub=cam_hub,
                                       stream=state.face_stream, pc_cfg=pc_cfg),
                per_second=state.look.get("perSecond") or 4).start())
    # Cameras switched on for faces on the Cameras page (cam_sources).
    look.sync(state, state.greeter.hub, stream=state.face_stream, port=port)
    if state.partners_error:
        print("[faces] %s" % state.partners_error)
    elif not state.partner():
        print("[faces] config/partners.json has no entry called %r - add one "
              "and this helper watches it, with no code change." % a.partner)

    # Try once at startup so /health is meaningful immediately. A failure here
    # is normal and never fatal: the app may simply not be running yet.
    _tok, why = state.token_now()
    print("[faces] %s" % (why or "logged in to %s"
                          % (state.partner().get("name") or a.partner)))

    # The poll runs on its own thread so a slow or stopped app never holds up
    # an answer to /health - the one thing a person checks when it looks stuck.
    def watch():
        while True:
            try:
                fresh, _why = state.poll_once()
                for event in fresh:
                    state.greet(event)
                milestones.tick(state.count_today()["today"], rules.load()[0])
                state.watching = not state.poll_error
            except Exception as e:                           # noqa: BLE001
                state.poll_error = "the poll stopped with %s" % e
                state.watching = False
            # DEMOTED WHILE THE LIVE FEED IS UP. The poll is then only there
            # to collect what the feed cannot carry - their feed publishes no
            # strangers at all - so hammering their history every three
            # seconds buys nothing and costs them a query each time.
            time.sleep(max(1.0, a.catchup if state.live else a.interval))

    def live_feed():
        """Their push channel, with a reconnect that backs off.

        Kept in its own thread because a feed that goes quiet must never hold
        up an answer to /health - that is the one thing somebody checks when
        it looks stuck.
        """
        src = state.ws_source()
        if not src:
            state.live_error = "this app has no live feed to listen to"
            return
        wait = 1.0
        while True:
            feed = None
            try:
                token, why = state.token_now()
                if not token:
                    raise wsclient.FeedClosed(why)
                url = wsclient.ws_url(state.partner().get("api") or "",
                                      src.get("path") or "", token)
                feed = wsclient.connect(url)
                state.live, state.live_error = True, ""
                connected_at = time.monotonic()
                for msg in feed.messages(idle_timeout=30):
                    if time.monotonic() - connected_at >= 30:
                        wait = 1.0
                    if msg:
                        for event in state.arrive_ws(src, msg):
                            state.greet(event)
            except wsclient.FeedClosed as e:
                # THEIR REFUSAL IS NOT A NETWORK PROBLEM. A token the feed
                # will not take comes back as close 4401, or as a 403 on the
                # handshake because they close before upgrading
                # (their api/nodes.py:486). Either way the answer is a new
                # login, not a faster retry.
                said = str(e)
                if getattr(e, "code", 0) == wsclient.CLOSE_BAD_TOKEN \
                        or "403" in said or "401" in said:
                    state.invalidate_token(token)
                    said = "the live feed refused the login - getting a new one"
                state.live, state.live_error = False, said
            except Exception as e:                           # noqa: BLE001
                state.live = False
                state.live_error = "the live feed dropped (%s)" % e
            finally:
                if feed is not None:
                    feed.close()
            time.sleep(wait)
            # Cap 5 s (was 30): measured on the PC 2026-11-21, the friend's app was up again in
            # 8 s and this service saw it only 27 s after the kill, 19 s of it pure backoff.
            wait = min(5.0, wait * 2)

    threading.Thread(target=watch, daemon=True).start()
    threading.Thread(target=live_feed, daemon=True).start()

    # The listen queue defaults to 5 connections. Measured 2026-11-21 with 200
    # clients at once: every burst past 5 waited for a SYN retry (1 s, 3 s, 7 s)
    # and a few timed out - a venue of phones and TVs all opening the page.
    ThreadingHTTPServer.request_queue_size = 256
    timelog.install("faces")
    httpd = ThreadingHTTPServer((host, port), timelog.timed_server(Handler))
    timelog.started()
    from apps.faces.enroll_cloud import CloudEnrollment
    cloud_enrollment = CloudEnrollment(state.enroller)
    cloud_enrollment.start()
    try:
        peers.announce("faces", port, caps=["faces"], name="Faces",
                       alone=not bool(camera_share.hub_peer(skip_port=port)))
    except Exception:                                        # noqa: BLE001
        pass
    print("[faces] answering on http://%s:%d  (/health, /state; POST /count, /act)"
          % (host, port))
    print("[faces] reading their history every %ss; greeting is %s"
          % (a.interval, "on" if (rules.load()[0] or {}).get("greet") else "off"))
    print("[faces] Ctrl+C to stop")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[faces] stopped")
    finally:
        cloud_enrollment.stop.set()
        for lk in list(state.lookers):
            lk.retire()
            getattr(lk.frames, "rest", lambda: None)()
        try:
            peers.release_all(port)
            peers.withdraw("faces", port)
        except Exception:                                    # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
