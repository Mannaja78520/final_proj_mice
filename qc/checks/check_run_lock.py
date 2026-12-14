"""Only one QC run at a time: a second run waits, a dead holder is taken over.

2026-11-25: two full runs on the PC clashed on the fake serial port and port 80
(WinError 10048) and each failed the other's timing checks. qc/lib/runlock.py is
the lock run_qc.py takes before it runs anything.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tooling"
TITLE = "a second QC run waits for the first; a dead holder's lock is taken over"


def run(t):
    import runlock
    d = Path(tempfile.mkdtemp(prefix="qc_lock_"))
    path = d / "run.lock"
    notes = []
    first = runlock.RunLock(path, say=notes.append)
    t.ok(first.acquire(timeout=1), "the first run gets the lock")

    # a second run, as a different live process, must not get it
    second = runlock.RunLock(path, pid=1, say=notes.append, poll=0.1)
    t.ok(runlock.pid_alive(first.pid), "the holder pid reads as alive")
    # pid=1 is not our pid, so it is a rival; holder is us (alive) -> waits
    os.environ.pop(runlock.OWNER_ENV, None)      # a rival is not a child of the holder
    got = second.acquire(timeout=0.6)
    t.ok(not got, "a second run does not get it while the first is alive", str(got))
    t.ok(any("waiting" in n and str(first.pid) in n for n in notes),
         "the waiting run says who holds the lock", repr(notes))

    first.release()
    t.ok(not path.exists(), "release removes the lock file")
    t.ok(second.acquire(timeout=1), "the waiting run gets it once released")
    second.release()

    # stale: a holder whose process has ended
    p = subprocess.Popen([sys.executable, "-c", "pass"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    p.wait()
    path.write_text('{"pid": %d, "started": "x", "cwd": "x"}' % p.pid, encoding="utf-8")
    t.ok(not runlock.pid_alive(p.pid), "an ended process reads as dead")
    third = runlock.RunLock(path, say=notes.append)
    t.ok(third.acquire(timeout=1), "a dead holder's lock is taken over")
    third.release()

    # A run started BY the holder (a check that runs QC, e.g. sabotage.py) must
    # not wait for its own parent: 2026-11-25 three scheduled runs hung that way.
    holder_lock = runlock.RunLock(path, say=notes.append)
    t.ok(holder_lock.acquire(timeout=1), "a holder takes the lock again for the next case")
    code = ("import sys; sys.path.insert(0, r'%s'); import runlock; "
            "from pathlib import Path; "
            "l = runlock.RunLock(Path(r'%s'), say=print, poll=0.1); "
            "sys.exit(0 if l.acquire(timeout=3) else 7)" % (F.QC / "lib", path))
    child = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(child.returncode == 0, "a run started by the holder does not wait for its lock",
         "rc %s %s" % (child.returncode, child.stdout[-200:]))
    env = dict(os.environ)
    env.pop(runlock.OWNER_ENV, None)
    outsider = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              timeout=60, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(outsider.returncode == 7, "an unrelated run still waits for it",
         "rc %s" % outsider.returncode)
    holder_lock.release()

    # First come, first served: the waiter that arrived FIRST gets the lock when it frees,
    # even though the later one polls faster (2026-11-26: a run waited 40 minutes behind
    # runs that arrived after it).
    order = []
    holder_lock = runlock.RunLock(path, say=lambda m: None)
    t.ok(holder_lock.acquire(timeout=1), "a holder takes the lock for the queue case")
    os.environ.pop(runlock.OWNER_ENV, None)
    code = ("import sys, time; sys.path.insert(0, r'%s'); import runlock; "
            "from pathlib import Path; "
            "l = runlock.RunLock(Path(r'%s'), say=lambda m: None, poll=%s); "
            "ok = l.acquire(timeout=40); print('GOT', sys.argv[1], time.time(), flush=True); "
            "time.sleep(0.5); l.release()")
    import time as _t
    slow = subprocess.Popen([sys.executable, "-c", code % (F.QC / "lib", path, 1.5), "first"],
                            stdout=subprocess.PIPE, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    _t.sleep(2.5)                                   # `first` has its ticket
    fast = subprocess.Popen([sys.executable, "-c", code % (F.QC / "lib", path, 0.05), "second"],
                            stdout=subprocess.PIPE, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    _t.sleep(2.5)
    holder_lock.release()
    got = []
    for p_ in (slow, fast):
        out = p_.communicate(timeout=60)[0].split()
        got.append((out[1], float(out[2])) if len(out) == 3 else (None, 0.0))
    t.ok(got[0][0] == "first" and got[1][0] == "second" and got[0][1] < got[1][1]
         and slow.returncode == 0 and fast.returncode == 0,
         "the waiter that came first is served first, although the later one polls faster",
         repr(got))
    t.ok(not list((runlock.QUEUE_DIR / path.name).glob("*.ticket")),
         "no ticket is left behind once everyone is served")

    src = (F.QC / "run_qc.py").read_text(encoding="utf-8")
    t.ok("RunLock" in src and "--no-lock" in src,
         "run_qc.py takes the lock and offers --no-lock")
