"""Cameras that are another device's browser (send.html posts JPEG frames here).

User 2026-12-25: a notebook left in place opens the hub's page, sends its camera,
and other screens on the LAN watch it. The frames live in memory only. Such a
camera is in the list while it sends; its settings (face recognition) are kept
under "web:<id>" like any other camera's.
"""
import re
import threading
import time

import cam_relay

GONE_AFTER = 10.0               # seconds without a frame: off the list
MAX_FRAME = 1024 * 1024
MAX_SENDERS = 8
_ID = re.compile(r"[a-z0-9]{6,20}")

_senders = {}                   # id -> WebCamRelay
_lock = threading.Lock()


class WebCamRelay(cam_relay.PcCamRelay):
    """The same shared live view as any camera, but frames are pushed in."""

    def __init__(self, sid, name):
        super().__init__("web:" + sid, run=[])
        self.name = name
        self.last = 0.0

    def join(self, who="", detail=""):             # nothing to start: the other device sends
        with self.cond:
            if not self.viewers:
                # a frame from the last few seconds is still "now"
                self.since = max(0, self.seq - 1) if self.alive() else self.seq
            self.viewers += 1
            tok = self._add_viewer_locked(who, detail)
            self.error = ""
            return tok

    def alive(self):
        return time.time() - self.last < GONE_AFTER

    def cooling(self):
        return 0

    def why(self):
        return "that device stopped sending - check its camera page is still open"

    def retry_wait(self):
        return 3.0


def push(sid, name, jpeg):
    """Take one frame. -> why not, or "" when taken."""
    if not _ID.fullmatch(sid or ""):
        return "that sender id is not valid"
    if not (jpeg[:2] == b"\xff\xd8" and jpeg[-2:] == b"\xff\xd9"):
        return "that is not a JPEG picture"
    if len(jpeg) > MAX_FRAME:
        return "that picture is too big"
    name = " ".join((name or "").split())[:40] or "another device"
    with _lock:
        relay = _senders.get(sid)
        if relay is None:
            for old in [k for k, r in _senders.items() if not r.alive() and not r.viewers]:
                del _senders[old]
            if len(_senders) >= MAX_SENDERS:
                return "too many devices are sending a camera already"
            relay = _senders[sid] = WebCamRelay(sid, name)
    relay.name = name
    relay.last = time.time()
    relay._publish(jpeg)
    return ""


def get(dev):
    """The relay of "web:<id>", or None when that device is not sending."""
    with _lock:
        relay = _senders.get(dev[4:])
    return relay if relay and relay.alive() else None


def rows():
    """[(id, name, viewers)] of the devices sending now."""
    with _lock:
        return [(k, r.name, r.viewers) for k, r in sorted(_senders.items()) if r.alive()]
