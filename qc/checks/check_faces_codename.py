"""Games get a codename for whoever is at the camera (user 2026-12-23).

* The camera loop never calls identify: that route may keep a face crop, and
  the loop's own rule is that nothing is kept.
* Asked for, one request goes per camera with a fresh picture.
* An app without the route, or a stale picture, gives an empty list.
"""
import importlib.util
import sys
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
