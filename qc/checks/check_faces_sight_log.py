"""Who was seen where and when is written as folders (user 2026-12-25).

Disposable folder, made-up faces, no camera and no face app."""
import importlib.util
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "each sighting is one file a person can browse; pictures only with the switch on"


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "faces"))
    spec = importlib.util.spec_from_file_location("_sight_log_qc", F.CODE / "apps" / "faces" / "sight_log.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    import json
    for code in ("en", "th", "ja", "zh"):
        pack = json.loads((F.CODE / "apps" / "faces" / "lang" / (code + ".json")).read_text(encoding="utf-8"))
        t.ok("Copy to folder" in pack["strings"] and list(pack) == ["strings"],
             "%s: the folder box's words are where the page reads them" % code, str(list(pack)[:4]))
    with tempfile.TemporaryDirectory() as tmp:
        log = m.SightLog(tmp, lambda: {"Ann": "Red-Fox-001"})
        ann = {"who": "Ann", "id": "7", "known": True, "box": [1, 2, 3, 4], "score": 0.7}
        first = log.see("Hall cam", ann, "2026-12-25T14:00:00", "look")
        t.eq(first and first.relative_to(tmp).as_posix(),
             "Hall cam/Ann(Red-Fox-001)/2026-12-25_14-00-00.txt", "camera/name(codename)/time")
        for s in range(10, 300, 10):
            log.see("Hall cam", ann, "2026-12-25T14:%02d:%02d" % (s // 60, s % 60), "look")
        t.eq(len(list(Path(tmp).rglob("*.txt"))), 1, "standing there for 5 minutes is one entry")
        later = log.see("Hall cam", ann, "2026-12-25T14:07:00", "look", b"JPEG")
        t.ok(later and later.with_suffix(".jpg").read_bytes() == b"JPEG",
             "back after a minute away is a new entry, with the picture when one is given")
        t.ok(first and not first.with_suffix(".jpg").exists(), "no picture unless one is given")
        other = log.see("pc:FHD/..\\x", {"known": False, "codename": "Jade-Owl-002"}, "2026-12-25T14:00:00")
        t.ok(other and Path(tmp) in other.parents and other.parent.name == "Jade-Owl-002",
             "a camera name never becomes a path", str(other))
        t.eq(m.safe_name(".."), "unknown", "dots are not a folder name")
        t.eq(m.safe_name("con"), "_con", "a Windows device name is changed")
        with tempfile.TemporaryDirectory() as far:
            two = m.SightLog(Path(tmp) / "log", settings=Path(tmp) / "set" / "s.json")
            two.see("cam", ann, "2026-12-25T15:00:00", "look", b"JPEG")
            t.eq((two.copy_to(), two.sync()), ("", 0), "no folder chosen: this PC only")
            t.eq(two.set_copy_to(str(Path(far) / "nope"))[1], 400, "a folder that is not there is refused")
            t.eq(two.set_copy_to(str(two.root))[1], 400, "the log cannot be copied into itself")
            t.eq(two.set_copy_to(far)[1], 200, "an existing folder is saved")
            t.eq((two.sync(), two.sync()), (2, 0), "text and picture are copied once")
            t.eq(len(list(two.root.rglob("*.*"))), 2, "and stay on this PC")
            got = (F.CODE / "main_python" / "hub_api_faces.py").read_text(encoding="utf-8")
            t.ok('{"ok": True, "hidden": True}' in got, "a visitor who is not signed in sees no folder path")
            two.settings.write_text('{"copyTo": "Z:/gone/for/good"}', encoding="utf-8")
            t.ok(two.sync() == 0 and two.copy_error, "an unplugged folder is reported", two.copy_error)
            two.min_free = 1 << 62
            full = two.see("cam", ann, "2026-12-25T16:00:00", "look", b"JPEG")
            t.ok(full and not full.with_suffix(".jpg").exists() and two.error,
                 "a nearly full disk keeps the text and drops the picture", two.error)
            two.see("cam", ann, "2026-12-25T17:00:00", "look")
            t.ok(two.error, "a sighting without a picture keeps the disk warning")
        with tempfile.TemporaryDirectory() as stay:
            log = m.SightLog(Path(stay) / "log", settings=Path(stay) / "s.json")
            face = {"who": "Bo", "known": True, "box": [0.4, 0.2, 0.6, 0.6]}

            def names(cam, secs, start=0, **more):
                got = [log.see(cam, dict(face, **more), "2026-12-25T18:00:%02d" % (start + s), "look")
                       for s in secs]
                return [p.name[11:] for p in got if p]

            t.eq(names("door", range(6)), ["18-00-00.txt", "18-00-03_engaged.txt"],
                 "by default: seen at once, marked once after 3 seconds")
            t.eq(names("walk", (0, 1, 2)), ["18-00-00.txt"], "walking past is not marked")
            t.eq(log.set_rule("only", "only", 3, 0)[1], 200, "a camera can write only who stops")
            t.eq(names("only", (0, 1, 8, 9, 10)), [], "a break starts the seconds again")
            t.eq(names("only", (11,)), ["18-00-11_engaged.txt"], "and the stay is written when long enough")
            log.set_rule("plain", "all", 3, 0)
            t.eq(names("plain", range(6)), ["18-00-00.txt"], "everyone, with no mark")
            log.set_rule("near", "only", 1, 0.3)
            t.eq(names("near", range(4), box=[0.4, 0.4, 0.5, 0.5]), [], "a far face does not count")
            t.eq(names("near", (4, 5)), ["18-00-05_engaged.txt"], "a near face does")
            t.eq(log.set_rule("near", "maybe", 3, 0)[1], 400, "an unknown choice is refused")
            t.eq(log.set_rule("near", "tag", 0, 0)[1], 400, "0 seconds is refused")
            log.set_rule("twice", "only", 3, 0)
            t.eq(names("twice", (0, 4)), [], "two passes 4 seconds apart are not a stay")
            log.set_rule("two", "only", 3, 0.3)
            for sec in range(4):   # one picture, a near stranger and a far one
                for box in ([0, 0.1, 0.4, 0.8], [0.6, 0.1, 0.7, 0.2]):
                    log.see("two", {"known": False, "box": box},
                            "2026-12-25T18:00:%02d" % sec, "look")
            t.eq(len(list((log.root / "two").rglob("*_engaged.txt"))), 1,
                 "a far face in the same picture does not undo a near stay")
            log.set_copy_to(stay)
            t.eq((log.rule("near")["mode"], log.copy_to()), ("only", stay),
                 "saving the folder keeps the camera choices")
        blocked = Path(tmp) / "file"
        blocked.write_text("x", encoding="utf-8")
        bad = m.SightLog(blocked)
        t.ok(bad.see("cam", ann) is None and bad.error, "a disk error is reported, not raised", bad.error)
    with tempfile.TemporaryDirectory() as back:
        log = m.SightLog(Path(back) / "log")
        face = {"who": "Cy", "known": True, "box": [0.1, 0.2, 0.3, 0.4]}
        log.see("door", face, "2026-12-25T10:00:00", "look", b"JPEG")
        log.see("hall", {"known": False}, "2026-12-25T11:00:00", "look")
        got = log.recent()
        t.eq([(i["camera"], i["known"], i["picture"]) for i in got["items"]],
             [("hall", False, False), ("door", True, True)], "looking back: newest first")
        t.eq((got["total"], len(log.recent(1)["items"]), got["items"][1]["box"]),
             (2, 1, [0.1, 0.2, 0.3, 0.4]), "with a limit, the count and the face box")
        t.eq(log.picture(got["items"][1]["id"]), b"JPEG", "one picture is read back")
        (Path(back) / "secret.jpg").write_bytes(b"NO")
        t.eq([log.picture(x) for x in ("../secret", "door/../../secret", "door/Cy/..", "C:/x/y", "")],
             [None] * 5, "nothing outside the log is served")
        hub = (F.CODE / "main_python" / "hub_api_faces.py").read_text(encoding="utf-8")
        part = hub.split('if path == "/api/faces/sightings":')[1].split("/api/faces/enroll/check")[0]
        t.eq(part.count("if not self.logged_in():"), 2, "list and picture both need a sign-in")

        away = {"known": False, "box": [0.12, 0.2, 0.32, 0.4]}
        log.see("gate", face, "2026-12-25T12:00:00", "look")
        t.ok(log.see("gate", away, "2026-12-25T12:00:05", "look") is None,
             "the same spot right after a name is that person turned away")
        t.ok(log.see("gate", {"known": False, "box": [0.7, 0.2, 0.8, 0.4]}, "2026-12-25T12:00:06", "look"),
             "somebody elsewhere in the picture is still written")
        t.ok(log.see("gate", away, "2026-12-25T12:05:00", "look"),
             "and so is a stranger there later")

    over_http(t, m)

    import io
    import friend_api
    said = {"kept": False, "faces": [
        {"status": "unknown", "face_score": 0.55},
        {"status": "unknown", "face_score": 0.80},
        {"status": "matched", "name": "Cy", "face_score": 0.55}]}
    real = friend_api.urllib.request.urlopen
    friend_api.urllib.request.urlopen = lambda *a, **k: io.BytesIO(json.dumps(said).encode("utf-8"))
    try:
        entry = {"api": "http://127.0.0.1:1", "asks": {"person": {"who": "name"}, "look": {
            "path": "/x", "sure": "face_score", "minSure": 0.65}}}
        state, faces, _ = friend_api.look(entry, "t", b"JPEG")
    finally:
        friend_api.urllib.request.urlopen = real
    t.eq((state, sorted(f["known"] for f in faces)), ("ok", [False, True]),
         "an unsure box of nobody is dropped; a recognised one is kept")


def over_http(t, m):
    """The same list through the real watcher and hub, signed out and in."""
    import json
    import os
    import threading
    from http.server import ThreadingHTTPServer
    spec = importlib.util.spec_from_file_location("_faces_service_seen", F.CODE / "apps" / "faces" / "service.py")
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)
    with tempfile.TemporaryDirectory() as tmp:
        st = S.State("reconize")
        st.sight_log = m.SightLog(Path(tmp) / "log")
        st.sight_log.see("door", {"who": "Cy", "known": True}, "2026-12-25T10:00:00", "look", b"JPEG")
        S.Handler.state = st
        srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        cfg = Path(tmp) / "faces.json"
        cfg.write_text(json.dumps({"service": "http://127.0.0.1:%d" % srv.server_port}), encoding="utf-8")
        was = os.environ.get("MICE_FACES_CONFIG")
        os.environ["MICE_FACES_CONFIG"] = str(cfg)
        try:
            base, _ = F.start_hub()
            F.logout_qc()
            ident = st.sight_log.recent()["items"][0]["id"].replace(" ", "%20")
            listed, one = base + "/api/faces/sightings", base + "/api/faces/sightings/picture?id="
            code, body = F.get(listed)
            t.eq((code, json.loads(body).get("hidden"), "Cy" in str(body)), (200, True, False),
                 "signed out: no names")
            t.eq(F.get(one + ident)[0], 403, "signed out: no picture")
            F.login(base)
            code, body = F.get(listed)
            t.eq((code, json.loads(body)["total"]), (200, 1), "signed in: the list")
            t.eq((F.get(one + ident)[0], F.get(one + "nope/nope/nope")[0]), (200, 404),
                 "signed in: the picture, and 404 for one that is not there")
        finally:
            F.logout_qc()
            if was is None:
                os.environ.pop("MICE_FACES_CONFIG", None)
            else:
                os.environ["MICE_FACES_CONFIG"] = was
            srv.shutdown()
            srv.server_close()
