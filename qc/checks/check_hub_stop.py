"""One click stops the hub AND everything it started (user 2026-11-22).

Asked: starting and stopping must work on another PC. The voice helper, the
face watcher and the friends' parts were left running when the hub closed, so
the next start there met a busy port or two copies fighting for the GPU.

1. children.kill_tree ends a child AND the grandchild it started (the real
   server hides below `cmd /c` / `sh -c`);
2. Children.stop_all ends every adopted program, once, and reports names;
3. the voice helper, the partners and the face watcher are adopted (source);
4. POST /api/quit from a website origin is refused and the hub keeps running;
5. config/children.json can keep them alive for a hub restart (stopWithHub);
6. (user 2026-12-10, NUC: Stop left Photobooth running) a server whose start
   script already exited is still ended;
7. an app the hub never started is ended by a person's Stop: its stop script
   runs, the server in its folder dies, a program outside the folder lives.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "stopping the hub stops the voice helper, face watcher and partners too"


def _alive(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:                                   # a zombie is not alive
        return "Z" not in open("/proc/%d/stat" % pid).read().split(")")[-1][:3]
    except OSError:
        return True


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pid_alive(pid):
    if os.name != "nt":
        return _alive(pid)
    out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    return str(pid) in out.split()


def orphan_after_start_script(t, children):
    """What run-main.ps1 does: start the server, then exit."""
    code = ("import subprocess,sys,time;"
            "time.sleep(1);"                     # the hub adopts the script before it starts anything
            "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],"
            "stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);"
            "print(p.pid,flush=True)")
    script = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE,
                              text=True, **children.session_flags())
    kids = children.Children()
    kids.adopt("booth", script)
    server = int(script.stdout.readline())
    script.wait(timeout=10)
    t.ok(pid_alive(server), "the server outlives its start script")
    t.eq(kids.names(), ["booth"], "it still counts as running")
    t.eq(kids.stop_all(grace=2.0), ["booth"], "Stop names it")
    time.sleep(0.5)
    t.ok(not pid_alive(server), "and the left-over server is gone")


def app_started_elsewhere(t):
    import partner_stop
    saved = os.environ.pop("MICE_STOP_SWEEP", None)
    serve = ("import http.server,sys;http.server.ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1])),"
             "http.server.SimpleHTTPRequestHandler).serve_forever()")
    with tempfile.TemporaryDirectory() as tmp:
        app, other = Path(tmp, "booth"), Path(tmp, "booth-notes")
        app.mkdir()
        other.mkdir()
        port = free_port()
        procs = []
        try:
            for folder, p in ((app, port), (other, free_port())):
                (folder / "serve.py").write_text(serve, encoding="utf-8")
                procs.append(subprocess.Popen([sys.executable, str(folder / "serve.py"), str(p)], cwd=tmp,
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
            (app / "worker.py").write_text("import time; time.sleep(60)", encoding="utf-8")
            procs.append(subprocess.Popen([sys.executable, str(app / "worker.py")], cwd=tmp, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))   # no port at all
            end = time.time() + 15
            while port not in partner_stop.listeners() and time.time() < end:
                time.sleep(0.2)
            entry = {"name": "Booth", "folder": str(app), "open": "http://127.0.0.1:%d/" % port,
                     "stop": [sys.executable, "-c", "open('stopped.txt','w').close()"]}
            got = partner_stop.stop_all({"booth": entry}, memo=lambda _p: {})
            t.eq(got, ["Booth"], "a person's Stop names the app the hub never started")
            t.ok((app / "stopped.txt").is_file(), "the app's own stop script ran in its folder")
            try:
                procs[0].wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            t.ok(procs[0].poll() is not None, "its server is gone")
            try:
                procs[2].wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            t.ok(procs[2].poll() is not None, "its worker that listens on no port is gone too")
            t.ok(procs[1].poll() is None, "a program in a folder with a look-alike name is left alone")
        finally:
            for p in procs:
                p.kill()
                p.wait(timeout=10)
            if saved is not None:
                os.environ["MICE_STOP_SWEEP"] = saved


def run(t):
    sys.path.insert(0, str(F.HUB))
    import children
    if os.name != "nt":
        code = ("import subprocess,sys,time;"
                "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);"
                "print(p.pid,flush=True);time.sleep(60)")
        parent = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE,
                                  text=True, **children.session_flags())
        grand = int(parent.stdout.readline())
        t.ok(_alive(grand), "grandchild is running before the stop")
        children.CHILDREN.adopt("fake helper", parent)
        t.ok("fake helper" in children.CHILDREN.names(), "adopted program is listed")
        got = children.CHILDREN.stop_all(grace=2.0)
        time.sleep(0.3)
        t.eq(got, ["fake helper"], "stop_all names what it stopped")
        t.ok(parent.poll() is not None, "the child is gone")
        t.ok(not _alive(grand), "and the grandchild it started is gone too",
             "killing only the handle left the real server running")
        t.eq(children.CHILDREN.stop_all(), [], "a second stop finds nothing")

    orphan_after_start_script(t, children)
    app_started_elsewhere(t)

    for p, needle in (("main_python/voice_helper.py", "CHILDREN.adopt"),
                      ("main_python/partner_launch.py", "CHILDREN.adopt"),
                      ("main_python/hub_api_faces.py", "CHILDREN.adopt")):
        src = (F.CODE / p).read_text(encoding="utf-8", errors="replace")
        t.ok(needle in src and "session_flags" in src, p + " records what it starts")

    base, main = F.start_hub()
    req = urllib.request.Request(base + "/api/quit", data=b"{}", method="POST",
                                 headers={"Origin": "http://evil.example",
                                          "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=5)
        code = 200
    except urllib.error.HTTPError as e:
        code = e.code
    t.eq(code, 403, "a website cannot stop the hub (POST /api/quit with a foreign Origin)")
    try:
        up = urllib.request.urlopen(base + "/api/version", timeout=5).status == 200
    except Exception:                                       # noqa: BLE001
        up = False
    t.ok(up, "the hub is still running after the refused stop")
    cfg = (F.CODE / "config/children.json").read_text(encoding="utf-8")
    t.ok('"stopWithHub"' in cfg, "config/children.json holds the keep-alive switch")
