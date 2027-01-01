"""A slow screen gets a smaller live picture; everyone else keeps the full one.

User 2027-01-01: some receiving devices are slow. A viewer that asks with
fit=auto is sized by how long sending to it takes (cam_stream.Fit).
"""
import io
import threading

import qc as F

AREA = "web"
TITLE = "the live view fits itself to a slow screen"


class _Relay:
    def __init__(self, jpeg, clock=None):
        self.jpeg, self.n, self.clock = jpeg, 0, clock or [0.0]

    def join(self, **_who):
        return 1

    def leave(self, _token=None):
        pass

    def cooling(self):
        return 0

    def next_frame(self, _seen):
        self.n += 1
        self.clock[0] += 0.1                # a new picture is not there at once
        return (self.n, self.jpeg if self.n <= 40 else None)


class _Handler:
    """Takes `pause` seconds to send each picture, like a weak WiFi link."""

    client_address = ("127.0.0.1", 0)

    def __init__(self, cs, pause, clock):
        self.pause, self.clock, self.got = pause, clock, []
        self.wfile = self
        self.connection = self

    def setsockopt(self, *_a):
        raise OSError("this socket refuses")

    def write(self, data):
        self.clock[0] += self.pause
        self.got.append(data.split(b"\r\n\r\n", 1)[1])

    def send_response(self, _code):
        pass

    def send_header(self, *_a):
        pass

    def end_headers(self):
        pass


def run(t):
    import sys
    sys.path.insert(0, str(F.CODE / "apps" / "camera"))
    import cam_sources
    import cam_stream
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (1280, 720), (30, 90, 160)).save(buf, "JPEG")
    full = buf.getvalue()
    width = lambda jpeg: Image.open(io.BytesIO(jpeg)).width

    fit = cam_stream.Fit(now=0.0)
    now = 0.0
    for _ in range(6):                      # every send blocks: down to the smallest
        now += 2.0
        fit.sent(1.8, now=now)
    t.eq(fit.step, len(cam_stream.FIT_SIZES) - 1, "a link that cannot keep up steps down")
    for _ in range(40):                     # the link is fine again
        now += 2.0
        fit.sent(0.01, now=now)
    t.eq(fit.step, 0, "and climbs back to the full picture when it can")

    fit = cam_stream.Fit(now=0.0)
    fit.sent(1.8, now=2.0)
    fit.sent(0.01, now=9.0)                 # tries the bigger size
    fit.sent(1.8, now=11.0)                 # and it does not hold
    t.ok(fit.step == 1 and fit.wait > cam_stream.FIT_UP_WAIT,
         "a bigger size that failed is tried less often", "%s %s" % (fit.step, fit.wait))

    fit = cam_stream.Fit(now=0.0)
    for at, took in ((2.0, 1.8), (9.0, 0.01), (11.0, 1.8), (13.0, 1.8)):
        fit.sent(took, now=at)
    t.ok(fit.wait > cam_stream.FIT_UP_WAIT, "a second drop keeps the longer wait", str(fit.wait))
    fit = cam_stream.Fit(now=0.0)
    for at, took in ((2.0, 1.8), (9.0, 0.01), (100.0, 0.01), (102.0, 1.8)):
        fit.sent(took, now=at)
    t.eq(fit.wait, cam_stream.FIT_UP_WAIT, "a drop long after a climb that held is not held against it")

    relay = _Relay(full)
    t.eq(width(cam_stream.smaller(relay, 1, full, 2)), 640, "the smaller picture is 640 wide")
    t.ok(cam_stream.smaller(relay, 1, full, 2) is cam_stream.smaller(relay, 1, full, 2),
         "one picture is made smaller once, for every viewer who needs it", "made again")
    t.eq(cam_stream.smaller(relay, 2, b"not a picture", 2), b"not a picture",
         "bytes that cannot be resized are passed on as they are")

    other = io.BytesIO()
    Image.new("RGB", (640, 360), (200, 40, 40)).save(other, "JPEG", quality=100)
    got = cam_stream.smaller(_Relay(full), 1, other.getvalue(), 2)
    t.ok(width(got) == 640 and len(got) < len(other.getvalue()),
         "a replaced camera gets its own picture, and a 640 one is compressed harder", str((width(got), len(got))))

    saved = (cam_sources.is_hub_read, cam_sources.relay_for, cam_stream.time)
    clock = [0.0]
    lock = threading.Lock()

    class _Time:
        @staticmethod
        def monotonic():
            return clock[0]

    class _Hub:
        class hub_api_faces:
            pc_camera = staticmethod(dict)

    try:
        cam_sources.is_hub_read = lambda dev: True
        cam_stream.time = _Time
        service = cam_stream.CameraStreamService(_Hub())
        with lock:
            seen = {}
            for name, q, pause in (("plain", {}, 0.5), ("slow", {"fit": ["auto"]}, 0.5),
                                   ("fast", {"fit": ["auto"]}, 0.005)):
                one = _Relay(full, clock)
                cam_sources.relay_for = lambda *_a, _r=one, **_k: (_r, "")
                handler = _Handler(cam_stream, pause, clock)
                service.serve_stream(handler, "pc:x", q)
                seen[name] = [width(j) for j in handler.got]
    finally:
        cam_sources.is_hub_read, cam_sources.relay_for, cam_stream.time = saved

    t.ok(set(seen["plain"]) == {1280}, "without fit=auto a program keeps the original", str(seen["plain"][-3:]))
    t.ok(seen["slow"][0] == 1280 and seen["slow"][-1] < 1280,
         "a slow screen is given a smaller picture", str(seen["slow"][::8]))
    t.ok(set(seen["fast"]) == {1280}, "a screen that keeps up keeps the full picture", str(seen["fast"][-3:]))
