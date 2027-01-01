"""Timings and errors are recorded per app, without anybody's words, and problems are found (user 2027-01-01)."""
import json
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "speed and errors are recorded, private words are not, slow and failing work is found"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    sys.path.insert(0, str(F.CODE / "tools"))
    import timelog
    import timings
    tmp = Path(tempfile.mkdtemp(prefix="qc_time_"))

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(500 if "bad" in self.path else 200)
            self.send_header("Content-Length", "0")
            self.end_headers()

    class Work:
        def listen(self):
            raise ValueError("what a person said")

    try:
        with patch.dict("os.environ", {"MICE_TIMINGS_DIR": str(tmp)}), patch.dict(timelog._state, {"app": "qc"}):
            srv = ThreadingHTTPServer(("127.0.0.1", 0), timelog.timed_server(H))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            base = "http://127.0.0.1:%d" % srv.server_address[1]
            urllib.request.urlopen(base + "/api/ask/Somchai?q=secret").read()
            urllib.request.urlopen(base + "/api/state").read()
            for _ in range(2):
                try:
                    urllib.request.urlopen(base + "/api/bad")
                except urllib.error.HTTPError:
                    pass
            srv.shutdown()
            srv.server_close()
            timelog.timed(Work, "listen", "speech to text")
            try:
                Work().listen()
            except ValueError:
                pass
        text = "".join(f.read_text(encoding="utf-8") for f in tmp.glob("*.jsonl"))
        t.ok("Somchai" not in text and "secret" not in text and "person said" not in text, "no words are kept", text)
        t.contains(text, "GET /api/ask/*", "the route is kept, its last part cut out")
        t.ok("/api/state" not in text, "a quick poll is not written", text)
        t.contains(text, "ValueError check_timings.py:", "an error keeps type and place")
        bad = [g["what"] for g in timings.problems(timings.summary(timings.rows([tmp], 1)))]
        t.eq(bad, ["GET /api/bad"], "what failed twice is a problem")
        with patch.dict(timelog._state, {"app": None, "dir": tmp / "off"}):
            timelog.record("x")
        t.ok(not (tmp / "off").exists(), "nothing is written by a program that did not ask for it")
        with patch.dict("os.environ", {"MICE_TIMINGS_DIR": str(tmp)}), patch.dict(timelog._state, {"app": "qc"}):
            import route_latency
            lat = route_latency.Latency()
            lat.fail("wifi:10.0.0.9")
            lat.fail("wifi:10.0.0.9")
        text = "".join(f.read_text(encoding="utf-8") for f in tmp.glob("*.jsonl"))
        t.ok(text.count("board link wifi lost") == 1 and "10.0.0.9" not in text, "a lost board link once, no address", text)
        import idle_improve
        with patch.object(timings, "folders", lambda root: [tmp]):
            jobs = idle_improve.from_timings(F.CODE, 1)
        t.eq([j["key"] for j in jobs], ["perf:qc GET /api/bad"], "idle improvement takes what failed")
        t.contains(idle_improve.brief(jobs[0])[0], "GET /api/bad", "and names it in the job")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
