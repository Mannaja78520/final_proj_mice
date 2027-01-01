"""The rig's own cameras, asked who is standing there (system A13-2).

Brief section 3: an ESP32-CAM board finds people by sending frames to the
face app's POST /api/look, which keeps no picture. The HUB sends, not the board:
their server listens on this PC only, the board takes one stream and four
connections, and the hub already holds that one stream (cam_relay.py). So
this reads the hub's relay of the board and passes the newest frame on.

Nong never turns toward anybody (user 2026-10-09): what a look finds only
tells the watcher who stands in front of which camera. Greeting goes through
the same rules and the same speaking queue as everything else.

THE RULES THE BRIEF SET, each held here:
* one request per camera at a time, at most `perSecond` - the next frame is
  taken only after the answer;
* 429 drops the frame, 503 waits for their model, 401 logs in again;
  a 429 that keeps coming backs off (their model was busy for over a
  minute on the PC, 2026-10-15 - asking 4 times a second only added load);
* every frame says keep=false, unless an admin switched pictures on for this
  camera (Faces page). With the switch off, an answer that does not say
  "kept": false STOPS this camera for good - their disk filling with frames
  is what this whole route exists to prevent.
Until their /openapi.json lists /api/look, nothing is sent at all.
"""
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "camera"))
sys.path.insert(0, str(HERE.parent.parent / "main_python"))
import friend_api                                        # noqa: E402
import cam_relay                                         # noqa: E402
import camera_share                                      # noqa: E402
import peers                                             # noqa: E402


def face_stream_name(cfg):
    """Opt-in face stream name from config/faces.json pcCamera.faceStream (default off)."""
    fs = ((cfg or {}).get("pcCamera") or {}).get("faceStream") or {}
    if not fs.get("enabled"):
        return ""
    return str(fs.get("streamName") or "face")


def stream_path(dev, stream=""):
    """Hub cam.stream path for `dev`; opts into `stream` for PC cameras only."""
    path = "/api/dev/cam.stream?dev=" + quote(dev, safe=":")
    if stream and str(dev).startswith("pc:"):
        path += "&stream=" + quote(str(stream), safe="")
    return path


def watcher_path(path):
    """Name this reader, so the Cameras page lists it as face recognition."""
    return path + ("&" if "?" in path else "?") + "who=faces"


def hub_frames(hub, dev, stream=""):
    """next_frame(seen, timeout) over the hub's live view of board `dev`.

    Joined on the first frame asked for, so a board is not kept streaming
    while their app has no look to send it to."""
    relay = cam_relay.CamRelay(urlparse(hub).netloc or "127.0.0.1:8642",
                               watcher_path(stream_path(dev, stream=stream)))

    def frames(seen, timeout):
        if not relay.viewers:
            relay.join()
        return relay.next_frame(seen, timeout)
    # Let the board rest again while their app has no look (step()).
    frames.rest = lambda: relay.viewers and relay.leave()
    frames.path = stream_path(dev, stream=stream)  # which view; the tag only goes on the wire
    return frames


class CameraFrameSource:
    """Standalone/integrated camera source backed by main_python/camera_share.py.

    - With the Camera app (or Hub) running, reads its shared /api/dev/cam.stream.
    - Without the Camera app, claims the physical camera as first owner.
    - If another app already holds the physical camera, returns a structured
      4-language busy notice instead of opening the webcam twice.
    """

    def __init__(self, dev, port, fallback_hub="", stream="", pc_cfg=None,
                 owner_factory=None):
        self.dev = str(dev)
        self.port = int(port or 0)
        self.fallback_hub = str(fallback_hub or "")
        self.stream = str(stream or "")
        self.pc_cfg = pc_cfg or {}
        self._owner_factory = owner_factory
        self._mode = ""
        self._stream_url = ""
        self._inner = None
        self._pc_relay = None
        self.last_acquire = None
        self.busy_notice = None
        self.path = stream_path(self.dev, stream=self.stream)

    def _release_inner(self):
        if self._inner is not None:
            getattr(self._inner, "rest", lambda: None)()
            self._inner = None
        if self._pc_relay is not None:
            try:
                if self._pc_relay.viewers:
                    self._pc_relay.leave()
            except Exception:                            # noqa: BLE001
                pass
            self._pc_relay = None
        if self._mode == "owner" and self.port:
            camera_share.release(self.dev, self.port)
        self._mode = ""
        self._stream_url = ""

    def _attach(self):
        got = camera_share.acquire(self.dev, self.port, app_id="faces",
                                   stream=self.stream)
        self.last_acquire = got
        mode = got.get("mode") or ""
        if mode == "busy":
            self._release_inner()
            self._mode = "busy"
            self.busy_notice = got.get("notice") or camera_share.busy_notice()
            return False
        self.busy_notice = None
        if mode == "shared" and got.get("streamUrl"):
            url = got["streamUrl"]
            if self._mode != "shared" or self._stream_url != url or self._inner is None:
                self._release_inner()
                parsed = urlparse(url)
                path = parsed.path + (("?" + parsed.query) if parsed.query else "")
                relay = cam_relay.CamRelay(parsed.netloc or "127.0.0.1:8642",
                                           watcher_path(path))

                def _shared(seen, timeout):
                    if not relay.viewers:
                        relay.join()
                    return relay.next_frame(seen, timeout)

                _shared.rest = lambda: relay.viewers and relay.leave()
                self._inner = _shared
                self._mode = "shared"
                self._stream_url = url
                self.path = path
            return True
        if mode == "owner":
            if self._mode != "owner" or (self._inner is None and self._pc_relay is None):
                self._release_inner()
                self._mode = "owner"
                if self._owner_factory is not None:
                    self._inner = self._owner_factory(self.dev, self.stream)
                elif self.dev.startswith("pc:"):
                    self._pc_relay = cam_relay.pc_relay(
                        self.pc_cfg, self.dev[3:], stream=self.stream)
                elif self.fallback_hub:
                    self._inner = hub_frames(self.fallback_hub, self.dev,
                                             stream=self.stream)
            return self._inner is not None or self._pc_relay is not None
        return False

    def __call__(self, seen, timeout):
        if self._mode in ("", "busy") or (self._inner is None and self._pc_relay is None):
            if not self._attach():
                return seen, None
        if self._pc_relay is not None:
            if not self._pc_relay.viewers:
                self._pc_relay.join()
            return self._pc_relay.next_frame(seen, timeout)
        if self._inner is not None:
            return self._inner(seen, timeout)
        return seen, None

    def rest(self):
        self._release_inner()
        self.busy_notice = None


class Looker:
    """One camera. step() is one round, so a check can drive it frame by frame."""

    def __init__(self, state, camera, frames, per_second=4.0, idle=30.0):
        self.state = state
        self.camera = camera
        self.frames = frames
        self.gap = 1.0 / max(0.1, float(per_second or 4))
        self.idle = idle
        self.stopped = False
        self.gone = False                     # taken off the list: the thread ends
        self.busy = 0                         # 429s in a row
        self.last = (None, 0.0)               # newest frame their look answered
        self.status = {"camera": camera, "state": "starting", "why": "",
                       "sent": 0, "at": ""}

    def _say(self, state, why=""):
        self.status.update(state=state, why=why,
                           at=datetime.now().isoformat(timespec="seconds"))

    def step(self, seen):
        """-> (seen, seconds to wait before the next round)."""
        keep = self.camera in getattr(self.state, "kept_cameras", list)()
        if self.stopped:
            if not keep:
                return seen, self.idle
            self.stopped = False          # an admin has now allowed pictures
        entry = self.state.entry()
        ok, why = friend_api.offers(entry, "look")
        if not ok:
            # Today's behaviour, unchanged: nothing is sent anywhere.
            getattr(self.frames, "rest", lambda: None)()
            self._say("waiting" if ok is False else "off",
                      why if ok is None else "the face app has no look yet (%s)" % why)
            return seen, self.idle
        seq, jpeg = self.frames(seen, 5.0)
        if jpeg is None:
            busy = getattr(self.frames, "busy_notice", None)
            if busy:
                self.status["code"] = busy.get("code") or camera_share.BUSY_CODE
                self.status["notice"] = busy
                self._say("busy", busy.get("message") or camera_share.busy_notice()["message"])
                return seen, 2.0
            self.status.pop("code", None)
            self.status.pop("notice", None)
            self._say("no picture", "camera %s sent nothing through the hub" % self.camera)
            return seen, 1.0
        self.status.pop("code", None)
        self.status.pop("notice", None)
        token, why = self.state.token_now()
        if not token:
            self._say("no login", why)
            return seq, 5.0
        began = time.time()
        # Asked again: waiting for the frame and the login takes seconds, and the
        # switch may have been turned off meanwhile.
        keep = self.camera in getattr(self.state, "kept_cameras", list)()
        got, faces, detail = friend_api.look(entry, token, jpeg, self.camera, keep=keep)
        self.status["sent"] += 1
        if got != "busy":
            # Any other answer ends a busy run. Only the refusals reset it
            # once, so busy spells piled up across good looks: an odd 429 an
            # hour later waited 5 s and said "busy" (2026-10-19).
            self.busy = 0
        if got == "ok":
            # Held in memory only, for State.visitors(); never written anywhere.
            self.last = (jpeg, time.time())
            # keep: an admin allowed pictures, so the log may hold this one.
            for ev in self.state.sighting(self.camera, faces, "look",
                                          **({"jpeg": jpeg} if keep else {})) or []:
                self.state.greet(ev)
            self._say("looking", "%d face(s), %s" % (len(faces), detail))
            return seq, max(0.0, self.gap - (time.time() - began))
        if got == "kept":
            self.stopped = True
            getattr(self.frames, "rest", lambda: None)()
            self._say("stopped", "the face app did not promise to keep nothing, so "
                                 "this camera sends no more pictures until it is ticked on the "
                                 "Faces page or the watcher restarts")
            return seq, self.idle
        if got == "login":
            self.state.invalidate_token(token)
            self._say("no login", "the face app refused the login - logging in again")
            return seq, 1.0
        if got == "busy":                     # still on the last one: drop this frame
            self.busy += 1
            if self.busy < 3:
                return seq, self.gap
            self._say("busy", "the face app is busy with other work (%d frames refused)"
                      % self.busy)
            return seq, min(5.0, self.gap * 2 ** (self.busy - 2))
        self._say(got, detail)
        return seq, 2.0 if got in ("loading", "off") else self.gap

    def run(self):
        seen = 0
        while not self.gone:
            try:
                seen, wait = self.step(seen)
            except Exception as e:                       # noqa: BLE001
                self._say("error", "%s: %s" % (type(e).__name__, e))
                wait = 2.0
            time.sleep(wait)
        getattr(self.frames, "rest", lambda: None)()   # let the camera go

    def retire(self):
        self.gone = True

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()
        return self


def sync(state, hub, every=10.0, ask=None, stream="", port=0):
    """Follow the Cameras page (user 2026-11-23): a camera switched on there for
    face recognition starts being looked at within `every` seconds, and one
    switched off is let go - no restart of this watcher. Cameras named in
    config/faces.json look.cameras stay as they are. `ask(hub)` -> [{name, dev,
    first}] is the switched-on part of the hub's GET /api/cameras (a check swaps
    it). `first` marks the PC camera that a fixed "pc:" already opens: looking
    at it again under its own name sends every frame twice."""
    import json
    import urllib.request

    def from_hub(h):
        target = peers.where(h, "camera")
        with urllib.request.urlopen(target.rstrip("/") + "/api/cameras", timeout=5) as r:
            cameras = json.loads(r.read().decode()).get("cameras") or []
        first = next((c["dev"] for c in cameras if str(c.get("dev")).startswith("pc:")), "")
        return [{"name": c["name"], "dev": c["dev"], "first": c["dev"] == first}
                for c in cameras if c.get("face")]

    mine = {}                                  # dev -> Looker started here
    fixed = {c.get("dev") for c in state.look.get("cameras") or []}
    use_stream = stream or getattr(state, "face_stream", "")
    use_port = int(port or getattr(state, "port", 0) or 0)

    def once():
        try:
            want = {c["dev"]: c for c in (ask or from_hub)(hub) if c.get("dev") and c.get("name")}
        except Exception:                                    # noqa: BLE001
            return                              # the hub is away: keep what runs
        if "pc:" in fixed:
            want = {dev: c for dev, c in want.items() if not c.get("first")}
        target = peers.where(hub, "camera") if ask is None else hub
        for dev, c in want.items():
            if dev not in mine and dev not in fixed:
                src = (CameraFrameSource(dev, use_port, fallback_hub=target, stream=use_stream)
                       if use_port else hub_frames(target, dev, stream=use_stream))
                mine[dev] = Looker(state, c["name"], src,
                                   per_second=state.look.get("perSecond") or 4).start()
                state.lookers.append(mine[dev])
        for dev in [d for d in mine if d not in want]:
            lk = mine.pop(dev)
            lk.retire()
            if lk in state.lookers:
                state.lookers.remove(lk)

    def loop():
        while True:
            once()
            time.sleep(every)
    threading.Thread(target=loop, daemon=True).start()
    return once
