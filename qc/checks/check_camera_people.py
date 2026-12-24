"""The Cameras page says who the face app sees at each camera (user 2026-12-24).

* Counting never sends a second picture: names come from the look already
  made, codenames from their visitor list. identify is never called.
* Their app off means "not running", never "0 people".
* A guest gets two numbers. Names and codenames are for a logged-in person,
  and never for a cross-origin caller.
"""
import importlib.util
import json
import shutil
import subprocess
import sys

import qc as F


AREA = "hub"
TITLE = "the camera card counts registered and unregistered people without a second scan"


def _load(name, rel):
    for folder in (str(F.CODE / rel.rsplit("/", 1)[0]), str(F.CODE)):
        if folder not in sys.path:
            sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(name, F.CODE / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run(t):
    _watcher(t)
    _hub(t)
    _route(t)
    _page(t)


def _watcher(t):
    S = _load("_faces_service_people", "apps/faces/service.py")
    fake = _load("_fake_friend_people", "qc/lib/fake_friend.py").FakeFriend
    friend = fake(("look", "identify", "visitors"))
    try:
        st = S.State("reconize")
        entry = dict(st.entry(), api=friend.url)
        st.entry = lambda entry=entry: entry
        st.token_now = lambda: (sys.modules["_fake_friend_people"].TOKEN, "")
        look = _load("_faces_look_people", "apps/faces/look.py")
        lk = look.Looker(st, "door-1", lambda seen, timeout: (seen + 1, b"jpeg"))
        st.lookers = [lk]
        lk.step(0)
        got = st.present("door-1")
        t.ok(got["looking"] and got["facesNow"] == 2 and got["unknownNow"] == 1,
             "one registered and one unregistered face are counted", got)
        t.ok(st.codenames() == {"Boss Somchai": "Amber-Otter-000"},
             "a registered person's codename comes from their list", st.codenames())
        st.codenames()
        lists = [c for c in friend.calls if c[1] == "/api/visitors"]
        t.ok(len(lists) == 1, "the list is kept for a while, not asked on every poll", len(lists))
        t.ok(not [c for c in friend.calls if c[1] == "/api/visitors/identify"],
             "counting and naming never send a second picture")
        with st._events_lock:
            st.scenes.clear()
        lk._say("off", "their app is not answering")
        t.ok(st.present("door-1")["looking"] is False,
             "their app off is not reported as nobody there", st.present("door-1"))
    finally:
        friend.stop()


def _hub(t):
    H = _load("_hub_api_faces_people", "main_python/hub_api_faces.py")
    answer = {"ok": True, "cameras": ["Front"], "from": "look", "looking": True,
              "facesNow": 2, "unknownNow": 1,
              "people": [{"who": "Boss Somchai", "id": "P0123", "callAs": "Boss"}],
              "codenames": {"Boss Somchai": "Amber-Otter-000"}}
    asked = []

    def ask(method, what="", timeout=0, **_kw):
        asked.append(what)
        return dict(answer), 200

    cfg = {}

    class Hub:
        class registry:
            @staticmethod
            def load(_path):
                return cfg

        class cam_relay:
            @staticmethod
            def pc_devices(_pc):
                return ["First Cam", "Second Cam"]

        @staticmethod
        def asset(*parts):
            return F.CODE.joinpath(*parts)

    old = (H.ask, H._hub)
    H.ask, H._hub = ask, Hub
    try:
        guest = H.people_at("usb:1", "Front", False)
        t.ok(guest["known"] == 1 and guest["unknown"] == 1 and guest["people"] == [],
             "a guest sees two numbers and no name", guest)
        t.ok(not any("codename" in w for w in asked), "a guest's poll asks for no codename", asked)
        staff = H.people_at("usb:1", "Front", True)
        t.ok(staff["people"] == [{"name": "Boss", "codename": "Amber-Otter-000"}],
             "a logged-in person sees the name and codename", staff)
        t.ok(not any("codename=1" in w for w in asked),
             "the page never asks the watcher to identify", asked)
        answer["looking"] = False
        t.ok(H.people_at("usb:1", "Front", True)["watching"] is False,
             "their app off reads as not running")
        t.ok(H.people_at("usb:2", "Another", True)["watching"] is False,
             "a camera nobody watches counts nobody")
        answer["looking"] = True
        cfg["look"] = {"cameras": [{"name": "Front", "dev": "usb:1"}]}
        asked.clear()
        t.ok(H.people_at("usb:1", "Renamed card", False)["watching"]
             and "/present?camera=Front" in asked,
             "faces.json's own name for a camera is used", asked)
        t.ok(H.people_at("usb:9", "Front", False)["watching"] is False,
             "a card with a fixed camera's name does not show its people")
        cfg["look"] = {"cameras": [{"name": "Front", "dev": "pc:"}]}
        t.ok(H.people_at("pc:First Cam", "", False)["watching"],
             "pc: means this PC's first webcam")
        t.ok(H.people_at("pc:Second Cam", "Front", False)["watching"] is False,
             "another webcam on this PC is not the first one")
    finally:
        H.ask, H._hub = old


def _route(t):
    C = _load("_hub_api_cameras_people", "main_python/hub_api_cameras.py")
    seen, out = [], []

    class Faces:
        @staticmethod
        def people_at(*a):
            seen.append(a)
            return {"ok": True}

    class Hub:
        hub_api_faces = Faces

    class Page(C.CamerasRoutes):
        named = False

        def logged_in(self):
            return self.named

        def send_json(self, data):
            out.append(data)

        def send_err(self, text):
            out.append(text)

    old = getattr(C, "_hub", None)
    C._hub = Hub
    try:
        page = Page()
        page.api_cameras("GET", "/api/cameras/people", {"name": ["Front"]})
        t.ok(out == ["which camera?"] and not seen, "a poll with no camera is refused", out)
        page.api_cameras("GET", "/api/cameras/people", {"dev": ["usb:1"], "name": ["Front"]})
        page.named = True
        page.api_cameras("GET", "/api/cameras/people", {"dev": ["usb:1"]})
        t.ok(seen == [("usb:1", "Front", False), ("usb:1", "", True)],
             "names follow who is logged in", seen)
    finally:
        C._hub = old


def _page(t):
    node = shutil.which("node")
    if not node:
        t.ok(True, "page text not checked here: node is not installed")
        return
    src = (F.CODE / "apps/camera/app.js").read_text(encoding="utf-8")
    at = src.index("  peopleHtml(d, face) {")
    method = src[at:src.index("\n  }\n", at) + 4]
    code = ("const c = { esc: s => String(s).replace(/</g, '&lt;'),\n" + method + "};\n"
            "console.log(JSON.stringify([c.peopleHtml(null, {checked: true}),"
            " c.peopleHtml({watching: false}, {checked: false}),"
            " c.peopleHtml({watching: true, known: 1, unknown: 1, named: false, people: []}),"
            " c.peopleHtml({watching: true, known: 1, unknown: 0, named: true,"
            " people: [{name: '<b>x', codename: 'Fox'}]})]));")
    run_ = subprocess.run([node, "-e", code], capture_output=True, text=True,
                          encoding="utf-8", timeout=30)
    t.ok(run_.returncode == 0, "the page code runs", run_.stderr[-300:])
    if run_.returncode:
        return
    off, unticked, guest, staff = json.loads(run_.stdout)
    t.ok("not running" in off and unticked == "", "off is said only when the switch is on", off)
    t.ok("after you log in" in guest, "a guest is told why there are no names", guest)
    t.ok("&lt;b>x (Fox)" in staff, "names are escaped and carry the codename", staff)
