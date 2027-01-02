"""tools/pc_free.py: background work on the graphics card starts only on a free PC and stops for a person or another program."""
import json
import os
import sys
from unittest import mock

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))

AREA = "tools"
TITLE = "the local model works only while nobody uses the PC"
MINE, GAME = os.getpid(), 999999


def run(t):
    import ai_watch
    import idle_improve
    import local_ai
    import pc_free as P
    from types import SimpleNamespace

    now = {"idle": 3600000, "full": False, "charger": True, "room": 12000, "pad": False, "qc": "", "use": {MINE: 99.0}}

    class Card:
        def read(self):
            if now["use"] is None:
                raise OSError("the graphics counters cannot be read")
            return dict(now["use"])

    def looks(n=2, **change):
        """The answers of n looks after the change, and the PC is free again afterwards."""
        busy = P.Busy({"probe_seconds": 3})
        first = busy()
        old = dict(now)
        now.update(change)
        out = [busy() for _ in range(n)]
        now.update(old)
        return first, out

    with mock.patch.object(P, "Gpu", Card), mock.patch.object(P, "charger", lambda: now["charger"]), \
            mock.patch.object(P, "card_free", lambda: now["room"]), \
            mock.patch.object(P, "controller", lambda: now["pad"]), \
            mock.patch.object(P, "family", lambda pid: {pid}), mock.patch.object(P, "program", lambda pid: "game.exe"), \
            mock.patch.object(P.polite, "user_idle_ms", lambda: now["idle"]), mock.patch.object(P.time, "sleep", lambda s: None), \
            mock.patch.object(idle_improve, "fullscreen", lambda: now["full"]), mock.patch.object(P, "tests", lambda ours=(): now["qc"]):
        t.eq(looks(), ("", ["", ""]), "its own work on the card is not a reason to stop")
        t.eq(looks(use={MINE: 99.0, GAME: 40.0})[1][-1], "game.exe uses the graphics card", "another program on the card stops it")
        t.eq(looks(use={MINE: 99.0, GAME: 8.0})[1], ["", ""], "a little drawing does not")
        t.eq(looks(use={MINE: 99.0, 4: 60.0})[1], ["", ""], "Windows that moves our own model into the card does not")
        now["use"][GAME] = 90.0
        with mock.patch.object(P, "listener", lambda port: GAME if port == 7 else None):
            for port, want in ((7, ""), (8, "game.exe uses the graphics card")):
                busy = P.Busy({"probe_seconds": 3}, port)
                t.eq((busy(), busy())[1], want, "the model service that already ran works for us, another program does not: port %d" % port)
        del now["use"][GAME]
        t.eq(looks(idle=100)[1], ["", "somebody uses the PC"], "a person at the PC stops it, one bump of the mouse does not")
        t.contains(looks(charger=False)[1][0], "charger", "on battery it stops")
        t.contains(looks(pad=True)[1][0], "controller", "a game that hardly uses the card is seen by its controller")
        t.contains(looks(full=True)[1][0], "whole screen", "a full-screen program stops it")
        t.eq(looks(idle=None)[1][-1], "somebody uses the PC", "when Windows does not say, it counts as used")

        t.eq(P.why_not(), "", "an hour without anybody is free")
        now["idle"] = 4 * 60000
        t.contains(P.why_not(), "last 5 minutes", "four minutes without anybody is not")
        t.eq(P.why_not({"idle_minutes": 3}), "", "the time is a setting")
        now.update(idle=3600000, use={GAME: 60.0})
        t.contains(P.why_not(), "game.exe", "nothing starts while another program works on the card")
        now.update(use={}, qc="a QC run uses the PC")
        t.contains(P.why_not(), "QC run", "nothing starts beside a big QC run")
        now.update(qc="", room=3000)
        t.contains(P.why_not(), "memory of the graphics card", "nothing starts while another program holds the card's memory without using it")
        now["room"] = None
        t.eq(P.why_not(), "", "a PC without an NVIDIA card is not asked for its memory")
        now["room"] = 12000
        once, twice = looks(use=None)[1]
        t.eq(once, "", "one look that Windows does not answer stops nothing")
        t.contains(twice, "cannot be read", "two in a row stop the job in the normal way, not with a crash")

        # After it gave the PC back it rests: two short looks that see nothing must not load the model again and again.
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory(prefix="qc_pc_rest_", ignore_cleanup_errors=True) as box, \
                mock.patch.object(local_ai, "JOBS", Path(box)), mock.patch.object(local_ai.subprocess, "Popen") as began, \
                mock.patch.object(local_ai.shutil, "which", lambda x: x), mock.patch.object(local_ai, "release"):
            (Path(box) / "a.json").write_text('{"name": "a", "state": "paused", "text": "x", "checks": [], "cwd": "."}', encoding="utf-8")
            begin = lambda: bool(local_ai.start_when_free(P.USUAL, "python", 0))                       # noqa: E731
            t.ok(begin(), "a paused job goes on when the PC is free")
            with mock.patch.object(local_ai, "serve", lambda busy: (None, "game.exe uses the graphics card")):
                local_ai.run_jobs(free=True)
            t.ok(not begin(), "the PC was needed a moment ago: it rests")
            os.utime(Path(box) / "pc_needed", (1, 1))
            t.ok(begin(), "and goes on after the rest")
            with mock.patch.object(local_ai, "serve", lambda busy: (None, "")), \
                    mock.patch.object(local_ai, "work", lambda job, exe, busy, busy_test: dict(job, why="game.exe uses the graphics card")):
                local_ai.run_jobs(free=True)
            t.ok(not begin(), "the same after a job that had to stop in the middle")
            t.eq(began.call_count, 2, "started twice, not four times")
        t.contains(looks(qc="a QC run uses the PC")[1][0], "QC run", "and a job that works stops for one")
    def pad(buttons, stick):
        def state(n, room):
            room.raw = P.struct.pack("<IHBB4h", 1, buttons, 0, 0, stick, 0, 0, 0)
            return 0
        return mock.patch.object(P.ctypes, "WinDLL", lambda name: SimpleNamespace(XInputGetState=state), create=True)
    for buttons, stick, want in ((0, 3000, False), (0x1000, 0, True), (0, -20000, True)):
        with pad(buttons, stick):
            t.eq(P.controller(), want, "controller: buttons %d, stick %d" % (buttons, stick))
    P.tests()                                   # puts qc/lib on the path
    import runlock
    for held, want in (({"pid": MINE}, "a QC run uses the PC"), ({"pid": 0}, ""), (None, "")):
        with mock.patch.object(runlock, "holder", lambda: held):
            t.eq(P.tests(), want, "the lock counts only while its program lives: %s" % held)
            t.eq(P.tests({MINE}), "", "the job's own check does not stop it: %s" % held)

    cfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))["local_jobs"]
    t.ok(set(P.USUAL) <= set(cfg) and cfg["idle_minutes"] >= 1, "the settings file has every setting", str(cfg))

    # AI Watch: a waiting job keeps it on and is started; a broken look never stops the watcher.
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory(prefix="qc_pc_free_", ignore_cleanup_errors=True) as box:
        folder = Path(box) / ".local" / "local_ai"
        folder.mkdir(parents=True)
        events, started = [], []
        w = SimpleNamespace(cfg={"local_jobs": {"enabled": True}}, repo_root=box, event=events.append)
        with mock.patch.object(local_ai, "start_when_free", lambda *a: started.append(a) or "go"):
            ai_watch.local_jobs(w)
            t.eq(started, [], "without a job nothing is started")
            (folder / "a.json").write_text('{"state": "paused"}', encoding="utf-8")
            ai_watch.local_jobs(w)
            t.eq((len(started), events), (1, ["LOCAL MODEL: go"]), "a paused job is started by AI Watch")
            w.cfg = {"local_jobs": {"enabled": False}}
            ai_watch.local_jobs(w)
            t.eq(len(started), 1, "switched off in the settings nothing is started")
        w.cfg = {"local_jobs": {"enabled": True}}
        with mock.patch.object(local_ai, "start_when_free", mock.Mock(side_effect=OSError("x"))):
            ai_watch.local_jobs(w)
        t.contains(events[-1], "ERROR", "a fault is written down and the watcher goes on")

        from limitwatch.watcher import Watcher
        quiet = SimpleNamespace(cfg=w.cfg, repo_root=box, state={"jobs": []}, dispatcher=None, now=lambda: None,
                                _discover_local_tasks=lambda now: [])
        t.ok(Watcher.has_active_work(quiet), "AI Watch stays on while a job waits")
        (folder / "a.json").write_text('{"state": "passed"}', encoding="utf-8")
        t.ok(not Watcher.has_active_work(quiet), "and may end when every job is finished")
    if os.name == "nt" and os.environ.get("CI") != "true":
        t.ok(MINE in P.family(MINE), "a program belongs to its own family")
        gpu = P.Gpu()
        gpu.card = None
        t.ok(gpu.read(), "Windows lists the programs on every graphics chip")
        gpu.card = 1
        t.eq(dict(gpu.read()), {}, "only the card of the model counts: the Claude app draws on the other chip")
