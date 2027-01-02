"""Wait for a long job in ONE call, so an AI is woken once instead of asking "done yet?".

User order 2026-12-25. Every check an AI makes re-reads its whole chat. Start this in the
background (or block on it) and read its one result.

    python tools/wait_for.py -- python qc/run_qc.py --quiet      run a command
    python tools/wait_for.py --pr 711                            until the PR merges, closes or a check fails
    python tools/wait_for.py --file qc/done.json                 until a job writes its done-file (delete it first)
    python tools/wait_for.py --pid 1234 --log train.log          a job that is already running

It always ends: exit 0 ok, 1 failed, 2 over --timeout, 3 nothing new for --stall minutes.
--stall only suits a job that prints as it goes (not `run_qc.py --quiet`).
With --pid the job's own exit code is unknown: exit 0 only means the process ended.
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OK, FAILED, TIMEOUT, STALLED = 0, 1, 2, 3
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
BAD = {"FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE"}


def pr_state(number):
    """(exit code or None while still running, text). A gh error is not a result: ask again."""
    try:
        r = subprocess.run(["gh", "pr", "view", str(number), "--json",
                            "state,mergeStateStatus,statusCheckRollup,autoMergeRequest,labels"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=60, creationflags=HIDDEN)
    except subprocess.TimeoutExpired:
        return None, "gh did not answer"
    if r.returncode:
        return None, "gh: " + r.stderr.strip()[-200:]
    pr = json.loads(r.stdout)
    checks = pr["statusCheckRollup"] or []
    results = [c.get("conclusion") or c.get("state") or "" for c in checks]
    red = [str(c.get("name") or c.get("context")) for c, r in zip(checks, results) if r in BAD]
    if pr["state"] != "OPEN":
        return (OK if pr["state"] == "MERGED" else FAILED), "PR " + pr["state"]
    if red:
        return FAILED, "PR check failed: " + ", ".join(sorted(set(red)))
    if pr["mergeStateStatus"] == "DIRTY":
        return FAILED, "PR has a merge conflict with its base"
    merges_itself = pr["autoMergeRequest"] or any(x["name"] == "auto-merge" for x in pr["labels"])
    if checks and not merges_itself and all(r not in ("", "PENDING", "EXPECTED") for r in results):
        return OK, "PR checks passed; it is still open and will not merge by itself"
    return None, "PR open, " + pr["mergeStateStatus"]


def file_state(path):
    """A done-file may hold {"code": n}; a half-written one is read again next round."""
    path = Path(path)
    if not path.exists():
        return None, "no file yet"
    text = path.read_text(encoding="utf-8", errors="replace")
    age = time.time() - path.stat().st_mtime
    if not text.strip():
        return None, "file is empty"
    try:
        data = json.loads(text)
        code = data.get("code", 0) if isinstance(data, dict) else 0
    except ValueError:
        if path.suffix == ".json":
            return None, "file is half written"
        code = 0
    return (OK if code == 0 else FAILED), "written %.0fs ago: %s" % (age, text.strip()[-500:])


def alive(pid):
    import psutil
    try:
        return psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False
    except psutil.AccessDenied:
        return True


def wait(check, timeout, every, stall=0, mark=lambda: None):
    """Call check() until it gives a code. `mark` returns a value that changes while the job makes progress."""
    start = moved = time.time()
    last, note = mark(), ""
    while True:
        code, note = check()
        if code is not None:
            return code, note
        now = time.time()
        seen = mark()
        if seen != last:
            last, moved = seen, now
        if now - start >= timeout:
            return TIMEOUT, "over the %.0f s limit, last: %s" % (timeout, note)
        if stall and now - moved >= stall:
            return STALLED, "nothing new for %.0f s, last: %s" % (stall, note)
        time.sleep(min(every, max(0.1, timeout - (now - start))))


def show(path, tail):
    """Print the last `tail` lines; 0 prints none."""
    if tail > 0:
        print("\n".join(Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-tail:]))


def size_of(path):
    try:
        st = os.stat(path)
        return st.st_size, st.st_mtime
    except OSError:
        return None


def run(cmd, timeout, every, stall, tail):
    """Run the command, keep its output in a temp file and show only the last lines."""
    fd, log = tempfile.mkstemp(prefix="wait_for_", suffix=".log")
    with os.fdopen(fd, "wb") as out:
        child = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 creationflags=HIDDEN, start_new_session=os.name != "nt",
                                 env=dict(os.environ, PYTHONUNBUFFERED="1"))  # or --stall sees nothing

        def check():
            rc = child.poll()
            return (None, "running") if rc is None else (OK if rc == 0 else FAILED, "exit %d" % rc)

        try:
            code, note = wait(check, timeout, every, stall, lambda: size_of(log))
        finally:
            if child.poll() is None:  # our own child and what it started
                if os.name == "nt":
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(child.pid)],
                                   capture_output=True, creationflags=HIDDEN)
                else:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass  # it ended between the two lines
                child.wait()
    show(log, tail)
    return code, "%s, full output: %s" % (note, log)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group()
    what.add_argument("--pr", type=int)
    what.add_argument("--file")
    what.add_argument("--pid", type=int)
    ap.add_argument("--log", help="with --pid: the job's log, used by --stall and shown at the end")
    ap.add_argument("--timeout", type=float, default=3600, help="seconds (default 3600)")
    ap.add_argument("--stall", type=float, default=0, help="minutes without new output (command or --log)")
    ap.add_argument("--every", type=float, default=0, help="seconds between looks (default 5, --pr 60)")
    ap.add_argument("--tail", type=int, default=15)
    ap.add_argument("cmd", nargs="*")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # Thai in a log must not crash a cp1252 pipe
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    every = a.every or (60 if a.pr else 5)
    stall = a.stall * 60
    if bool(a.cmd) == bool(a.pr or a.file or a.pid):
        ap.error("give one of: a command after --, --pr, --file, --pid")
    if stall and (a.pr or a.file or (a.pid and not a.log)):
        ap.error("--stall needs a command, or --pid with --log")
    if a.cmd:
        code, note = run(a.cmd, a.timeout, every, stall, a.tail)
    elif a.pr:
        code, note = wait(lambda: pr_state(a.pr), a.timeout, every)
    elif a.file:
        code, note = wait(lambda: file_state(a.file), a.timeout, every)
    else:
        code, note = wait(lambda: (None, "running") if alive(a.pid) else (OK, "process ended"),
                          a.timeout, every, stall, lambda: size_of(a.log) if a.log else None)
        if a.log and Path(a.log).exists():
            show(a.log, a.tail)
    print("WAIT %s: %s" % (("OK", "FAILED", "TIMEOUT", "STALLED")[code], note))
    return code


if __name__ == "__main__":
    sys.exit(main())
