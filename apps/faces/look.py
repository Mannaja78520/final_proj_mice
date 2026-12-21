"""The rig's own cameras, asked who is standing there (system A13-2).

Brief section 3: an ESP32-CAM board finds people by sending frames to the
face app's POST /api/look, which keeps nothing. The HUB sends, not the board:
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
* an answer that does not say "kept": false STOPS this camera for good -
  their disk filling with frames is what this whole route exists to prevent.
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


def hub_frames(hub, dev, stream=""):
    """next_frame(seen, timeout) over the hub's live view of board `dev`.

    Joined on the first frame asked for, so a board is not kept streaming
    while their app has no look to send it to."""
    relay = cam_relay.CamRelay(urlparse(hub).netloc or "127.0.0.1:8642",
                               stream_path(dev, stream=stream))

    def frames(seen, timeout):
        if not relay.viewers:
            relay.join()
        return relay.next_frame(seen, timeout)
    # Let the board rest again while their app has no look (step()).
    frames.rest = lambda: relay.viewers and relay.leave()
    frames.path = relay.path
    return frames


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
        self.status = {"camera": camera, "state": "starting", "why": "",
                       "sent": 0, "at": ""}

    def _say(self, state, why=""):
        self.status.update(state=state, why=why,
                           at=datetime.now().isoformat(timespec="seconds"))

    def step(self, seen):
        """-> (seen, seconds to wait before the next round)."""
        if self.stopped:
            return seen, self.idle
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
            self._say("no picture", "camera %s sent nothing through the hub" % self.camera)
            return seen, 1.0
        token, why = self.state.token_now()
        if not token:
            self._say("no login", why)
            return seq, 5.0
        began = time.time()
        got, faces, detail = friend_api.look(entry, token, jpeg, self.camera)
        self.status["sent"] += 1
        if got != "busy":
            # Any other answer ends a busy run. Only the refusals reset it
            # once, so busy spells piled up across good looks: an odd 429 an
            # hour later waited 5 s and said "busy" (2026-10-19).
            self.busy = 0
        if got == "ok":
            self.state.sighting(self.camera, faces, "look")
            self._say("looking", "%d face(s), %s" % (len(faces), detail))
            return seq, max(0.0, self.gap - (time.time() - began))
        if got == "kept":
            self.stopped = True
            getattr(self.frames, "rest", lambda: None)()
            self._say("stopped", "the face app did not promise to keep nothing, so "
                                 "this camera sends no more pictures until the watcher restarts")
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


def sync(state, hub, every=10.0, ask=None, stream=""):
    """Follow the Cameras page (user 2026-11-23): a camera switched on there for
    face recognition starts being looked at within `every` seconds, and one
    switched off is let go - no restart of this watcher. Cameras named in
    config/faces.json look.cameras stay as they are. `ask(hub)` -> [{name, dev}]
    is the hub's GET /api/cameras?face=1 (a check swaps it)."""
    import json
    import urllib.request

    def from_hub(h):
        with urllib.request.urlopen(h.rstrip("/") + "/api/cameras?face=1", timeout=5) as r:
            return [{"name": c["name"], "dev": c["dev"]}
                    for c in json.loads(r.read().decode()).get("cameras") or []]

    mine = {}                                  # dev -> Looker started here
    fixed = {c.get("dev") for c in state.look.get("cameras") or []}
    use_stream = stream or getattr(state, "face_stream", "")

    def once():
        try:
            want = {c["dev"]: c for c in (ask or from_hub)(hub) if c.get("dev") and c.get("name")}
        except Exception:                                    # noqa: BLE001
            return                              # the hub is away: keep what runs
        for dev, c in want.items():
            if dev not in mine and dev not in fixed:
                mine[dev] = Looker(state, c["name"], hub_frames(hub, dev, stream=use_stream),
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
