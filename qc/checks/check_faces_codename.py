"""Games get a codename for whoever is at the camera (user 2026-12-23).

* The camera loop never calls identify: that route may keep a face crop, and
  the loop's own rule is that nothing is kept.
* Asked for, one request goes per camera with a fresh picture.
* An app without the route, or a stale picture, gives an empty list.
* A PLACE can be asked instead of a camera: two programs asking the same place
  get the same people, and a place that cannot be read never answers with
  somebody seen elsewhere.
* "Who is playing?": faces and codenames for a place, never a real name; off
  whenever the face app cannot answer; only a listed game page may report plays.
"""
import importlib.util
import sys
import urllib.error
import urllib.request
import threading
import json
import http.server
import time

import qc as F


AREA = "hub"
TITLE = "a game can ask who is at a camera and get a codename, only when it asks"


def _load(name, rel):
    sys.path.insert(0, str(F.CODE / rel.rsplit("/", 1)[0]))
    spec = importlib.util.spec_from_file_location(name, F.CODE / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run(t):
    S = _load("_faces_service_codename", "apps/faces/service.py")
    fake = _load("_fake_friend_codename", "qc/lib/fake_friend.py").FakeFriend
    for offers, name in ((("look",), "without the route"), (("look", "identify"), "with the route")):
        friend = fake(offers)
        try:
            st = S.State("reconize")
            entry = dict(st.entry(), api=friend.url)
            st.entry = lambda entry=entry: entry
            st.token_now = lambda: (sys.modules["_fake_friend_codename"].TOKEN, "")
            look = _load("_faces_look_codename", "apps/faces/look.py")
            lk = look.Looker(st, "door-1", lambda seen, timeout: (seen + 1, b"jpeg"))
            st.lookers = [lk]
            lk.step(0)
            asked = [c for c in friend.calls if c[1] == "/api/visitors/identify"]
            t.ok(not asked, "%s: the camera loop never asks for a codename" % name, asked)
            got = st.visitors("door-1")
            if "identify" in offers:
                t.ok(sorted(v["codename"] for v in got) == ["Amber-Otter-000", "Amber-Otter-001"],
                     "a game that asks gets a codename per face", got)
                t.ok([v["who"] for v in got if v["known"]] == ["Boss Somchai"],
                     "a registered face keeps its name", got)
                t.ok(st.visitors("door-2") == [], "another camera has nobody to name")
                lk.last = (lk.last[0], time.time() - 3600)
                t.ok(st.visitors("door-1") == [], "an old picture is not who is there now")
            else:
                t.ok(got == [], "%s: no names, no error" % name, got)
        finally:
            friend.stop()
    places(t, S, fake)
    picker(t, S, fake)


def picker(t, S, fake):
    game = "http://127.0.0.1:4175"
    for offers in (("look",), ("look", "players")):
        friend = fake(offers)
        try:
            st = S.State("reconize")
            entry = dict(st.entry(), api=friend.url)
            st.entry = lambda entry=entry: entry
            st.token_now = lambda: (sys.modules["_fake_friend_codename"].TOKEN, "")
            start = {"zone": "Central hall", "app": "claw", "play_id": "p-1",
                     "event": "start", "players": ["a1"], "guessed": True}
            if "players" not in offers:
                got = st.players("Central hall")
                t.ok(got["picker"]["enabled"] is False and got["people"] == [] and got["why"],
                     "an app without the picker: off, and it says why", got)
                t.ok(st.play(start)[1] == 502 and not friend.plays,
                     "and a play is reported as not passed on")
                continue
            S.Handler.state = st
            S.faces_config = lambda: {"presentCorsOrigins": [game]}
            web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S.Handler)
            threading.Thread(target=web.serve_forever, daemon=True).start()
            try:
                def ask(method, path, origin="", body=None):
                    req = urllib.request.Request(
                        "http://127.0.0.1:%d%s" % (web.server_port, path), method=method,
                        data=None if body is None else json.dumps(body).encode("utf-8"))
                    if origin:
                        req.add_header("Origin", origin)
                    if body is not None:
                        req.add_header("Content-Type", "application/json")
                    try:
                        with urllib.request.urlopen(req, timeout=20) as r:
                            raw = r.read()
                            return r.status, dict(r.headers), json.loads(raw) if raw else {}
                    except urllib.error.HTTPError as e:
                        return e.code, dict(e.headers), {}
                code, head, got = ask("GET", "/players?zone=Central%20hall", game)
                t.ok([p["codename"] for p in got["people"]] == ["Amber-Otter", "Blue-Fox"]
                     and got["picker"] == {"enabled": True, "timeout_s": 60},
                     "the picker gets the people and the admin's setting, wait time capped", got)
                t.ok("Somchai" not in json.dumps(got) and got["people"][1]["photo"] == "",
                     "no real name and no outside picture address is passed on", got)
                t.ok(head.get("Access-Control-Allow-Origin") == game, "the listed game may read it")
                head = ask("GET", "/players?zone=Central%20hall", "http://evil.test")[1]
                t.ok("Access-Control-Allow-Origin" not in head, "another website may not")
                code, head, _ = ask("OPTIONS", "/plays", game)
                t.ok(code == 204 and head.get("Access-Control-Allow-Methods") == "POST",
                     "the listed game is let through the browser's first question", (code, head))
                t.ok(ask("OPTIONS", "/plays", "http://evil.test")[0] == 403
                     and ask("OPTIONS", "/act", game)[0] == 403,
                     "another website or another address is not")
                t.ok(ask("POST", "/plays", "http://evil.test", start)[0] == 403 and not friend.plays,
                     "another website cannot report a play")
                t.ok(ask("POST", "/act", game, {})[0] == 403, "the game may use /plays only")
                t.ok(ask("POST", "/plays", game, start)[2] == {"ok": True}
                     and friend.plays == [start], "the start reaches their app", friend.plays)
                t.ok(ask("POST", "/plays", game, dict(start, event="pause"))[0] == 400
                     and len(friend.plays) == 1, "a play that makes no sense is not passed on")
            finally:
                web.shutdown()
                web.server_close()
        finally:
            friend.stop()


def places(t, S, fake):
    for offers in (("look", "identify"), ("look", "identify", "zones")):
        friend = fake(offers)
        try:
            st = S.State("reconize")
            entry = dict(st.entry(), api=friend.url)
            st.entry = lambda entry=entry: entry
            st.token_now = lambda: (sys.modules["_fake_friend_codename"].TOKEN, "")
            got = st.place("Central hall", 10, True)
            if "zones" not in offers:
                t.ok(got["from"] == "" and got["facesNow"] == 0 and got["why"]
                     and st.zones()["zones"] == [],
                     "an app without places: nobody, and it says why", got)
                continue
            t.ok(st.zones()["zones"] == ["Central hall", "Door"], "the places can be listed")
            t.ok([p["who"] for p in got["people"]] == ["Boss Somchai"]
                 and got["facesNow"] == 2 and got["unknownNow"] == 1,
                 "a place answers who is there", got)
            t.ok([v["codename"] for v in got["visitors"]] == ["", "Amber-Otter-001"],
                 "with codenames for those not registered", got["visitors"])
            again = st.place("Central hall", 10)
            t.ok(again["people"] == got["people"] and "visitors" not in again,
                 "a second program on the same place gets the same people", again)
            door = st.place("Door", 10)
            t.ok(door["from"] == "zone" and door["people"] == [] and door["facesNow"] == 0,
                 "another place has nobody", door)
            web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S.Handler)
            S.Handler.state = st
            threading.Thread(target=web.serve_forever, daemon=True).start()
            try:
                def get(path):
                    with urllib.request.urlopen("http://127.0.0.1:%d%s" % (web.server_port, path), timeout=20) as r:
                        return json.loads(r.read().decode("utf-8"))
                by_name = get("/present?zone=Central%20hall&codename=1")
                t.ok(by_name["from"] == "zone" and by_name["facesNow"] == 2 and by_name["visitors"],
                     "the address a booth calls answers for that place", by_name)
                t.ok(get("/zones")["zones"] == ["Central hall", "Door"], "and lists the places")
            finally:
                web.shutdown()
                web.server_close()
        finally:
            friend.stop()
