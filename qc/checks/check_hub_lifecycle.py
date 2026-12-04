"""Stop MICE and Update MICE are buttons in the hub, not extra desktop icons (user 2026-12-02: three icons looked cluttered).

1. Lifecycle talks to the supervisor's command port: state says whether it is there, stop sends the one word STOP;
2. Update runs Update MICE.bat (beside the program folder) in its own window, and is simply not offered without that file;
3. the hub's routes refuse a website and any method but POST (like /api/quit): a phone or a web page cannot stop the venue's hub;
4. the settings page carries both buttons, hidden until this install can do it.
"""
import socket
import sys
import tempfile
import threading
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "Stop MICE and Update MICE are hub buttons that only the hub's own PC can press"


def _post(base, path, origin=None):
    import urllib.error
    import urllib.request
    req = urllib.request.Request(base + path, data=b"{}", method="POST",
                                 headers={"Origin": origin or "http://evil.example", "Content-Type": "application/json"})
    try:
        return urllib.request.urlopen(req, timeout=5).status
    except urllib.error.HTTPError as e:
        return e.code


def run(t):
    sys.path.insert(0, str(F.HUB))
    import hub_lifecycle as L

    box = Path(tempfile.mkdtemp(prefix="qc_life_"))
    root = box / "mice_system"
    (root / "config").mkdir(parents=True)
    (root / "config" / "supervisor.json").write_text('{ // comment\n "lockPort": 0 }', encoding="utf-8")
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)
    lock = srv.getsockname()[1]
    got = []

    def serve():
        while True:
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            with conn:
                got.append(conn.recv(16))
    threading.Thread(target=serve, daemon=True).start()

    life = L.Lifecycle(root, lock + 2, windows=True)
    t.ok(life.lock_port() == lock, "the supervisor's command port is the hub port minus 2 when the config leaves it at 0", repr(life.lock_port()))
    t.ok(life.state()["canStop"] is True, "with a supervisor listening the hub offers Stop")
    t.ok(life.stop() is True, "stop reaches the supervisor")
    for _ in range(40):
        if b"STOP" in got:
            break
        threading.Event().wait(0.05)
    t.ok(b"STOP" in got, "what reached the supervisor is the word STOP (as supervisor.py --stop sends)", repr(got))
    s2 = socket.socket()
    s2.bind(("127.0.0.1", 0))
    free = s2.getsockname()[1]
    s2.close()                                              # a port nobody listens on
    life = L.Lifecycle(root, free + 2, windows=True)
    t.ok(life.state()["canStop"] is False and life.stop() is False, "with no supervisor (a hub run by hand) Stop is not offered and does nothing")

    (root / "main_python").mkdir()
    (root / "main_python" / "main.py").write_bytes(b"A = 1\n")
    L.remember(root)
    t.ok(L.code_changed(root) is False, "right after the start nothing asks for a restart")
    (root / "main_python" / "main.py").write_bytes(b"A = 1\r\n")
    t.ok(L.code_changed(root) is False, "line endings alone are not a change")
    (root / "main_python" / "main.py").write_bytes(b"A = 2\n")
    t.ok(L.code_changed(root) is True and L.Lifecycle(root, 9000).state()["changed"] is True,
         "server code changed on disk (a git pull): the hub says it needs a restart")

    spawned = []
    life = L.Lifecycle(root, 9000, spawn=lambda cmd, **kw: spawned.append((cmd, kw)), windows=True)
    t.ok(life.update() is False and not spawned and life.state()["canUpdate"] is False, "no Update MICE.bat (a hub run from source): no Update button")
    (box / "Update MICE.bat").write_text("@echo off\r\n", encoding="utf-8")
    t.ok(life.state()["canUpdate"] is True and life.update() is True and spawned and "Update MICE.bat" in spawned[0][0][-1],
         "with the installer's Update MICE.bat the button runs it", repr(spawned))
    t.ok(L.Lifecycle(root, 9000, windows=False).update() is False, "update is Windows only")

    base, main = F.start_hub()
    import json
    import urllib.request
    state = json.loads(urllib.request.urlopen(base + "/api/lifecycle", timeout=5).read())
    t.ok(state.get("ok") and "canStop" in state and "canUpdate" in state, "GET /api/lifecycle answers what this install can do", repr(state))
    for path in ("/api/lifecycle/stop", "/api/lifecycle/update", "/api/lifecycle/restart"):
        t.eq(_post(base, path), 403, "a website cannot press it (POST %s with a foreign Origin)" % path)
        try:
            urllib.request.urlopen(base + path, timeout=5)
            code = 200
        except Exception as e:                              # noqa: BLE001
            code = getattr(e, "code", 0)
        t.eq(code, 403, "a plain GET is refused too (%s)" % path)
    t.ok(urllib.request.urlopen(base + "/api/version", timeout=5).status == 200, "the hub is still running after the refused presses")

    import hub_api_support as S
    quits, supervised = [], [True]
    keep = (L.Lifecycle.supervised, main.stop_hub, S.threading.Timer)

    class Now:
        def __init__(self, _delay, fn):
            self.start = fn
    try:
        L.Lifecycle.supervised = lambda self: supervised[0]
        main.stop_hub = lambda: quits.append(1) or []
        S.threading.Timer = Now
        _post(base, "/api/lifecycle/restart", origin=base)
        t.eq(len(quits), 1, "Restart from the hub's own page makes a supervised hub quit (the supervisor starts it again)")
        supervised[0] = False
        _post(base, "/api/lifecycle/restart", origin=base)
        t.eq(len(quits), 1, "with no supervisor to bring it back, Restart does not quit the hub")
    finally:
        L.Lifecycle.supervised, main.stop_hub, S.threading.Timer = keep

    page = (F.HUB / "web" / "hub.html").read_text(encoding="utf-8")
    t.ok('id="restartMiceBtn"' in page and "need a restart" in page, "settings has Restart MICE and says the PC needs no restart")
    t.ok('id="stopMiceBtn"' in page and 'id="updMiceBtn"' in page and "api/lifecycle" in page, "the settings page has both buttons")
    for tag in ('id="stopMiceBtn" class="danger" onclick="lifeAsk(\'stop\')" hidden', 'id="updMiceBtn" onclick="lifeAsk(\'update\')" hidden'):
        t.ok(tag in page, "the button is hidden until the hub says this install can do it")
