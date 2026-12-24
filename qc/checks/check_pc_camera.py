"""This PC's webcam is opened once, by the hub, and shared.

User 2026-10-15: *every camera usable by the other apps too*. Windows lets one
program hold a webcam: with the Voice tab holding it, the face app's frames
came back black (PC, real camera). So the hub reads it with ffmpeg
(config/faces.json pcCamera) and every page watches the hub
(/api/dev/cam.stream?dev=pc:), exactly as a camera board is shared.

What this has to prove, against a fake ffmpeg that counts how often it is
started and writes JPEGs cut at odd places:
  * two viewers, ONE reader - a second reader is what Windows would refuse;
  * whole pictures, however the pipe splits them;
  * nobody watching = the reader ends, so another app can have the webcam;
  * "pc:" with no name takes the real camera, never a virtual one listed first
    (the PC lists two phone/screen cameras that show black);
  * the Voice page uses the shared camera when nothing else was picked, so it
    never takes the webcam itself;
  * a webcam another app holds: viewers coming back every few seconds started
    ffmpeg every 3 s and got an empty 200 (PC, 2026-10-15). Now the tries stay
    spaced across viewers, the camera list is asked once, and the answer is a
    503 with Retry-After and the reason, which the face watcher honours.
"""
import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "this PC's camera is opened once by the hub and shared, and let go when unwatched"
SOLO = False                       # a hub of its own, and a pipe held open

FAKE = r'''
import sys, time
log = sys.argv[1]
if sys.argv[2] == "list":
    with open(log, "a") as f:
        f.write("list\n")
    sys.stderr.write('[in#0 @ 0x1] "manny (Windows Virtual Camera)" (video)\n'
                     '[in#0 @ 0x1] "FHD Camera" (video)\n'
                     '[in#0 @ 0x1] "Unity Video Capture" (video)\n'
                     '[in#0 @ 0x1]   Alternative name "@device_pnp_x"\n'
                     '[in#0 @ 0x1] "Microphone (USB)" (audio)\n')
    sys.exit(1)
with open(log, "a") as f:
    f.write("open %s\n" % sys.argv[3])
if sys.argv[3] == "BUSY":                 # another app holds it: no picture, gone
    sys.exit(1)
n = 0
out = sys.stdout.buffer
while True:
    n += 1
    jpeg = b"\xff\xd8" + (b"frame-%d " % n) * 40 + b"\xff\xd9"
    cut = 7 + n % 13                      # never on a picture's edge
    out.write(b"junk" + jpeg[:cut]); out.flush()
    time.sleep(0.01)
    out.write(jpeg[cut:]); out.flush()
    time.sleep(0.04)
'''


def _read(url, frames, out, key):
    """`frames` whole JPEG parts from the hub's stream -> out[key]."""
    got, seen = [], b""
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            out[key + "_type"] = r.headers.get("Content-Type", "")
            while len(got) < frames:
                chunk = r.read1(4096)
                if not chunk:
                    break
                seen += chunk
                while b"Content-Length: " in seen:
                    head, _, rest = seen.partition(b"Content-Length: ")
                    num, sep, body = rest.partition(b"\r\n\r\n")
                    if not sep or len(body) < int(num):
                        break
                    got.append(body[:int(num)])
                    seen = body[int(num):]
    except Exception as e:                                   # noqa: BLE001
        out[key + "_err"] = "%s: %s" % (type(e).__name__, e)
    out[key] = got


def run(t):
    tmp = Path(tempfile.mkdtemp(prefix="mice_pccam_"))
    fake = tmp / "ffmpeg_fake.py"
    fake.write_text(FAKE, encoding="utf-8")
    log = tmp / "opens.log"
    cfg = tmp / "faces.json"
    cfg.write_text(json.dumps({
        "service": "http://127.0.0.1:9",
        "pcCamera": {"run": [sys.executable, str(fake), str(log), "run", "{device}"],
                     "list": [sys.executable, str(fake), str(log), "list"],
                     "skip": ["Virtual Camera"]}}), encoding="utf-8")
    os.environ["MICE_FACES_CONFIG"] = str(cfg)
    try:
        base, main = F.start_hub()
        relay_mod = main.cam_relay
        t.eq(relay_mod.pc_devices(main.hub_api_faces.pc_camera()),
             ["FHD Camera", "manny (Windows Virtual Camera)"],
             "this PC's cameras are found, virtual ones last")
        # The hub's own virtual camera is its OUTPUT: listed as a camera, the
        # page offered to watch the hub watching itself (user, 2026-12-24).
        relay, why = relay_mod.pc_relay(main.hub_api_faces.pc_camera(), "Unity Video Capture")
        t.ok(relay is None and "own shared picture" in (why or ""),
             "the hub's own shared picture is never opened as a camera", (relay, why))
        t.ok(relay_mod.own_output({"hide": ["My Output"]}, "My Output")
             and not relay_mod.own_output({"hide": ["My Output"]}, "FHD Camera"),
             "pcCamera.hide in faces.json chooses what is hidden")
        # The driver config holds comments, so look for the label as text.
        drivers = (F.CODE / "config" / "virtual_camera.json").read_text(encoding="utf-8")
        t.contains(drivers, '"label": "%s"' % relay_mod.OWN_OUTPUT[0],
                   "the built-in hidden name is the driver's own label")
        t.contains((F.CODE / "config" / "faces.json").read_text(encoding="utf-8"),
                   '"hide": ["%s"]' % relay_mod.OWN_OUTPUT[0],
                   "the shipped faces.json hides our own output")

        url = base + "/api/dev/cam.stream?dev=pc:"
        out = {}
        a = threading.Thread(target=_read, args=(url, 8, out, "a"), daemon=True)
        b = threading.Thread(target=_read, args=(url, 8, out, "b"), daemon=True)
        a.start()
        time.sleep(0.3)
        b.start()
        a.join(25)
        b.join(25)
        opens = _opens(log)
        t.ok(len(out.get("a") or []) == 8 and len(out.get("b") or []) == 8,
             "two pages watch this PC's camera at once", {k: (len(v) if isinstance(v, list) else v)
                                                          for k, v in out.items()})
        t.eq(opens, ["open FHD Camera"],
             "through ONE reader of the real camera, never the virtual one")
        whole = all(f.startswith(b"\xff\xd8") and f.endswith(b"\xff\xd9") and b"junk" not in f
                    for f in (out.get("a") or []) + (out.get("b") or []))
        t.ok(whole and "multipart" in out.get("a_type", ""),
             "and every picture arrives whole, however the pipe cut it",
             [f[:12] for f in (out.get("a") or [])[:3]])

        relay = relay_mod.CamRelay._all.get("pc:FHD Camera")
        until = time.time() + relay_mod.IDLE_CLOSE + 6
        while time.time() < until and relay is not None and relay.thread is not None:
            time.sleep(0.2)
        t.ok(relay is not None and relay.thread is None,
             "nobody watching: the reader ends and the webcam is free for other apps",
             relay and relay.thread)
        out2 = {}
        _read(url, 2, out2, "c")
        opens = _opens(log)
        t.ok(len(out2.get("c") or []) == 2 and len(opens) == 2,
             "and the next viewer opens it again", (out2.get("c_err"), opens))
        # The relay still held the first session's last picture: it went out
        # first, as "now" - an old face to the face app (2026-10-19).
        t.ok((out2.get("c") or [b""])[0][2:10] == b"frame-1 ",
             "and gets a new picture first, never the last one from before",
             (out2.get("c") or [b""])[0][:16])
        lists = log.read_text().splitlines().count("list")
        t.ok(lists == 1, "the list of cameras is asked for once, not by every viewer",
             "listing is an ffmpeg start too: %d for 4 asks (PC, 2026-10-15)" % lists)

        # ---- a webcam another app holds (PC, 2026-10-15) --------------
        # ffmpeg ends at once with no picture. A viewer coming back every few
        # seconds relaunched it each time, and got an EMPTY 200 the page could
        # not read. Now: spaced tries, and a 503 that says why, fast.
        busy_url = base + "/api/dev/cam.stream?dev=pc:BUSY"
        answers = []
        end = time.time() + 8
        while time.time() < end:
            t0 = time.time()
            try:
                with urllib.request.urlopen(busy_url, timeout=15) as r:
                    answers.append((r.status, r.read(64), "", time.time() - t0))
            except urllib.error.HTTPError as e:
                answers.append((e.code, e.read(), e.headers.get("Retry-After") or "",
                                time.time() - t0))
            time.sleep(0.3)
        tries = [ln for ln in _opens(log) if ln == "open BUSY"]
        t.ok(1 <= len(tries) <= 4,
             "a busy webcam is tried less and less often, however often viewers come back",
             "%d tries in 8 s for %d viewers" % (len(tries), len(answers)))
        t.ok(answers and all(a[0] == 503 and a[2] for a in answers),
             "every busy answer is a 503 with Retry-After, never an empty picture",
             [(a[0], a[2]) for a in answers])
        t.ok(all(b"in use by another app" in a[1] for a in answers),
             "that says another app holds the camera", [a[1][:80] for a in answers[:3]])
        t.ok(len(answers) >= 10,
             "and answers at once while waiting, rather than holding the viewer",
             "%d answers in 8 s: %s" % (len(answers), [round(a[3], 1) for a in answers]))

        # The face watcher reads the hub with a plain relay: it waits as told
        # and reports the reason in words, not the JSON it came in.
        reader = relay_mod.CamRelay(base.split("//", 1)[1], "/api/dev/cam.stream?dev=pc:BUSY")
        why = ""
        try:
            reader._read_stream()
        except RuntimeError as e:
            why = str(e)
        t.ok(why.startswith("this PC's camera") and reader.retry_wait() > 1,
             "a reader of the hub waits as long as it is told, and reads the reason",
             (why, reader.retry_wait()))
    finally:
        os.environ.pop("MICE_FACES_CONFIG", None)


def _opens(log):
    return [ln for ln in (log.read_text().splitlines() if log.is_file() else [])
            if ln.startswith("open ")]
