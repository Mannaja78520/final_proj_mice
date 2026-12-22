"""Standalone and integrated fallback for apps/voice (PR 5 of camera-virtual-device).

Verifies:
1. Without hub and without camera app: VoiceHandler GET /health returns
   schemaVersion="1", app="voice", standalone=True, mode="standalone",
   hubPresent=False, cameraAppPresent=False, and GET /camera works cleanly.
2. Without hub, with camera app announced: GET /health reports standalone=True,
   hubPresent=False, cameraAppPresent=True, and GET /camera?dev=pc:TestCam
   returns share.mode="shared" with the camera app's /api/dev/cam.stream URL.
3. With hub announced: GET /health reports standalone=False, mode="integrated",
   hubPresent=True, cameraAppPresent=True.
4. Without camera app, physical camera owned by another app (e.g. faces):
   GET /camera?dev=pc:TestCam&lang=th returns share.ok=False, share.mode="busy",
   share.code=BUSY_CODE, and share.notice.messages in all 4 languages
   (en, th, zh, ja).
5. Without camera app, voice is first owner: release faces, voice acquires
   mode="owner", and release_camera frees it for another app.
6. No circular HTTP calls: Brain.health() reads local peer files only via
   main_python/camera_share.py and does not query faces /health or /state.
"""
import json
import os
import socket
import sys
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "voice app standalone/integrated health and shared camera_share busy/share fallback"
SOLO = False


def _get_json(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except Exception:
        return 0, {}


def _dummy_listener():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(64)

    def _drain():
        while True:
            try:
                conn, _ = s.accept()
                conn.close()
            except OSError:
                break

    threading.Thread(target=_drain, daemon=True).start()
    return s, s.getsockname()[1]


def run(t):
    root = F.HUB.parent
    sys.path.insert(0, str(F.HUB))
    sys.path.insert(0, str(root / "tools"))
    sys.path.insert(0, str(root / "apps" / "voice"))
    import camera_share
    import peers
    import registry
    import service as voice_service

    tmp = Path(tempfile.mkdtemp(prefix="mice_voice_standalone_"))
    old_peers_dir = os.environ.get("MICE_PEERS_DIR")
    os.environ["MICE_PEERS_DIR"] = str(tmp / "peers")

    sock_faces, port_faces = _dummy_listener()
    sock_cam, port_cam = _dummy_listener()
    sock_hub, port_hub = _dummy_listener()

    cfg_data = registry.load(root / "config" / "voice.json")
    cfg_data["face"] = {"on": False}
    tmp_cfg = tmp / "voice.json"
    tmp_cfg.write_text(json.dumps(cfg_data), encoding="utf-8")

    brain = voice_service.Brain(str(tmp_cfg),
                                str(root / "apps" / "voice" / "qa_data.json"))

    class _Handler(voice_service.VoiceHandler):
        pass

    _Handler.brain = brain
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port_voice = httpd.server_address[1]
    brain.port = port_voice
    srv = threading.Thread(target=httpd.serve_forever, daemon=True)
    srv.start()
    base = "http://127.0.0.1:%d" % port_voice

    try:
        # 1. Without hub, without camera app.
        code, h1 = _get_json(base + "/health")
        t.ok(code == 200 and h1.get("schemaVersion") == "1"
             and h1.get("app") == "voice" and h1.get("service") == "voice",
             "standalone voice /health returns versioned payload", (code, h1))
        t.ok(h1.get("standalone") is True and h1.get("mode") == "standalone"
             and h1.get("hubPresent") is False and h1.get("cameraAppPresent") is False,
             "without hub or camera app: standalone=True, hubPresent=False, cameraAppPresent=False",
             h1)
        code, c1 = _get_json(base + "/camera")
        t.ok(code == 200 and c1.get("ok") is True and c1.get("hubPresent") is False
             and c1.get("cameraAppPresent") is False,
             "voice /camera works without hub or camera app", (code, c1))

        # 2. Without hub, with camera app announced.
        peers.announce("camera", port_cam, caps=["camera"], name="Cameras", alone=True)
        code, h2 = _get_json(base + "/health")
        t.ok(code == 200 and h2.get("standalone") is True
             and h2.get("hubPresent") is False and h2.get("cameraAppPresent") is True,
             "without hub + with camera app: standalone=True, hubPresent=False, cameraAppPresent=True",
             h2)
        code, c2 = _get_json(base + "/camera?dev=pc:TestCam")
        sh = (c2.get("share") or {})
        t.ok(code == 200 and sh.get("ok") is True and sh.get("mode") == "shared"
             and ("127.0.0.1:%d/api/dev/cam.stream" % port_cam) in sh.get("streamUrl", ""),
             "with camera app present, voice /camera attaches in shared mode", c2)
        peers.withdraw("camera", port_cam)

        # 3. With hub announced (integrated mode).
        peers.announce("hub", port_hub, caps=["camera", "faces", "speak"], name="Hub", alone=False)
        code, h3 = _get_json(base + "/health")
        t.ok(code == 200 and h3.get("standalone") is False
             and h3.get("mode") == "integrated"
             and h3.get("hubPresent") is True and h3.get("cameraAppPresent") is True,
             "with hub present: standalone=False, mode=integrated, hubPresent=True, cameraAppPresent=True",
             h3)
        peers.withdraw("hub", port_hub)

        # 4. Without camera app, physical camera owned by faces -> 4-lang busy notice.
        r_faces = camera_share.acquire("pc:TestCam", port_faces, app_id="faces")
        t.ok(r_faces.get("ok") and r_faces.get("mode") == "owner",
             "faces takes physical camera first when camera app is absent", r_faces)
        code, c_busy = _get_json(base + "/camera?dev=pc:TestCam&lang=th")
        sh_busy = c_busy.get("share") or {}
        t.ok(code == 200 and sh_busy.get("ok") is False and sh_busy.get("mode") == "busy"
             and sh_busy.get("code") == camera_share.BUSY_CODE,
             "voice /camera returns structured busy notice instead of raw open error", sh_busy)
        msgs = ((sh_busy.get("notice") or {}).get("messages")) or {}
        t.ok(all(msgs.get(lang) for lang in ("en", "th", "zh", "ja")),
             "voice busy notice includes all 4 languages (en, th, zh, ja)", list(msgs.keys()))

        # 5. Release faces -> voice acquires as owner and releases cleanly.
        camera_share.release("pc:TestCam", port_faces)
        own = brain.camera_access("pc:TestCam")
        t.ok(own.get("ok") is True and own.get("mode") == "owner",
             "without camera app, voice takes physical camera as first owner", own)
        brain.release_camera("pc:TestCam")
        after = camera_share.acquire("pc:TestCam", port_faces, app_id="faces")
        t.ok(after.get("ok") is True and after.get("mode") == "owner",
             "voice.release_camera frees physical camera claim", after)
        camera_share.release("pc:TestCam", port_faces)

        # 6. No circular HTTP call to faces inside Brain.health().
        called_faces = []
        orig_query = brain._query_faces_service
        brain._query_faces_service = lambda *a, **kw: called_faces.append(1) or ""
        try:
            brain.health()
        finally:
            brain._query_faces_service = orig_query
        t.ok(not called_faces, "Brain.health() makes no circular call to faces service")
    finally:
        httpd.shutdown()
        httpd.server_close()
        for s in (sock_faces, sock_cam, sock_hub):
            try:
                s.close()
            except OSError:
                pass
        peers.release_all(port_faces)
        peers.release_all(port_cam)
        peers.release_all(port_hub)
        peers.release_all(port_voice)
        if old_peers_dir is None:
            os.environ.pop("MICE_PEERS_DIR", None)
        else:
            os.environ["MICE_PEERS_DIR"] = old_peers_dir
