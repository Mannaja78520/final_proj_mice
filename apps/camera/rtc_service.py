"""Live camera as H.264 video (WebRTC) for a viewer too slow for MJPEG (user 2027-01-01).

A helper process, as Voice has one: the libraries (aiortc, av) stay out of
MiceHub.exe. It reads the Hub's own MJPEG stream of a camera, encodes it once
per camera however many people watch, and listens on this PC only; the Hub
checks who may watch and forwards the offer to it. Settings:
config/camera_rtc.json. Started by the Hub, stops with it.
"""
import asyncio
import fractions
import ipaddress
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import av
from aiortc import (MediaStreamTrack, RTCConfiguration, RTCPeerConnection,
                    RTCRtpSender, RTCSessionDescription)

ROOT = Path(__file__).resolve().parents[2]
TICKS = fractions.Fraction(1, 90000)
SETTINGS = {"port": 8771, "maxWidth": 1280, "bitrate": 2_000_000, "maxCameras": 2,
            "maxViewers": 16, "maxViewersPerAddress": 4, "connectSeconds": 10,
            "lossPercent": 10}


def settings():
    got = dict(SETTINGS)
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import registry                                     # reads JSON with comments
        got.update(registry.load(ROOT / "config" / "camera_rtc.json"))
    except Exception:                                       # noqa: BLE001 - defaults
        pass
    return got


def open_encoder(width, height, bitrate, names=("h264_qsv", "h264_nvenc", "libx264")):
    """The first H.264 encoder that really encodes here (a listed one may have no device)."""
    last = None
    for name in names:
        try:
            c = av.CodecContext.create(name, "w")
            c.width, c.height, c.bit_rate = width, height, bitrate
            c.pix_fmt = "nv12" if name != "libx264" else "yuv420p"
            c.framerate, c.time_base, c.gop_size, c.max_b_frames = 30, TICKS, 30, 0
            c.profile = "Baseline"
            c.options = {"h264_qsv": {"preset": "veryfast", "async_depth": "1", "forced_idr": "1"},
                         "h264_nvenc": {"preset": "p1", "tune": "ull", "forced-idr": "1"},
                         "libx264": {"preset": "ultrafast", "tune": "zerolatency"}}[name]
            c.open()
            return c
        except Exception as e:                              # noqa: BLE001 - try the next one
            last = e
    raise RuntimeError("no H.264 encoder works here (%s)" % last)


def fitted(width, height, max_width):
    """The size sent: never wider than max_width, both sides even."""
    w = min(width, max_width)
    return w - w % 2, max(2, int(height * w / width) // 2 * 2)


class Peer:
    def __init__(self, address):
        self.address = address
        self.queue = asyncio.Queue(60)
        self.pc = None
        self.closed = False
        self.source = None
        self._watch = None

    def put(self, packet):
        """On the loop thread. A viewer that stopped reading restarts at a key frame."""
        if self.queue.full():
            while not self.queue.empty():
                self.queue.get_nowait()
            self.source.want_key = True
        self.queue.put_nowait(packet)


class Track(MediaStreamTrack):
    kind = "video"

    def __init__(self, peer):
        super().__init__()
        self.peer = peer

    async def recv(self):
        return await self.peer.queue.get()


class Source:
    """One camera: read its MJPEG, decode, encode once, give every peer the packets."""

    def __init__(self, service, key, url):
        self.service, self.key, self.url = service, key, url
        self.peers = set()
        self.want_key = True
        self._key_at = 0.0
        self._jpeg, self._new = None, threading.Condition()
        self.over = False
        for job in (self._read, self._encode):
            threading.Thread(target=job, daemon=True).start()

    def _read(self):
        try:
            with urllib.request.urlopen(self.url, timeout=10) as r:
                while not self.over:
                    line = r.readline()
                    if not line:
                        break
                    if not line.lower().startswith(b"content-length:"):
                        continue
                    n = int(line.split(b":", 1)[1])
                    r.readline()
                    jpeg = r.read(n)
                    with self._new:
                        self._jpeg = jpeg
                        self._new.notify()
        except Exception as e:                              # noqa: BLE001 - camera gone
            print("camera read ended:", e, flush=True)
        self.stop()

    def _decoder(self, name):
        d = av.CodecContext.create(name, "r")
        if name == "mjpeg_qsv":
            d.options = {"async_depth": "1"}
        return d

    def _encode(self):
        cfg = self.service.cfg
        decoder_name, decoder, encoder, shape = "mjpeg_qsv", None, None, None
        start, last = time.monotonic(), -1
        while not self.over:
            with self._new:
                if self._jpeg is None:
                    self._new.wait(0.5)
                jpeg, self._jpeg = self._jpeg, None
            if jpeg is None:
                continue
            try:
                try:
                    decoder = decoder or self._decoder(decoder_name)
                    frames = decoder.decode(av.Packet(jpeg))
                except Exception:                           # noqa: BLE001 - no GPU decoder
                    if decoder_name == "mjpeg":
                        raise
                    decoder_name, decoder = "mjpeg", None
                    continue
                for frame in frames:
                    size = fitted(frame.width, frame.height, int(cfg["maxWidth"]))
                    if size != shape:
                        shape, encoder = size, open_encoder(*size, int(cfg["bitrate"]))
                        print("camera", self.key, encoder.name, "%dx%d" % size, flush=True)
                        self.want_key, self._key_at = True, 0.0
                    now = time.monotonic()
                    key = self.want_key and (not self._key_at or now - self._key_at >= 1.0)
                    last = max(last + 1, int((now - start) * 90000))
                    try:
                        out = frame.reformat(width=size[0], height=size[1], format=encoder.pix_fmt)
                        out.pts, out.time_base = last, TICKS
                        out.pict_type = (av.video.frame.PictureType.I if key
                                         else av.video.frame.PictureType.NONE)
                        packets = encoder.encode(out)
                    except Exception:                       # noqa: BLE001 - runtime GPU encoder fallback
                        if encoder.name == "libx264":
                            raise
                        encoder = open_encoder(*size, int(cfg["bitrate"]), ("libx264",))
                        print("camera", self.key, "fallback libx264", "%dx%d" % size, flush=True)
                        key = True
                        out = frame.reformat(width=size[0], height=size[1], format=encoder.pix_fmt)
                        out.pts, out.time_base, out.pict_type = last, TICKS, av.video.frame.PictureType.I
                        packets = encoder.encode(out)
                    if key:
                        self.want_key, self._key_at = False, now
                    for packet in packets:
                        packet.time_base = TICKS
                        for peer in list(self.peers):
                            self.service.loop.call_soon_threadsafe(peer.put, packet)
            except Exception as e:                          # noqa: BLE001 - this camera only
                print("encode ended:", repr(e), flush=True)
                break
        self.stop()

    def stop(self):
        if not self.over:
            self.over = True
            self.service.loop.call_soon_threadsafe(self.service.drop_source, self)


def only_address(sdp, addresses):
    """Drop offer candidates that are not the caller's own addresses or an mDNS name,
    so an offer cannot make this PC send packets to someone else."""
    keep = []
    for line in sdp.splitlines():
        if line.startswith("a=candidate:"):
            parts = line.split()
            host = parts[4] if len(parts) > 4 else ""
            if not (host.endswith(".local") or host in addresses):
                continue
        keep.append(line)
    return "\r\n".join(keep) + "\r\n"


class Service:
    def __init__(self, cfg, hub):
        self.cfg, self.hub = cfg, hub
        self.sources, self.peers = {}, set()     # touched on the loop thread only
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    def call(self, coroutine, wait=15):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(wait)

    async def answer(self, dev, stream, sdp, addresses):
        """addresses: the caller first, then others it may name.
        -> (answer sdp, None) or (None, (http code, why))."""
        address = addresses[0]
        if len(self.peers) >= int(self.cfg["maxViewers"]) or sum(
                p.address == address for p in self.peers) >= int(self.cfg["maxViewersPerAddress"]):
            return None, (429, "too many video viewers")
        key = (dev, stream)
        if key not in self.sources and len(self.sources) >= int(self.cfg["maxCameras"]):
            return None, (429, "too many cameras sent as video at once")
        if not re.search(r"a=rtpmap:\d+ H264/", sdp, re.I):
            return None, (415, "this browser has no H.264 video")
        peer = Peer(address)
        self.peers.add(peer)                     # counted before the first wait
        try:
            pc = peer.pc = RTCPeerConnection(RTCConfiguration(iceServers=[]))
            sender = pc.addTrack(Track(peer))

            def want_key():
                if peer.source:
                    peer.source.want_key = True
            # aiortc cannot ask a ready-made packet for a key frame: take the request here.
            sender._send_keyframe = want_key
            pc.getTransceivers()[0].setCodecPreferences(
                [c for c in RTCRtpSender.getCapabilities("video").codecs
                 if c.mimeType in ("video/H264", "video/rtx")])

            @pc.on("connectionstatechange")
            async def changed():
                if pc.connectionState in ("failed", "closed"):
                    await self.close(peer)

            await pc.setRemoteDescription(RTCSessionDescription(only_address(sdp, addresses), "offer"))
            await pc.setLocalDescription(await pc.createAnswer())
        except Exception as e:                   # noqa: BLE001 - a bad offer
            await self.close(peer)
            return None, (400, "the video offer could not be read (%s)" % type(e).__name__)
        source = self.sources.get(key)
        if source is None:
            q = {"dev": dev, "who": "video"}
            if stream:
                q["stream"] = stream
            source = self.sources[key] = Source(
                self, key, self.hub + "/api/dev/cam.stream?" + urllib.parse.urlencode(q))
        peer.source = source
        source.peers.add(peer)
        source.want_key = True
        peer._watch = self.loop.create_task(self.watch(peer, sender))
        return pc.localDescription.sdp, None

    async def watch(self, peer, sender):
        """Close a viewer that never connects, or loses too much to keep a picture."""
        waited, bad = 0.0, 0
        while not peer.closed:
            await asyncio.sleep(2)
            waited += 2
            if peer.pc.connectionState != "connected":
                if waited >= float(self.cfg["connectSeconds"]):
                    await self.close(peer)
                continue
            lost = max([getattr(s, "fractionLost", 0) or 0
                        for s in (await sender.getStats()).values()
                        if s.type == "remote-inbound-rtp"], default=0)
            bad = bad + 1 if lost * 100 / 256 > float(self.cfg["lossPercent"]) else 0
            if bad >= 3:
                await self.close(peer)

    async def close(self, peer):
        if peer.closed:
            return
        peer.closed = True
        self.peers.discard(peer)
        source = peer.source
        if source:
            source.peers.discard(peer)
            if not source.peers:
                source.stop()
        if peer._watch and peer._watch is not asyncio.current_task():
            peer._watch.cancel()
        if peer.pc:
            await peer.pc.close()

    def drop_source(self, source):
        if self.sources.get(source.key) is source:
            del self.sources[source.key]
        for peer in list(source.peers):
            self.loop.create_task(self.close(peer))


def handler(service):
    class Web(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send_json(self, data, code=200):
            body = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/alive":
                return self.send_json({"ok": True, "viewers": len(service.peers),
                                       "cameras": len(service.sources)})
            self.send_json({"ok": False}, 404)

        def do_POST(self):
            u = urllib.parse.urlsplit(self.path)
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            length = int(self.headers.get("Content-Length") or 0)
            if u.path != "/offer" or not 0 < length <= 30000:
                return self.send_json({"ok": False}, 400)
            try:
                sdp = json.loads(self.rfile.read(length))["sdp"]
                addresses = [str(ipaddress.ip_address(a)) for a in q["address"].split(",")]
                got, error = service.call(service.answer(q["dev"], q.get("stream", ""), sdp, addresses))
            except Exception as e:               # noqa: BLE001 - say it, keep serving
                return self.send_json({"ok": False, "error": "bad video request (%s)" % type(e).__name__}, 400)
            if error:
                return self.send_json({"ok": False, "error": error[1]}, error[0])
            self.send_json({"ok": True, "sdp": got})
    return Web


def main():
    cfg = settings()
    hub = "http://127.0.0.1:%d" % int(os.environ.get("MICE_HUB_PORT") or 80)
    service = Service(cfg, hub)
    server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("MICE_CAM_RTC_PORT") or cfg["port"])),
                                 handler(service))
    print("camera video helper on %d, hub %s" % (server.server_address[1], hub), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
