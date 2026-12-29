"""Another device's browser as a camera (user 2026-12-25): frames are pushed to
the hub with a login, watched like any camera, and only a signed-in visitor or
this PC may see them. HTTPS serves the same hub so the browser may open a camera.
"""
import os
import shutil
import socket
import ssl
import sys
import tempfile
import urllib.request
from pathlib import Path

import qc as F

JPEG = b"\xff\xd8" + b"web-frame " * 40 + b"\xff\xd9"
ID = "abc123def456"


def run(t):
    tmp = Path(tempfile.mkdtemp(prefix="mice_camweb_"))
    os.environ["MICE_CAMERAS_DATA"] = str(tmp / "data")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    before = os.environ.get("MICE_HTTPS_PORT")
    try:
        base, main = F.start_hub()        # opens no HTTPS itself (qc.py sets "0")
        os.environ["MICE_HTTPS_PORT"] = str(port)
        push = base + "/api/cameras/push?id=%s&name=Desk" % ID
        F.logout_qc()
        code, _ = F.post(push, JPEG)
        t.ok(code == 401, "sending a camera needs the login", code)
        F.login(base)
        code, text = F.post(push, b"not a picture")
        t.ok(code == 400, "only a JPEG is taken", (code, text))
        code, text = F.post(base + "/api/cameras/push?id=../x&name=a", JPEG)
        t.ok(code == 400, "a bad sender id is refused", (code, text))
        code, text = F.post(push, JPEG)
        t.ok(code == 200, "a frame is taken", (code, text))
        code, text = F.get(base + "/api/cameras")
        t.contains(text, "web:" + ID, "the camera is in the list")
        with urllib.request.urlopen(base + "/api/dev/cam.jpg?dev=web:" + ID, timeout=10) as r:
            t.ok(r.read() == JPEG, "this PC sees the pushed picture")

        import cam_stream
        seen = []

        class Stranger:
            client_address = ("10.9.8.7", 1)

            def logged_in(self):
                return False

            def send_bytes(self, body, code=200, **_k):
                seen.append(code)

        for serve in (cam_stream.serve_jpg, cam_stream.serve_stream):
            serve(Stranger(), "web:" + ID, {})
        t.eq(seen, [401, 401], "a visitor on the network must log in to see it")

        import cam_web
        code, _ = F.post(push, b"\xff\xd8" + b"x" * cam_web.MAX_FRAME + b"\xff\xd9")
        t.ok(code == 413, "a picture over the size limit is refused", code)
        for n in range(cam_web.MAX_SENDERS - 1):
            cam_web.push("other%04d" % n, "x", JPEG)
        t.ok(cam_web.push("onetoomany", "x", JPEG) != "", "only %d devices may send" % cam_web.MAX_SENDERS)
        cam_web._senders[ID].last -= cam_web.GONE_AFTER + 1
        code, text = F.get(base + "/api/cameras")
        t.ok("web:" + ID not in text, "a device that stopped leaves the list")

        import hub_https
        t.eq([hub_https.port_for(*a) for a in (
            (None, None, "", 8642), (None, None, "camera", 9000), (None, "qc", "", 8642),
            (None, None, "voice", 8642), (None, None, "", 9000), ("0", None, "", 8642), ("7", "qc", "", 1))],
            [8443, 8443, 0, 0, 0, 0, 7], "who opens the HTTPS port")
        if not hub_https.find_openssl():
            t.ok(True, "no openssl on this machine: HTTPS not checked")
            return
        why = hub_https.start("127.0.0.1", port, main.Handler, tmp / "https", [], lambda: ["127.0.0.1"]) \
            if not hub_https.sender_url() else ""
        t.ok(not why, "the HTTPS door opens", why)
        url = hub_https.sender_url()
        t.contains(url, "https://", "the page to open is an https address")
        code, text = F.get(base + "/api/cameras/web")
        t.contains(text, url, "the Cameras page is told that address")
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen("https://127.0.0.1:%d/app/camera/send.html" % port,
                                    timeout=10, context=ctx) as r:
            t.contains(r.read().decode("utf-8"), "getUserMedia", "the sender page is served over HTTPS")
    finally:
        os.environ["MICE_HTTPS_PORT"] = before or "0"
        if "cam_web" in sys.modules:
            sys.modules["cam_web"]._senders.clear()
        if "hub_https" in sys.modules:
            sys.modules["hub_https"].stop()
        os.environ.pop("MICE_CAMERAS_DATA", None)
        shutil.rmtree(tmp, ignore_errors=True)
