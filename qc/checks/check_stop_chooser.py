"""Stop MICE shows a list and stops only what is ticked (user 2026-12-10).

The rows are read at the moment of asking: apps that run, boards that are connected. A ticked board gets its
type's safe commands (a nong also lets its servos go), an unticked one gets nothing, and the page offers
tick boxes, "stop everything" and a warning before arms go limp.
"""
import json
import urllib.error
import urllib.request

import qc as F

AREA = "hub"
TITLE = "the Stop list stops only what is ticked, and puts a robot in its safe state"


def ask(base, path, body=None, origin=None):
    head = {"Content-Type": "application/json"}
    if origin:
        head["Origin"] = origin
    data = None if body is None else json.dumps(body).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=head), timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {}


def run(t):
    base, main = F.start_hub()
    import fake_serial
    import stop_chooser
    code, got = ask(base, "/api/stop/targets")
    t.eq(code, 200, "the hub's own PC gets the list")
    nong = [b for b in got.get("boards", []) if b.get("limp")]
    t.ok(nong, "the connected nong is a row, marked as one whose arms go limp", str(got.get("boards"))[:200])
    if not nong:
        return
    t.ok("arms" in nong[0]["says"], "and the row says what will happen to it", nong[0]["says"])

    start = len(fake_serial.wire)
    code, got = ask(base, "/api/stop/chosen", {"apps": [], "boards": [], "mice": False})
    sent = " ".join(str(w) for w in fake_serial.wire[start:])
    t.ok("RELAX" not in sent and "MOVE STOP" not in sent, "nothing ticked: no board is touched", sent[:200])

    start = len(fake_serial.wire)
    # the nong on the fake cable (COM99): its commands are the ones the wire records
    cable = {m["key"] for m in main.modules_here() if any(r["dev"].startswith("usb:") for r in m["routes"])}
    picked = [b["key"] for b in nong if b["key"] in cable]
    t.ok(picked, "the nong on the cable is in the list", str(nong)[:200])
    code, got = ask(base, "/api/stop/chosen", {"boards": picked})
    sent = [str(w) for w in fake_serial.wire[start:]]
    text = " | ".join(sent)
    at = [next((i for i, w in enumerate(sent) if c in w), -1) for c in ("MOVE STOP", "RELAX")]
    t.ok(0 <= at[0] < at[1], "the ticked nong is told to stop, then to let its servos go", "%s %s %s" % (at, got, text[-300:]))
    t.ok(got.get("ok") and got.get("stopped"), "and the answer names it", str(got)[:200])

    types = main.registry.modules()
    for name, row in types.items():
        t.ok(row.get("safeStop", [""])[0] == "MOVE STOP" and row.get("stopSays"),
             "board type %s says how it is made safe" % name)

    class Deaf:                                     # old or broken board: the command is refused
        PEER_WAIT = 1

        def dev_cmd(self, _dev, c):
            return "ERR no" if c == "RELAX" else "OK"

    out = stop_chooser.stop_boards(Deaf(), [{"id": 3, "name": "x", "routes": [{"dev": "usb:X"}]}],
                                   lambda _m: ["MOVE STOP", "RELAX"])
    t.eq(out["failed"], ["#3 x"], "a refused safe command is reported, not counted as stopped")

    class Gone:                                     # a part the Stop list just ended
        returncode = 0

        def poll(self):
            return 0

    main.partner_launch._procs[("qc-gone", "run")] = Gone()
    stop_chooser.choose(main, None, {"apps": ["qc-gone"]})
    t.ok(("qc-gone", "run") not in main.partner_launch._procs,
         "an app stopped from the list is forgotten, so its next Open starts it instead of failing")

    class Alive:                                    # a part whose stop failed: still running
        returncode = None

        def poll(self):
            return None

        def wait(self, timeout=None):
            raise main.partner_launch.subprocess.TimeoutExpired("run", timeout)

    main.partner_launch._procs[("qc-alive", "run")] = Alive()
    stop_chooser.choose(main, None, {"apps": ["qc-alive"]})
    t.ok(("qc-alive", "run") in main.partner_launch._procs,
         "a part still running after Stop keeps its record, so the next Open cannot start a second copy")
    main.partner_launch._procs.pop(("qc-alive", "run"), None)

    # Two Opens still starting (one tab that launched it, a second tab or a
    # Try again polling too): a Stop ends both, a later Open starts anew.
    launch = main.partner_launch
    for attempt in ("try1", "try2"):
        launch.start("qc-halt", {"name": "QC app"}, attempt)
    stop_chooser.choose(main, None, {"apps": ["qc-halt"]})
    for attempt in ("try1", "try2"):
        got = launch.start("qc-halt", {"name": "QC app"}, attempt)
        t.ok(not got["ok"] and "Stop list" in got.get("error", ""),
             "Stop during a start ends every attempt still asking (%s): its next poll "
             "does not start the app again" % attempt, got)
    got = launch.start("qc-halt", {"name": "QC app"}, "try3")
    t.ok("Stop list" not in got.get("error", ""), "an Open after the Stop is a new attempt", got)
    launch._halted.pop("qc-halt", None)
    launch._attempts.pop("qc-halt", None)

    code, _got = ask(base, "/api/stop/chosen", {"mice": True}, origin="http://evil.example")
    t.eq(code, 403, "a website cannot stop anything")

    page = (F.HUB / "web/hub.html").read_text(encoding="utf-8")
    for needle, why in (('id="stopModal"', "the Stop button opens a window"),
                        ('onclick="openStop()"', "from Settings"),
                        ("box.type = 'checkbox'", "with a tick box per row"),
                        ("Stop everything", "and a stop-everything button"),
                        ("Robot arms let go and can drop", "and a warning before arms go limp")):
        t.ok(needle in page, why, needle)

    for lang in ("th", "zh", "ja"):                 # inside "strings", or the page stays English
        words = json.loads((F.CODE / "shared/web/lang" / (lang + ".json")).read_text(encoding="utf-8"))["strings"]
        missing = [w for w in ("Stop everything", "Stop the ticked ones", "\u25a0 What should stop?",
                               "Servos let go and the arms can drop",
                               "Robot arms let go and can drop. Hold or support them first.") if not words.get(w)]
        t.eq(missing, [], "the window is translated in " + lang)
