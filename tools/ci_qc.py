#!/usr/bin/env python3
"""Full QC of the commit in this folder, on GitHub's machines instead of this PC.

    python tools/ci_qc.py            push HEAD to batch/<sha>, wait for "Full QC", exit 0 green / 1 red
    python tools/ci_qc.py --local    skip GitHub and run the full suite here

tools/batch_land.py runs this as its QC command (config/batch_qc.json). Measured 2026-12-04: about
4 minutes on 9 machines against 15-42 minutes on the PC, with no queue and no load here. When GitHub
cannot answer (no network, no gh, the run never starts or is cancelled) the suite runs here as before: a batch is never
called green without a full run. A red run prints only the failing lines.
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

WORKFLOW = "full-qc.yml"
START_SECS, RUN_SECS, EVERY = 300, 2400, 20


def sh(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode, r.stdout


def failing_lines(log):
    """The "what regressed" lines of every machine's log, without colours and timestamps."""
    out, on = [], False
    for raw in log.splitlines():
        line = re.sub(r"\x1b\[[0-9;]*m", "", raw.split("\t")[-1])
        line = re.sub(r"^\S*T[\d:.]+Z ", "", line)                     # GitHub puts the time before each line
        if line.startswith("what regressed"):
            on = True
        elif on and line.startswith("  - "):
            out.append(line.strip())
        else:
            on = False
    return list(dict.fromkeys(out))


class RemoteQc:
    """None from verdict() means GitHub gave no answer, which is never the same as green."""

    def __init__(self, sh=sh, sleep=time.sleep, clock=time.monotonic, say=print):
        self.sh, self.sleep, self.clock, self.say = sh, sleep, clock, say

    def _run(self, branch, sha):
        code, out = self.sh("gh", "run", "list", "--workflow", WORKFLOW, "--branch", branch, "-L", "5",
                            "--json", "databaseId,headSha,status,conclusion")
        try:
            return next((r for r in json.loads(out) if r["headSha"] == sha), None) if code == 0 else None
        except ValueError:
            return None

    def verdict(self):
        code, sha = self.sh("git", "rev-parse", "HEAD")
        sha = sha.strip()
        if code or not sha:
            return None
        branch = "batch/" + sha[:12]
        if self.sh("git", "push", "-q", "-f", "origin", "HEAD:refs/heads/" + branch)[0]:
            self.say("GitHub did not take the branch")
            return None
        try:
            return self._wait(branch, sha)
        finally:
            self.sh("git", "push", "-q", "origin", ":refs/heads/" + branch)

    def _wait(self, branch, sha):
        t0, run = self.clock(), None
        while self.clock() - t0 < (RUN_SECS if run else START_SECS):
            new = self._run(branch, sha)
            if new and not run:
                self.say("Full QC on GitHub: run %s" % new["databaseId"])
            run = new or run                              # one failed question is not the end of the run
            if run and run["status"] == "completed":
                if run["conclusion"] == "success":
                    return True
                if run["conclusion"] != "failure":        # cancelled, startup_failure, timed_out
                    self.say("the GitHub run ended as %s" % run["conclusion"])
                    return None
                bad = failing_lines(self.sh("gh", "run", "view", str(run["databaseId"]), "--log-failed")[1])
                if not bad:                               # a machine broke before QC could say anything
                    self.say("the GitHub run failed without a QC result")
                    return None
                self.say("\n".join(bad[:20]))
                return False
            self.sleep(EVERY)
        self.say("no result from GitHub in time")
        return None


def main(argv):
    got = None
    if "--local" not in argv:
        # the speech checks that need a Windows voice run here meanwhile (pcOnly in qc/data/qc_speed.json)
        here = subprocess.Popen([sys.executable, str(Path("qc") / "run_qc.py"), "--quiet", "--pc-only"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        got = RemoteQc(say=lambda m: print(m, flush=True)).verdict()
        if here.wait() and got:
            print("The checks that ran on this PC are red.", flush=True)
            got = False
    if got is None:
        print("Running the full QC on this PC.", flush=True)
        return subprocess.run([sys.executable, str(Path("qc") / "run_qc.py"), "--quiet"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
    print("Full QC on GitHub: %s" % ("PASS" if got else "FAIL"), flush=True)
    return 0 if got else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
