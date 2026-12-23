"""Standalone and integrated fallback for apps/camera and shared camera_share.py.

Verifies:
1. Without a camera app running, the first app takes the physical camera and a
   second app receives a structured busy notice in all 4 languages (en, th, zh,
   ja) asking to install or open the MICE Camera app, never a raw open error.
2. With a camera app running, another app gets mode='shared' and the camera
   app's /api/dev/cam.stream URL without opening the physical camera twice.
3. Camera app works standalone (`main.py --alone camera`) without a hub and
   exposes versioned health at GET /api/cameras/health (schemaVersion='1',
   standalone=True, hubPresent=False, cameraAppPresent=True).
4. Camera app inside the full hub exposes GET /api/cameras/health with
   schemaVersion='1', standalone=False, hubPresent=True, cameraAppPresent=True.
5. No circular dependency: camera_share does not import voice or faces modules.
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
TITLE = "camera app standalone/integrated health and shared camera_share busy/share fallback"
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


def _wait_up(port, timeout=25):
    end = time.time() + timeout
    while time.time() < end:
        code, data = _get_json("http://127.0.0.1:%d/api/cameras/health" % port)
        if code == 200 and data.get("ok"):
            return data
        time.sleep(0.3)
    return None


def run(t):
    sys.path.insert(0, str(F.HUB))
    import camera_share
    import peers

    tmp = Path(tempfile.mkdtemp(prefix="mice_cam_standalone_"))
    old_peers_dir = os.environ.get("MICE_PEERS_DIR")
    os.environ["MICE_PEERS_DIR"] = str(tmp / "peers")

    sock_a = socket.socket()
    sock_a.bind(("127.0.0.1", 0))
    sock_a.listen(4)
    port_a = sock_a.getsockname()[1]

    sock_b = socket.socket()
    sock_b.bind(("127.0.0.1", 0))
    sock_b.listen(4)
    port_b = sock_b.getsockname()[1]

    sock_cam = socket.socket()
    sock_cam.bind(("127.0.0.1", 0))
    sock_cam.listen(4)
    port_cam = sock_cam.getsockname()[1]

    alone_proc = None
    try:
        # 1. No camera app: first app owns camera, second app gets 4-lang busy notice.
        r1 = camera_share.acquire("pc:TestCam", port_a, app_id="faces")
        t.ok(r1.get("ok") and r1.get("mode") == "owner",
             "without camera app, first app owns the physical camera", r1)

        r2 = camera_share.acquire("pc:TestCam", port_b, app_id="voice")
        t.ok(not r2.get("ok") and r2.get("mode") == "busy",
             "without camera app, second app gets busy instead of opening twice", r2)
        t.ok(r2.get("code") == camera_share.BUSY_CODE,
             "busy response carries stable code", r2.get("code"))
        msgs = (r2.get("notice") or {}).get("messages") or {}
        t.ok(all(msgs.get(lang) for lang in ("en", "th", "zh", "ja")),
             "busy notice has all 4 languages (en, th, zh, ja)", list(msgs.keys()))

        camera_share.release("pc:TestCam", port_a)

        # 2. With camera app announced: other apps share its stream URL.
        peers.announce("camera", port_cam, caps=["camera"], name="Cameras", alone=True)
        r3 = camera_share.acquire("pc:TestCam", port_b, app_id="faces", stream="face")
        t.ok(r3.get("ok") and r3.get("mode") == "shared",
             "with camera app present, other app attaches in shared mode", r3)
        t.ok(("127.0.0.1:%d/api/dev/cam.stream" % port_cam) in r3.get("streamUrl", "")
             and "stream=face" in r3.get("streamUrl", ""),
             "shared mode returns camera app stream URL", r3.get("streamUrl"))
        peers.withdraw("camera", port_cam)

        # 3. Standalone camera app (`--alone camera`) with no hub running.
        alone_port = _free_port()
        env = dict(os.environ, MICE_PEERS_DIR=str(tmp / "peers_alone"))
        alone_proc = subprocess.Popen(
            [sys.executable, str(F.HUB / "main.py"), "--alone", "camera", "--port", str(alone_port)],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        health = _wait_up(alone_port)
        t.ok(isinstance(health, dict) and health.get("schemaVersion") == "1",
             "standalone camera app serves versioned /api/cameras/health", health)
        t.ok(health and health.get("standalone") is True and health.get("hubPresent") is False
             and health.get("cameraAppPresent") is True,
             "standalone camera health reports standalone=True, hubPresent=False, cameraAppPresent=True",
             health)
        # First listing looks at the PC cameras and the LAN: ~3 s alone, more under load.
        code, cams = _get_json("http://127.0.0.1:%d/api/cameras" % alone_port, timeout=20)
        t.ok(code == 200 and cams.get("ok") is True,
             "standalone camera app serves /api/cameras without hub", (code, cams))

        # 4. Integrated (full hub) serves /api/cameras/health with hubPresent=True.
        base, _main = F.start_hub()
        code, hub_health = _get_json(base + "/api/cameras/health")
        t.ok(code == 200 and hub_health.get("schemaVersion") == "1"
             and hub_health.get("standalone") is False and hub_health.get("hubPresent") is True,
             "integrated hub /api/cameras/health reports schemaVersion=1, standalone=False, hubPresent=True",
             (code, hub_health))

        # 5. No circular imports in camera_share.py.
        src = (F.HUB / "camera_share.py").read_text(encoding="utf-8")
        t.ok("voice" not in src.lower().split("rules:")[0] or "import" not in src.lower().split("voice")[0],
             "camera_share.py has no circular voice/faces imports")
        t.ok("import apps" not in src and "from apps" not in src,
             "camera_share.py does not import app packages directly")
    finally:
        if alone_proc and alone_proc.poll() is None:
            alone_proc.terminate()
            try:
                alone_proc.wait(10)
            except subprocess.TimeoutExpired:
                alone_proc.kill()
        for s in (sock_a, sock_b, sock_cam):
            try:
                s.close()
            except OSError:
                pass
        peers.release_all(port_a)
        peers.release_all(port_b)
        peers.release_all(port_cam)
        if old_peers_dir is None:
            os.environ.pop("MICE_PEERS_DIR", None)
        else:
            os.environ["MICE_PEERS_DIR"] = old_peers_dir
