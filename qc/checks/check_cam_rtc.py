"""A viewer too slow for the normal picture gets it as H.264 video.

User 2027-01-01. The helper (apps/camera/rtc_service.py) reads the hub's MJPEG,
encodes once per camera and answers a WebRTC offer; the hub (cam_rtc.py) says
who may ask. A made stream stands in for the camera: nothing is opened.
"""
import asyncio
import importlib.util
import io
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import qc as F

AREA = "web"
TITLE = "a slow screen can get the live view as video"


def _camera():
    """An MJPEG stream shaped like the hub's, on a free port."""
    from PIL import Image, ImageDraw
    jpegs = []
    for k in range(8):
        img = Image.new("RGB", (640, 360), (40, 60, 90))
        ImageDraw.Draw(img).rectangle((k * 60, 100, k * 60 + 120, 260), fill=(220, 180, 40))
        buf = io.BytesIO()
        img.save(buf, "JPEG")
        jpegs.append(buf.getvalue())
    state = {"open": 0, "on": True}

    class Web(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            state["open"] += 1
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=MICE")
            self.end_headers()
            k = 0
            try:
                while state["on"]:
                    j = jpegs[k % len(jpegs)]
                    self.wfile.write(b"\r\n--MICE\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(j)).encode() + b"\r\n\r\n" + j)
                    k += 1
                    time.sleep(0.04)
            except OSError:
                pass
            state["open"] -= 1

    server = ThreadingHTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, state


def _until(what, seconds=8):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(0.05)
    return False


class _Handler:
    """What the hub's route sees of one request."""

    def __init__(self, body=b'{"sdp": ""}', ctype="application/json", own=True, client="192.168.1.9"):
        self.headers = {"Content-Type": ctype, "Content-Length": str(len(body))}
        self.client_address, self.own, self.code, self.sent = (client, 1), own, None, None
        self.payload, self.close_connection = body, False
        self.server = type("S", (), {"server_address": ("0.0.0.0", 1)})()

    def origin_is_hub(self):
        return self.own

    def drain(self):
        pass

    def body(self):
        return self.payload

    def send_json(self, obj, code=200):
        self.code, self.sent = code, obj

    def send_bytes(self, data, _mime, code=200):
        self.code, self.sent = code, json.loads(data)


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "camera"))
    sys.path.insert(0, str(F.CODE / "main_python"))
    import cam_rtc
    import cam_stream
    page = (F.CODE / "apps" / "camera" / "rtc.js").read_text(encoding="utf-8")
    # a stream's currentTime runs on after the sender dies (seen in Chrome 2027-01-02)
    t.ok("framesDecoded" in page and "currentTime" not in page.split("function look")[1].replace("currentTime runs", ""),
         "a dead video is noticed by the decoded frames, so the pictures come back", "stall test in rtc.js")

    class _Hub:
        class cam_stream:
            locked = False

            @classmethod
            def refused(cls, handler, dev):
                if cls.locked:
                    handler.send_json({"need_login": True}, code=401)
                return cls.locked

        @staticmethod
        def is_self(ip):
            return ip == "127.0.0.1"

        @staticmethod
        def lan_ips():
            return ["192.168.1.2"]

    bridge = cam_rtc.Bridge()
    bridge.hub = _Hub
    bridge.url = lambda: ("http://127.0.0.1:1", "")      # nobody listens there
    bridge.start = lambda port: False

    def asked(handler, method="POST", dev="pc:x"):
        bridge.offer(handler, method, {"dev": [dev]})
        return handler.code

    t.eq(asked(_Handler(), "GET"), 400, "video is asked for with a POST")
    t.eq(asked(_Handler(ctype="text/plain")), 400, "and with JSON")
    t.eq(asked(_Handler(body=b"x" * (cam_rtc.BODY_MAX + 1))), 400, "a huge offer is not read")
    t.eq(asked(_Handler(own=False)), 403, "another website's page may not ask")
    t.eq(asked(_Handler(), dev="hub:10.0.0.5/pc:"), 501, "another PC's camera is not sent as video")
    _Hub.cam_stream.locked = True
    t.eq(asked(_Handler(), dev="web:abc"), 401, "the camera's login rule holds for video too")
    _Hub.cam_stream.locked = False
    t.eq(asked(_Handler()), 503, "no helper: the page is told, and keeps the normal picture")

    cam_stream.VIEWS["abcdefgh12345678"] = type("Fit", (), {"step": 2})()
    t.eq(cam_stream.fit_step("abcdefgh12345678"), 2, "a page can ask how small its picture is")
    del cam_stream.VIEWS["abcdefgh12345678"]
    t.eq(cam_stream.fit_step("unknown"), 0, "an unknown view is not slow")

    page = (F.CODE / "apps" / "camera" / "index.html").read_text(encoding="utf-8")
    watch = (F.CODE / "apps" / "camera" / "watch.html").read_text(encoding="utf-8")
    t.ok("rtc.js" in page and "rtc.js" in watch, "both camera views load the switch to video", "missing")

    if not all(importlib.util.find_spec(m) for m in ("aiortc", "av")):
        t.ok(True, "the video helper itself was not run: aiortc is not installed here")
        return
    import av
    from aiortc import RTCConfiguration, RTCPeerConnection, RTCSessionDescription
    import rtc_service

    t.eq(rtc_service.fitted(1920, 1080, 1280), (1280, 720), "never wider than the setting")
    t.eq(rtc_service.fitted(641, 361, 1280), (640, 360), "both sides even")
    sdp = ("v=0\r\na=candidate:1 1 udp 1 192.168.1.9 5000 typ host\r\n"
           "a=candidate:2 1 udp 1 8.8.8.8 53 typ host\r\na=candidate:3 1 udp 1 x.local 5 typ host\r\n")
    kept = rtc_service.only_address(sdp, ["192.168.1.9"])
    t.ok("192.168.1.9" in kept and "x.local" in kept and "8.8.8.8" not in kept,
         "an offer cannot point this PC at another address", kept)

    server, camera = _camera()
    cfg = dict(rtc_service.SETTINGS, maxViewersPerAddress=2)
    service = rtc_service.Service(cfg, "http://127.0.0.1:%d" % server.server_address[1])
    from aioice import ice
    mine = ["127.0.0.1"] + ice.get_host_addresses(use_ipv4=True, use_ipv6=False)

    async def viewer():
        pc = RTCPeerConnection(RTCConfiguration(iceServers=[]))
        got = []
        first = asyncio.Event()

        @pc.on("track")
        def track(tr):
            async def read():
                try:
                    while True:
                        got.append(await tr.recv())
                        first.set()
                except Exception:
                    pass
            asyncio.ensure_future(read())
        pc.addTransceiver("video", direction="recvonly")
        await pc.setLocalDescription(await pc.createOffer())
        offer = pc.localDescription.sdp
        answer = await asyncio.get_running_loop().run_in_executor(
            None, lambda: service.call(service.answer("pc:x", "", offer, mine)))
        await pc.setRemoteDescription(RTCSessionDescription(answer[0], "answer"))
        await asyncio.wait_for(first.wait(), 10)
        return pc, got

    async def scene():
        a, frames_a = await viewer()
        b, frames_b = await viewer()
        t.ok(frames_a and frames_a[0].width == 640, "a viewer gets the camera as H.264 video",
             str(frames_a[:1]))
        t.ok(bool(frames_b), "so does a second one", "nothing")
        t.eq((len(service.sources), len(service.peers)), (1, 2), "one camera is encoded once for both")
        third = service.call(service.answer("pc:x", "", "a=rtpmap:96 H264/90000", mine))
        t.eq(third[1] and third[1][0], 429, "one address cannot take every place")
        await a.close()
        await b.close()
        for peer in list(service.peers):
            service.call(service.close(peer))

    try:
        t.eq(service.call(service.answer("pc:x", "", "a=rtpmap:96 VP8/90000", mine))[1][0], 415,
             "a browser with no H.264 is told so")
        asyncio.run(scene())
        t.ok(_until(lambda: not service.sources and not service.peers),
             "the encoder stops when nobody watches", str((service.sources, service.peers)))
        t.ok(_until(lambda: camera["open"] == 0), "and lets the camera stream go", str(camera))

        # runtime GPU encoder failure falls back to libx264 instead of dropping the stream
        real_open = rtc_service.open_encoder
        seen_names = []

        class _BadGpu:
            name, pix_fmt = "h264_qsv", "nv12"

            def encode(self, _frame):
                raise RuntimeError("gpu encode failed")

        def _flaky_open(w, h, br, names=("h264_qsv", "h264_nvenc", "libx264")):
            seen_names.append(tuple(names))
            return _BadGpu() if "h264_qsv" in names else real_open(w, h, br, names)

        rtc_service.open_encoder = _flaky_open
        try:
            async def fallback_scene():
                a, frames_a = await viewer()
                t.ok(bool(frames_a) and ("libx264",) in seen_names,
                     "a GPU encoder failure at run time falls back to CPU", str(seen_names))
                await a.close()
                for peer in list(service.peers):
                    service.call(service.close(peer))
            asyncio.run(fallback_scene())
            _until(lambda: not service.sources and not service.peers)
        finally:
            rtc_service.open_encoder = real_open
    finally:
        camera["on"] = False
        server.shutdown()
        server.server_close()
        service.loop.call_soon_threadsafe(service.loop.stop)
