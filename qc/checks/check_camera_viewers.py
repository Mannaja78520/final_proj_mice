"""Camera viewer details: relay tracking, identification, UI, and 4-lang parity.

Checks the non-hardware parts of showing who is using each camera when a user
clicks "In use right now: <N>" on the Cameras page.
"""
import json
from pathlib import Path
from types import SimpleNamespace

AREA = "camera"
TITLE = "camera viewer details track named viewers and expose clickable UI"

ROOT = Path(__file__).resolve().parents[2]
CAM_DIR = ROOT / "apps" / "camera"

REQUIRED_STRINGS = (
    "Cameras page live view",
    "Separate window",
    "Face recognition",
    "Virtual camera",
    "Photobooth",
    "Taking a picture",
    "Web browser",
    "Other program",
    "Other viewer",
    "Nobody is watching right now.",
    "Active right now:",
    "Could not refresh who is using this camera.",
)


def _fake_handler(referer="", ua="", host="127.0.0.1"):
    headers = {}
    if referer:
        headers["Referer"] = referer
    if ua:
        headers["User-Agent"] = ua
    return SimpleNamespace(headers=headers, client_address=(host, 12345))


def run(t):
    import sys

    if str(CAM_DIR) not in sys.path:
        sys.path.insert(0, str(CAM_DIR))

    import cam_relay
    import cam_stream
    import cam_web

    # 1. CamRelay tracks named viewers and supports zero-arg join()/leave().
    relay = cam_relay.CamRelay("127.0.0.1:0")
    # Prevent spawning a background puller thread against a dummy address.
    class _DummyThread:
        def is_alive(self):
            return True

    relay.thread = _DummyThread()
    tok1 = relay.join(who="live")
    tok2 = relay.join(who="program", detail="Python")
    relay.join()  # zero-arg backward compatibility
    listed = relay.viewer_list()
    t.ok(relay.viewers == 3 and len(listed) == 3, "relay tracks 3 viewers", str(listed))
    kinds = [e["kind"] for e in listed]
    t.ok("live" in kinds and "program" in kinds and "other" in kinds, "relay keeps viewer kinds", str(kinds))
    t.ok(any(e["detail"] == "Python" for e in listed), "relay keeps viewer detail", str(listed))

    relay.leave(tok2)
    t.ok(relay.viewers == 2 and all(e["kind"] != "program" for e in relay.viewer_list()),
         "leave(token) removes exact entry", str(relay.viewer_list()))
    relay.leave(tok1)
    relay.leave()
    t.ok(relay.viewers == 0 and relay.viewer_list() == [], "relay clears entries at zero", str(relay.viewer_list()))

    # 2. FaceStreamChannel merges into PcCamRelay.viewer_list().
    pc = cam_relay.PcCamRelay("pc:Test", run=[], face_stream="face")
    pc.thread = _DummyThread()
    pc_tok = pc.join(who="virtual")
    face_tok = pc.face_channel.join(who="faces")
    merged = pc.viewer_list()
    t.ok(pc.total_viewers() == 2 and {e["kind"] for e in merged} == {"virtual", "faces"},
         "PcCamRelay merges face_channel viewers", str(merged))
    pc.face_channel.leave(face_tok)
    pc.leave(pc_tok)
    t.ok(pc.total_viewers() == 0 and pc.viewer_list() == [], "PcCamRelay clears both channels", str(pc.viewer_list()))

    # 3. WebCamRelay tracks named viewers without spawning a thread.
    w = cam_web.WebCamRelay("abc123", "Desk")
    wtok = w.join(who="window")
    t.ok(w.viewers == 1 and w.viewer_list() and w.viewer_list()[0]["kind"] == "window",
         "WebCamRelay tracks viewer", str(w.viewer_list()))
    w.leave(wtok)
    t.ok(w.viewers == 0 and w.viewer_list() == [], "WebCamRelay clears viewer", str(w.viewer_list()))

    # 4. identify_viewer() classifies query params, referers, user agents, and remote IPs.
    cases = [
        (_fake_handler(), {"who": ["live"]}, False, ("live", "")),
        (_fake_handler(), {"who": ["window"]}, False, ("window", "")),
        (_fake_handler(), {"stream": ["face"]}, False, ("faces", "")),
        (_fake_handler(), {}, True, ("snapshot", "")),
        (_fake_handler(referer="http://127.0.0.1:8080/app/camera/watch.html?dev=pc:A"), {}, False, ("window", "")),
        (_fake_handler(referer="http://127.0.0.1:8080/app/camera/index.html"), {}, False, ("live", "")),
        (_fake_handler(referer="http://127.0.0.1:8080/app/faces/index.html"), {}, False, ("faces", "")),
        (_fake_handler(referer="http://127.0.0.1:8131/"), {}, False, ("photobooth", "")),
        (_fake_handler(ua="Python-urllib/3.12"), {}, False, ("program", "Python")),
        (_fake_handler(ua="Lavf/60.3.100"), {}, False, ("program", "FFmpeg")),
        (_fake_handler(ua="Mozilla/5.0 Chrome/120.0", host="192.168.1.25"), {}, False, ("browser", "192.168.1.25")),
    ]
    for handler, q, snap, expected in cases:
        got = cam_stream.identify_viewer(handler, q, snapshot=snap)
        t.ok(got == expected, "identify_viewer %s -> %s" % (q or handler.headers, expected), str(got))

    # 4b. The viewer's address is only for this PC or a logged-in person.
    hub_src = (CAM_DIR.parents[1] / "main_python" / "hub_api_cameras.py").read_text(encoding="utf-8")
    t.ok("_viewer_details_allowed" in hub_src and 'detail=""' in hub_src,
         "GET /api/cameras hides viewer addresses from visitors")

    # 4c. A caller without a token removes an unnamed viewer, not a named one.
    named = cam_relay.FaceStreamChannel.__new__(cam_relay.FaceStreamChannel)
    named.viewers, named._viewer_entries = 1, {1: {"kind": "live"}, 2: {"kind": "other"}}
    cam_relay.CamRelay._remove_viewer_locked(named)
    t.ok(list(named._viewer_entries) == [1], "tokenless leave keeps the named viewer",
         str(named._viewer_entries))

    # 5. Frontend UI hooks and who= params.
    app_js = (CAM_DIR / "app.js").read_text(encoding="utf-8")
    t.ok('class="viewer-toggle"' in app_js and 'aria-expanded="false"' in app_js,
         "app.js has clickable viewer toggle")
    t.ok('class="viewer-panel' in app_js and "_renderViewerPanel" in app_js,
         "app.js has viewer details panel")
    t.ok("who=live" in app_js and "who=snapshot" in app_js,
         "app.js tags live and snapshot")

    watch_html = (CAM_DIR / "watch.html").read_text(encoding="utf-8")
    t.ok("who=window" in watch_html, "watch.html tags window")

    style_css = (CAM_DIR / "style.css").read_text(encoding="utf-8")
    t.ok(".viewer-toggle" in style_css and ".viewer-panel" in style_css,
         "style.css styles viewer toggle and panel")

    # 6. Four-language strings exist for viewer panel labels.
    for lang in ("th", "ja", "zh"):
        data = json.loads((CAM_DIR / "lang" / (lang + ".json")).read_text(encoding="utf-8"))
        strings = data.get("strings") or {}
        missing = [s for s in REQUIRED_STRINGS if not strings.get(s)]
        t.ok(not missing, "lang/%s.json has all viewer strings" % lang, str(missing))
