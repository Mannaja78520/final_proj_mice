"""How long things take and what broke, per app, kept on this PC only (user 2027-01-01).

One JSON line per event in .local/timings/<day>.jsonl: app, what, ms, ok. Never a question, an answer,
audio, a face, a name or a query string: `what` is a route with its ids cut out, and an error keeps its
type and the file and line, not its message. `python tools/timings.py` reads it.
"""
import json
import os
import re
import sys
import threading
import time
import traceback
from pathlib import Path

_lock = threading.Lock()
_state = {"dir": None, "app": None}       # app None = not installed: nothing is written
_T0 = time.perf_counter()
MAX_DAY_BYTES = 5_000_000      # shortcut: a full day stops recording; rotate by hour if that ever hides a fault
# asked again and again by open pages: only a slow or failed one says anything
QUIET_MS = 200
PLAIN = re.compile(r"[a-z_.\-]{0,24}")   # anything else can be an id or somebody's words
POLLS = re.compile(r"/(state|status|ping|version|events|frame|snapshot|stream)\b")


def root():
    base = os.environ.get("MICE_TIMINGS_DIR")
    if base:
        return Path(base)
    here = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
    return here / ".local" / "timings"


def route(path):
    """'/api/dev/192.168.1.5/x?q=secret' -> '/api/dev/*': three parts, plain small words only."""
    parts = path.split("?", 1)[0].split("#", 1)[0].split("/")[:4]
    return "/".join(p if PLAIN.fullmatch(p) else "*" for p in parts) or "/"


def record(what, ms=None, ok=True, error=None, app=None):
    """Never raises: a full disk must not stop the app being measured."""
    if not (app or _state["app"]) or os.environ.get("MICE_TIMINGS_DIR") == "off":
        return
    try:
        row = {"t": time.strftime("%H:%M:%S"), "app": app or _state["app"], "what": what, "ok": bool(ok)}
        if ms is not None:
            row["ms"] = round(ms, 1)
        if error:
            row["error"] = error
        folder = _state["dir"] or root()
        day = folder / (time.strftime("%Y-%m-%d") + ".jsonl")
        with _lock:
            folder.mkdir(parents=True, exist_ok=True)
            if day.exists() and day.stat().st_size > MAX_DAY_BYTES:
                return
            with open(day, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
    except Exception:  # noqa: BLE001
        pass


def where(tb):
    """'ValueError service.py:12': type and place, never the message (it can hold what a person said)."""
    frames = traceback.extract_tb(tb[2]) if tb[2] else []
    at = " %s:%d" % (Path(frames[-1].filename).name, frames[-1].lineno) if frames else ""
    return (tb[0].__name__ if tb[0] else "Error") + at


def install(app, folder=None):
    """Name this program, and write down every error nobody caught."""
    _state["app"] = app
    _state["dir"] = Path(folder) if folder else None
    old, old_thread = sys.excepthook, threading.excepthook

    def crash(kind, value, tb):
        record("crash", ok=False, error=where((kind, value, tb)))
        old(kind, value, tb)

    def thread_crash(a):
        record("thread crash", ok=False, error=where((a.exc_type, a.exc_value, a.exc_traceback)))
        old_thread(a)

    sys.excepthook, threading.excepthook = crash, thread_crash


def started():
    """Call when the app is ready to answer: how long from its first import of this file."""
    record("startup", (time.perf_counter() - _T0) * 1000.0)


def timed(cls, method, what):
    """Time one method of a class, and write down its error."""
    real = getattr(cls, method)

    def run(*a, **k):
        t0, err = time.perf_counter(), None
        try:
            return real(*a, **k)
        except Exception:
            err = where(sys.exc_info())
            raise
        finally:
            record(what, (time.perf_counter() - t0) * 1000.0, err is None, err)

    setattr(cls, method, run)


def timed_server(handler):
    """Time every request of a BaseHTTPRequestHandler class. Waiting for the next request is not counted."""
    parse, one, send = handler.parse_request, handler.handle_one_request, handler.send_response

    def parse_request(self):
        self._t0 = time.perf_counter()
        return parse(self)

    def send_response(self, code, message=None):
        self._code = int(code)
        return send(self, code, message)

    def handle_one_request(self):
        self._t0, self._code = None, None
        try:
            one(self)
        finally:
            if self._t0 is not None and getattr(self, "path", None) and self._code:
                ms, path = (time.perf_counter() - self._t0) * 1000.0, route(self.path)
                ok = self._code < 500
                if not ok or ms >= QUIET_MS or not POLLS.search(path):
                    record("%s %s" % (self.command, path), ms, ok, None if ok else "HTTP %d" % self._code)

    handler.parse_request, handler.send_response, handler.handle_one_request = (
        parse_request, send_response, handle_one_request)
    return handler
