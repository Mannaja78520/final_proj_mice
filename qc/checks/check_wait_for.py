"""tools/wait_for.py: one call waits for a long job and always ends with a clear result."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import wait_for as W  # noqa: E402

AREA = "tools"
TITLE = "one call waits for a long job and always ends"
SLOW = False


def quiet(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = W.main(list(argv))
    return code, out.getvalue()


def run(t):
    py = sys.executable
    code, text = quiet("--every", "0.1", "--", py, "-c", "print('hello')")
    t.ok(code == W.OK and "hello" in text, "a good command: exit 0 and its last lines", text)
    code, text = quiet("--every", "0.1", "--", py, "-c", "raise SystemExit(7)")
    t.ok(code == W.FAILED and "exit 7" in text, "a failed command is reported as failed", text)
    code, text = quiet("--every", "0.1", "--timeout", "0.5", "--", py, "-c", "import time; time.sleep(30)")
    t.ok(code == W.TIMEOUT, "a hung command ends at the limit", text)
    code, text = quiet("--every", "0.1", "--stall", "0.01", "--", py, "-c", "import time; time.sleep(30)")
    t.ok(code == W.STALLED, "a silent command ends as stalled", text)
    with tempfile.TemporaryDirectory() as tmp:
        done = Path(tmp) / "done.json"
        code, text = quiet("--every", "0.1", "--timeout", "0.3", "--file", str(done))
        t.ok(code == W.TIMEOUT, "a done-file that never comes is not a success", text)
        done.write_text('{"code": 1}', encoding="utf-8")
        code, text = quiet("--every", "0.1", "--file", str(done))
        t.ok(code == W.FAILED, "a done-file with a red code is a failure", text)

    code, text = quiet("--every", "0.1", "--", py, "-c", "import time; print('a'); time.sleep(1)")
    t.ok(code == W.OK, "a command that ends in time is not cut", text)
    with tempfile.TemporaryDirectory() as tmp:
        done = Path(tmp) / "done.json"
        done.write_text('{"code": 0}', encoding="utf-8")
        t.eq(W.file_state(done)[0], W.OK, "a green done-file is a success")
        done.write_text('{"co', encoding="utf-8")
        t.eq(W.file_state(done)[0], None, "a half-written done-file is read again")
    child = subprocess.Popen([py, "-c", "pass"], creationflags=W.HIDDEN)
    child.wait()
    code, text = quiet("--every", "0.1", "--timeout", "5", "--pid", str(child.pid))
    t.ok(code == W.OK, "a process that already ended is not waited for", text)

    with tempfile.TemporaryDirectory() as tmp:
        pidfile = Path(tmp) / "pid"
        job = "import os,sys,time,pathlib; pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)"
        for flag in (("--timeout", "3"), ("--stall", "0.05")):
            quiet("--every", "0.1", *flag, "--", py, "-c", job, str(pidfile))
            t.ok(not W.alive(int(pidfile.read_text())), "the job cut by %s is really killed" % flag[0])
        sleeper = subprocess.Popen([py, "-c", "import time; time.sleep(30)"], creationflags=W.HIDDEN)
        try:
            log = Path(tmp) / "job.log"
            log.write_text("start\n", encoding="utf-8")
            code, text = quiet("--every", "0.1", "--stall", "0.01", "--pid", str(sleeper.pid), "--log", str(log))
            t.ok(code == W.STALLED and "start" in text, "a watched job with a silent log is stalled", text)
            t.ok(sleeper.poll() is None, "and a job it did not start is left running")
            code, text = quiet("--every", "0.1", "--timeout", "0.2", "--tail", "0", "--pid", str(sleeper.pid),
                               "--log", str(log))
            t.ok("start" not in text, "--tail 0 prints no log lines", text)
        finally:
            sleeper.kill()
            sleeper.wait()

    def gh(**pr):
        base = {"state": "OPEN", "mergeStateStatus": "BLOCKED", "statusCheckRollup": None,
                "autoMergeRequest": None, "labels": []}
        base.update(pr)
        reply = subprocess.CompletedProcess([], 0, json.dumps(base), "")
        with mock.patch.object(W.subprocess, "run", return_value=reply):
            return W.pr_state(1)[0]

    t.eq(gh(state="MERGED"), W.OK, "a merged PR is a success")
    t.eq(gh(state="CLOSED"), W.FAILED, "a closed PR is a failure")
    t.eq(gh(), None, "no checks yet: keep waiting")
    t.eq(gh(statusCheckRollup=[{"name": "q", "conclusion": "FAILURE"}]), W.FAILED, "a red check ends the wait")
    green = [{"name": "q", "conclusion": "SUCCESS"}]
    t.eq(gh(statusCheckRollup=green), W.OK, "green and nothing will merge it: stop waiting")
    t.eq(gh(statusCheckRollup=green, labels=[{"name": "auto-merge"}]), None, "green with auto-merge: wait for the merge")
    t.eq(gh(mergeStateStatus="DIRTY"), W.FAILED, "a merge conflict ends the wait")
    with mock.patch.object(W.subprocess, "run", side_effect=subprocess.TimeoutExpired("gh", 60)):
        t.eq(W.pr_state(1)[0], None, "gh that does not answer is asked again")
