"""Stop MICE shows a list and stops only what is ticked (user 2026-12-10).

The rows are read at the moment of asking: apps that run, boards that are connected. A ticked board gets its
type's safe commands (a nong also lets its servos go), an unticked one gets nothing, and the page offers
tick boxes, "stop everything" and a warning before arms go limp.
"""
import json
import urllib.error
import urllib.request
from unittest.mock import patch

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

    def stop(pid):
        with patch.object(stop_chooser, "_entries", return_value={pid: {"name": "QC app"}}):
            stop_chooser.choose(main, None, {"apps": [pid]})

    main.partner_launch._procs[("qc-gone", "run")] = Gone()
    stop("qc-gone")
    t.ok(("qc-gone", "run") not in main.partner_launch._procs,
         "an app stopped from the list is forgotten, so its next Open starts it instead of failing")

    class Alive:                                    # a part whose stop failed: still running
        returncode = None

        def poll(self):
            return None

        def wait(self, timeout=None):
            raise main.partner_launch.subprocess.TimeoutExpired("run", timeout)

    main.partner_launch._procs[("qc-alive", "run")] = Alive()
    stop("qc-alive")
    t.ok(("qc-alive", "run") in main.partner_launch._procs,
         "a part still running after Stop keeps its record, so the next Open cannot start a second copy")
    main.partner_launch._procs.pop(("qc-alive", "run"), None)

    # Two Opens still starting (one tab that launched it, a second tab or a
    # Try again polling too): a Stop ends both, a later Open starts anew.
    launch = main.partner_launch
    for attempt in ("try1", "try2"):
        launch.start("qc-halt", {"name": "QC app"}, attempt)
    stop("qc-halt")
    for attempt in ("try1", "try2"):
        got = launch.start("qc-halt", {"name": "QC app"}, attempt)
        t.ok(not got["ok"] and "Stop list" in got.get("error", ""),
             "Stop during a start ends every attempt still asking (%s): its next poll "
             "does not start the app again" % attempt, got)
    got = launch.start("qc-halt", {"name": "QC app"}, "try3")
    t.ok("Stop list" not in got.get("error", ""), "an Open after the Stop is a new attempt", got)

    entry = {"name": "QC app"}
    during = []

    def start_during_stop(*_args, **_kwargs):
        during.extend(launch.start("qc-selected", entry, attempt) for attempt in ("", "first-during-stop"))
        return []

    class StillStopping(Gone):
        def poll(self):
            start_during_stop()
            return 0

    launch._procs[("qc-selected", "run")] = StillStopping()
    with patch.object(stop_chooser.partner_stop, "stop_all", side_effect=start_during_stop), \
            patch.object(main.children.CHILDREN, "stop_all", side_effect=start_during_stop):
        stop("qc-selected")
    t.ok(len(during) == 6 and all("Stop list" in got.get("error", "") for got in during),
         "Stop blocks selected starts before both sweeps and through process cleanup", during)
    got = launch.start("qc-selected", entry, "first-during-stop")
    t.ok("Stop list" in got.get("error", ""), "an ID first seen during Stop stays stopped", got)

    def probe_during_stop(url):
        if url == "up":
            with launch.stopping({"qc-resume"}):
                pass
        return url == "up"

    with patch.object(launch, "_memo", return_value={"started": ["first", "second"]}), \
            patch.object(launch, "parts_of", return_value=([("", "first"), ("", "second")], "QC")), \
            patch.object(launch, "answers", side_effect=probe_during_stop), \
            patch.object(launch.subprocess, "Popen", side_effect=AssertionError("unexpected launch")):
        got = launch.resume("qc-resume", {**entry, "launch": [{"check": "up"}, {"check": "down"}]})
        t.ok(got and "Stop list" in got.get("error", ""), "Stop cancels startup recovery already probing an app", got)

    with patch.object(launch, "_attempts", {}), patch.object(launch, "_halted", {}), \
            patch.object(launch, "ATTEMPT_LIMIT", 2), \
            patch.object(launch.time, "monotonic", return_value=600) as clock, \
            patch.object(launch, "parts_of", return_value=([], "QC")):
        launch.start("qc-retained", entry, "first")
        with launch.stopping({"qc-retained"}):
            with launch.stopping({"qc-retained"}):
                launch.start("qc-retained", entry, "second")
            got = launch.start("qc-retained", entry)
            t.ok("Stop list" in got.get("error", ""), "finishing one Stop leaves the other fence active", got)
        clock.return_value += 120
        for flood in ("g1", "g2", "g3"):
            got = launch.start("qc-guest", entry, flood)
            t.ok("Too many" not in got.get("error", ""), "flooding one app never refuses starts (%s)" % flood, got)
        t.eq(list(launch._attempts["qc-guest"]), ["g2", "g3"], "active cap drops the oldest ID per app")
        with launch.stopping({"qc-guest"}):
            got = launch.start("qc-guest", entry, "g4")
            t.ok("Stop list" in got.get("error", ""), "during-Stop start is halted on a flooded app", got)
        t.eq(list(launch._halted["qc-guest"]), ["g3", "g4"], "halted cap drops the oldest ID per app")
        for fresh in ("new1", "new2", "new3"):
            got = launch.start("qc-retained", entry, fresh)
            t.ok("Stop list" not in got.get("error", "") and "Too many" not in got.get("error", ""),
                 "new opens work after Stop even when active tries overflow (%s)" % fresh, got)
        t.eq(list(launch._attempts["qc-retained"]), ["new2", "new3"], "active IDs stay bounded per app")
        got = launch.start("qc-retained", entry, "first")
        t.ok("Stop list" in got.get("error", ""), "capacity pressure preserves stopped IDs through the polling window", got)
        clock.return_value += launch.ATTEMPT_TTL - 120
        launch.start("qc-retained", entry, "new2")
        t.eq(list(launch._halted.get("qc-retained", ())), [], "expired stopped IDs are pruned without extending on polls")
        clock.return_value += 120
        launch.start("qc-retained", entry, "after")
        t.eq(list(launch._attempts["qc-retained"]), ["after"], "expired active IDs free capacity without extending on polls")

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
