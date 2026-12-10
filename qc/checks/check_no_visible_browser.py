"""QC never opens a browser tab on the user's screen.

User 2026-12-11: *QC leaves many browser tabs open that I close by hand*. Cause:
`main.py --alone <app>` opened the page with webbrowser.open even with
--no-browser / MICE_NO_BROWSER=1, and check_alone_apps starts two such children;
the stub in qc.py lives only in the check's own process. Held: a child cannot
open anything under a QC run (the attempt is recorded and the run fails), and a
quiet start of one app asks for no browser at all. Headless browsers left
running are the other half: check_no_orphans.
"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import qc as F

AREA = "tooling"
TITLE = "QC opens no browser tab: a quiet hub start asks for none, and a child cannot open one"

TRY = ("import os, webbrowser; webbrowser.open('http://qc.invalid/tab');"
       "getattr(os, 'startfile', webbrowser.open)('http://qc.invalid/file')")


def run(t):
    import nopop_guard
    t.ok(os.environ.get("MICE_NO_BROWSER") == "1" and os.environ.get("MICE_QC_OPENED"),
         "the QC run itself is armed: no browser, attempts recorded")

    env = dict(os.environ)
    log = nopop_guard.arm(env)
    subprocess.run([sys.executable, "-c", TRY], env=env, check=True, timeout=60,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    got = nopop_guard.opened(log)
    t.ok(got == ["http://qc.invalid/tab", "http://qc.invalid/file"],
         "a child's browser tab and file open are caught, not shown", got)
    Path(log).unlink(missing_ok=True)

    # the real program: one app by itself, started quietly both ways
    tmp = Path(tempfile.mkdtemp(prefix="qc_nopop_"))
    for how, extra, quiet in (("--no-browser", ["--no-browser"], ""), ("MICE_NO_BROWSER=1", [], "1")):
        env = dict(os.environ, MICE_HUB_AUTH=str(tmp / "auth.json"), MICE_EXTENSIONS=str(tmp / "ext.json"),
                   MICE_PEERS_DIR=str(tmp / "peers"), MICE_VOICE_AUTOSTART="0", MICE_LANG="off")
        log = nopop_guard.arm(env)
        env["MICE_NO_BROWSER"] = quiet
        port = F._free_port()
        p = subprocess.Popen([sys.executable, str(F.HUB / "main.py"), "--alone", "voice", "--port", str(port)] + extra,
                             env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            up, end = False, time.time() + 25
            while not up and time.time() < end:
                try:
                    urllib.request.urlopen("http://127.0.0.1:%d/api/version" % port, timeout=2).read()
                    up = True
                except OSError:
                    time.sleep(0.3)
            t.ok(up, "one app starts by itself (%s)" % how)
            time.sleep(1.5)          # the hub opens its page 0.6 s after it starts
        finally:
            p.kill()
            p.wait(10)
        t.ok(not nopop_guard.opened(log), "and asks for no browser with %s" % how, nopop_guard.opened(log))
        Path(log).unlink(missing_ok=True)
