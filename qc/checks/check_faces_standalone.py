"""Standalone and integrated fallback for apps/faces (PR 4 of camera-virtual-device).

Verifies:
1. Without hub and without camera app: apps/faces/service.py starts and serves
   GET /health with schemaVersion="1", app="faces", standalone=True,
   mode="standalone", hubPresent=False, cameraAppPresent=False, and /present
   works without error.
2. Without hub, with camera app announced: GET /health reports standalone=True,
   hubPresent=False, cameraAppPresent=True, and CameraFrameSource attaches in
   shared mode using the camera app's /api/dev/cam.stream URL.
3. With hub announced: GET /health reports standalone=False, mode="integrated",
   hubPresent=True, cameraAppPresent=True.
4. Without camera app, physical camera owned by another app (e.g. voice):
   Looker + CameraFrameSource returns state="busy", code=BUSY_CODE, and a
   4-language notice (en, th, zh, ja) asking to install/open MICE Camera, and
   State.health() surfaces cameraBusy=True and cameraNotice.
5. Without camera app, faces is first owner: CameraFrameSource acquires
   mode="owner", reads from owner_factory, and rest() releases the claim.
6. No circular HTTP calls: apps/faces/service.py health() reads peer files
   only via main_python/camera_share.py and does not import apps.voice.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "faces app standalone/integrated health and shared camera_share busy/share fallback"
SOLO = False


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _get_json(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except Exception:
        return 0, {}


def _wait_up(port, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        code, data = _get_json("http://127.0.0.1:%d/health" % port)
        if code == 200 and data.get("ok"):
            return data
        time.sleep(0.25)
    return None


def run(t):
    root = F.HUB.parent
    sys.path.insert(0, str(F.HUB))
    sys.path.insert(0, str(root / "apps" / "faces"))
    import camera_share
    import look
    import peers
    import service as faces_service

    tmp = Path(tempfile.mkdtemp(prefix="mice_faces_standalone_"))
    old_peers_dir = os.environ.get("MICE_PEERS_DIR")
    os.environ["MICE_PEERS_DIR"] = str(tmp / "peers")

    sock_voice = socket.socket()
    sock_voice.bind(("127.0.0.1", 0))
    sock_voice.listen(4)
    port_voice = sock_voice.getsockname()[1]

    sock_cam = socket.socket()
    sock_cam.bind(("127.0.0.1", 0))
    sock_cam.listen(4)
    port_cam = sock_cam.getsockname()[1]

    sock_hub = socket.socket()
    sock_hub.bind(("127.0.0.1", 0))
    sock_hub.listen(4)
    port_hub = sock_hub.getsockname()[1]

    sock_faces = socket.socket()
    sock_faces.bind(("127.0.0.1", 0))
    sock_faces.listen(4)
    port_faces = sock_faces.getsockname()[1]

    proc = None
    try:
        # 1. Start faces service standalone (no hub, no camera app).
        svc_port = _free_port()
        env = dict(os.environ, MICE_PEERS_DIR=str(tmp / "peers"))
        proc = subprocess.Popen(
            [sys.executable, str(root / "apps" / "faces" / "service.py"),
             "--port", str(svc_port), "--partner", "reconize"],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        h1 = _wait_up(svc_port)
        t.ok(isinstance(h1, dict) and h1.get("schemaVersion") == "1"
             and h1.get("app") == "faces",
             "standalone faces service serves versioned /health", h1)
        t.ok(h1 and h1.get("standalone") is True and h1.get("mode") == "standalone"
             and h1.get("hubPresent") is False and h1.get("cameraAppPresent") is False,
             "without hub or camera app: standalone=True, hubPresent=False, cameraAppPresent=False",
             h1)
        code, pres = _get_json("http://127.0.0.1:%d/present" % svc_port)
        t.ok(code == 200 and pres.get("ok") is True,
             "standalone faces /present works without hub or camera app", (code, pres))

        # 2. Without hub, with camera app announced.
        peers.announce("camera", port_cam, caps=["camera"], name="Cameras", alone=True)
        code, h2 = _get_json("http://127.0.0.1:%d/health" % svc_port)
        t.ok(code == 200 and h2.get("standalone") is True
             and h2.get("hubPresent") is False and h2.get("cameraAppPresent") is True,
             "without hub + with camera app: standalone=True, hubPresent=False, cameraAppPresent=True",
             h2)

        src_shared = look.CameraFrameSource("pc:TestCam", port_faces, stream="face")
        src_shared._attach()
        t.ok(src_shared.last_acquire and src_shared.last_acquire.get("mode") == "shared"
             and ("127.0.0.1:%d/api/dev/cam.stream" % port_cam) in src_shared.last_acquire.get("streamUrl", ""),
             "with camera app present, CameraFrameSource attaches in shared mode",
             src_shared.last_acquire)
        src_shared.rest()
        peers.withdraw("camera", port_cam)

        # 3. With hub announced (integrated mode).
        peers.announce("hub", port_hub, caps=["camera", "faces", "speak"], name="Hub", alone=False)
        code, h3 = _get_json("http://127.0.0.1:%d/health" % svc_port)
        t.ok(code == 200 and h3.get("standalone") is False
             and h3.get("mode") == "integrated"
             and h3.get("hubPresent") is True and h3.get("cameraAppPresent") is True,
             "with hub present: standalone=False, mode=integrated, hubPresent=True, cameraAppPresent=True",
             h3)
        peers.withdraw("hub", port_hub)

        # 4. Without camera app, another app (voice) holds physical camera -> 4-lang busy notice.
        r_voice = camera_share.acquire("pc:TestCam", port_voice, app_id="voice")
        t.ok(r_voice.get("ok") and r_voice.get("mode") == "owner",
             "voice takes physical camera first when camera app is absent", r_voice)

        st = faces_service.State("reconize")
        st.port = port_faces
        src_busy = look.CameraFrameSource("pc:TestCam", port_faces)
        lk = look.Looker(st, "TestCam", src_busy)
        st.lookers.append(lk)
        # Monkey-patch friend_api.offers so Looker.step tries to read a frame.
        orig_offers = look.friend_api.offers
        look.friend_api.offers = lambda _entry, _cap: (True, "ok")
        try:
            lk.step(0)
        finally:
            look.friend_api.offers = orig_offers
        t.ok(lk.status.get("state") == "busy"
             and lk.status.get("code") == camera_share.BUSY_CODE,
             "Looker reports busy with stable code instead of raw open error", lk.status)
        msgs = ((lk.status.get("notice") or {}).get("messages")) or {}
        t.ok(all(msgs.get(lang) for lang in ("en", "th", "zh", "ja")),
             "Looker busy notice includes all 4 languages (en, th, zh, ja)", list(msgs.keys()))
        h_busy = st.health()
        t.ok(h_busy.get("cameraBusy") is True and isinstance(h_busy.get("cameraNotice"), dict),
             "State.health() surfaces cameraBusy=True and cameraNotice", h_busy)

        # 5. Release voice claim -> faces acquires physical camera as owner, then releases on rest().
        camera_share.release("pc:TestCam", port_voice)
        called = []

        def fake_owner(_dev, _stream):
            def _fn(seen, _timeout):
                called.append(seen)
                return seen + 1, b"\xff\xd8fake\xff\xd9"
            _fn.rest = lambda: called.append("rest")
            return _fn

        src_own = look.CameraFrameSource("pc:TestCam", port_faces, owner_factory=fake_owner)
        seq, jpg = src_own(0, 1.0)
        t.ok(seq == 1 and jpg == b"\xff\xd8fake\xff\xd9"
             and src_own.last_acquire.get("mode") == "owner",
             "without camera app, faces takes physical camera as first owner",
             (seq, src_own.last_acquire))
        src_own.rest()
        r_after = camera_share.acquire("pc:TestCam", port_voice, app_id="voice")
        t.ok(r_after.get("ok") and r_after.get("mode") == "owner",
             "CameraFrameSource.rest() releases physical camera claim", r_after)
        camera_share.release("pc:TestCam", port_voice)

        # 6. No circular voice imports in faces service/look.
        svc_src = (root / "apps" / "faces" / "service.py").read_text(encoding="utf-8")
        look_src = (root / "apps" / "faces" / "look.py").read_text(encoding="utf-8")
        t.ok("apps.voice" not in svc_src and "apps.voice" not in look_src
             and "import voice" not in svc_src and "import voice" not in look_src,
             "faces service/look have no circular imports to voice")
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
        for s in (sock_voice, sock_cam, sock_hub, sock_faces):
            try:
                s.close()
            except OSError:
                pass
        peers.release_all(port_voice)
        peers.release_all(port_cam)
        peers.release_all(port_hub)
        peers.release_all(port_faces)
        if old_peers_dir is None:
            os.environ.pop("MICE_PEERS_DIR", None)
        else:
            os.environ["MICE_PEERS_DIR"] = old_peers_dir
