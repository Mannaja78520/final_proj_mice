"""Only the person in front is called (user 2026-12-25).

THE PROMISES: of everybody a camera sees, one face is called - the biggest that
is close enough and near the middle. A stranger there gets the stranger words
and no name, so a registered person standing behind them is not named. The
same person is not called again on every look. The words reach the TV page as
text, and the box that says who is in front never leaves this PC.
"""
import importlib.util
import json
import sys

import qc as F


AREA = "hub"
TITLE = "the rig calls only the person in front"


def _load(name, rel):
    sys.path.insert(0, str(F.CODE / "apps" / "faces"))
    spec = importlib.util.spec_from_file_location(name, F.CODE / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def face(who, pid, x, size, known=True):
    return {"who": who, "id": pid, "known": known,
            "box": [x - size / 3, 0.3, x + size / 3, 0.3 + size]}


def run(t):
    A = _load("_faces_friend_api_front", "apps/faces/friend_api.py")
    cfg = {"on": True, "minSize": 0.15, "centerWidth": 0.6}
    near = face("Ann", "P1", 0.5, 0.4)
    far = face("Bo", "P2", 0.5, 0.2)
    side = face("Cy", "P3", 0.95, 0.6)
    tiny = face("Di", "P4", 0.5, 0.05)
    stranger = face("", "", 0.5, 0.5, known=False)

    t.eq(A.front([far, near, side, tiny], cfg), (True, near),
         "the biggest face in the middle, not the bigger one at the edge")
    t.eq(A.front([near, stranger], cfg), (True, stranger),
         "a stranger in front is the one, so the person behind is not named")
    t.eq(A.front([side, tiny], cfg), (True, None), "nobody near and in the middle: nobody")
    t.eq(A.front([near], dict(cfg, on=False)), (False, None), "switched off: not judged")
    t.eq(A.front([{"who": "Ann", "known": True}], cfg), (False, None),
         "no box: not judged, so the old behaviour stays")
    t.eq(A.front([dict(near, box=[10, 20, 200, 300])], cfg), (False, None),
         "a box in pixels is not judged as a part of the picture")

    R = _load("_faces_rules_front", "apps/faces/rules.py")
    shipped, why = R.load()
    t.ok(shipped and not why, "the shipped rules.json loads", why)
    t.ok(shipped["front"]["on"] is True and shipped["greet"] is False,
         "front-only ships on; speaking itself stays off")
    t.ok("{name}" not in shipped["wording"]["entry"]["unknown"],
         "the stranger words carry no name", shipped["wording"]["entry"]["unknown"])
    for bad in ({"on": "yes"}, {"on": True, "minSize": 2, "centerWidth": 0.6},
                {"on": True, "minSize": 0.1, "centerWidth": 0}, {"on": True},
                {"on": True, "minSize": True, "centerWidth": 0.6}):
        t.ok("front" in R.check(dict(shipped, front=bad)), "a wrong setting is refused", bad)

    # ---- the watcher: who is handed to the greeter ----------------------
    S = _load("_faces_service_front", "apps/faces/service.py")
    st = S.State("reconize")
    st.front_cfg = lambda: cfg
    st.real_camera = lambda camera: True
    got = st.sighting("door", [near, far], "look")
    t.eq([(e["who"], e["hasCamera"]) for e in got], [("Ann", True)],
         "two registered people: only the front one is greeted")
    t.eq(st.sighting("door", [near, far], "look"), [], "not again on the next look")
    got = st.sighting("door", [stranger, near], "look")
    t.eq([(e["who"], e["known"]) for e in got], [("", False)],
         "a stranger steps in front: the stranger words, no name")
    t.eq(st.sighting("door", [side], "look"), [], "somebody at the edge only: silence")
    now = st.present("door", 10)
    t.ok("front" in now and now["front"] is None,
         "/present says nobody is in front, so Voice does not name the edge", now)

    for sc in st.scenes.values():
        sc["at"] -= 60                # the look is old: present() falls back to history
    t.eq(st.present("", 120, theirs=False)["people"], [],
         "the fallback does not name the people behind the front one")

    said = []
    st.greeter = type("G", (), {"consider": staticmethod(said.append)})()
    real_thread = S.threading.Thread
    S.threading.Thread = lambda target, args=(), daemon=True: type(
        "T", (), {"start": staticmethod(lambda: target(*args))})()
    try:
        feed = {"who": "Bo", "id": "P2", "known": True, "camera": "door",
                "hasCamera": True, "source": "ws"}
        st.greet(feed)
        t.eq(said, [], "their feed cannot greet somebody else while our look chooses")
        st.greet(dict(feed, camera="other-door"))
        t.eq(len(said), 1, "a camera we do not look through still greets from the feed")
    finally:
        S.threading.Thread = real_thread

    # ---- the look loop really greets ------------------------------------
    look = (F.CODE / "apps" / "faces" / "look.py").read_text(encoding="utf-8")
    t.ok("self.state.greet(" in look, "what a look finds is handed to the greeter")

    # ---- the words reach the screen, with where they came from ----------
    base, main = F.start_hub()
    main.hub_speak.SPEECH.tts = lambda *a: (None, "qc: no voice here")
    F.logout_qc()
    sent, why = R.Greeter(hub=base)._post({"text": "qc front words", "whenBusy": "queue"})
    status = main.hub_speak.SPEECH.status()
    jobs = [j for j in [status.get("now")] + status.get("queue", []) + status.get("recent", [])
            if j and j.get("text") == "qc front words"]
    t.ok(jobs and jobs[0].get("source") == "faces",
         "a greeting is marked as the face app's, so the TV shows only those", (sent, why, jobs[:1]))

    service = (F.CODE / "apps" / "faces" / "service.py").read_text(encoding="utf-8")
    t.ok('res.pop("front", None)' in service, "another website is never told who is in front")
    tv = (F.CODE / "apps" / "tv" / "index.html").read_text(encoding="utf-8")
    t.ok('j.source === "faces"' in tv and '["making", "playing", "done"]' in tv and "if (!this.authed) return;" in tv,
         "the TV shows the face app's words, and asks only when logged in")
