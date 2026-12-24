"""One deploy test from start to end: room on the PC, a copy of the clean Windows, the steps of the chosen level, the verdict."""
import json
import re
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

from .guest import Guest
from .heartbeat import Heartbeat, disk_bytes
from .vbox import Problem


def diff_state(before, after, noise):
    """(new lines, lines that are gone), without what Windows itself changes."""
    pats = [re.compile(p, re.I) for p in noise]
    keep = lambda s: not any(p.search(s) for p in pats)                # noqa: E731
    return sorted(x for x in set(after) - set(before) if keep(x)), sorted(x for x in set(before) - set(after) if keep(x))


class Host:
    """What this PC has to spare (a test swaps it)."""

    def free_mb(self):
        import ctypes

        class MEM(ctypes.Structure):
            _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "avail", "tp", "ap", "tv", "av", "ae")]
        m = MEM()
        m.n = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.avail // 1048576

    def free_gb(self, folder):
        return shutil.disk_usage(str(folder)).free / 1073741824.0

    def branch_head(self, repo, ref):
        """The commit a branch is on at GitHub: the raw file of a commit is never an old cached copy."""
        for wait in (5, 15, 0):                               # a dropped connection is not a missing branch (first real run, 2026-12-03)
            p = subprocess.run(["git", "ls-remote", "https://github.com/%s.git" % repo, "refs/heads/" + ref], capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if p.returncode == 0:
                break
            time.sleep(wait)
        else:
            raise Problem("GitHub could not be reached: %s" % p.stderr.strip()[-200:])
        sha = p.stdout.split()[0] if p.stdout.split() else ""
        if not sha:
            raise Problem("The branch '%s' is not on GitHub. The test PC installs from there like a customer, so push it first." % ref)
        return sha


class DeployTest:
    def __init__(self, cfg, code_dir, out, vbox, host=None, say=print, sleep=time.sleep, clock=time.time, beat_thread=False, beat_every=300):
        self.cfg, self.code_dir, self.out, self.vbox, self.host, self.say = cfg, Path(code_dir), Path(out), vbox, host or Host(), say
        self.sleep, self.clock = sleep, clock
        self.beat_thread, self.beat_every, self.disk_dir, self.beat = beat_thread, beat_every, None, None

    # ---- is there room ---------------------------------------------------------------------------------
    def memory(self, want=0):
        """MB for the VM: the wanted size, less when the PC is short, a plain refusal below the minimum."""
        v = self.cfg["vmSettings"]
        want = want or v["memoryMB"]
        room = self.host.free_mb() - v["hostKeepFreeMB"]
        if room < v["minMemoryMB"]:
            running = [n for n in self.vbox.vms("runningvms")]
            raise Problem("Not enough free memory: the test needs %.1f GB and %.1f GB can be used now.%s" % (
                v["minMemoryMB"] / 1024, max(0, room) / 1024, " Running VMs: %s." % ", ".join(running) if running else " Close some programs."))
        return min(want, room // 256 * 256)

    def ready(self, level, memory=0):
        folder = self.vbox.base_ready()
        hung = self.vbox.stuck()
        if hung:
            raise Problem("VirtualBox's background service hangs (it can no longer read %s). Close every VM (Save the machine state keeps "
                          "its work) and all VirtualBox windows, wait a minute, then run: python tools/deploy_qc.py clean" % ", ".join(hung))
        login = self.vbox.login(self.code_dir, folder)
        need, free = self.cfg["vmSettings"]["diskGB"].get(level, 45), self.host.free_gb(folder)
        if free < need:
            raise Problem("Not enough disk for the test VM: %d GB needed on %s, %d GB free." % (need, folder.anchor, free))
        return folder, login, self.memory(memory)

    # ---- one run -----------------------------------------------------------------------------------------
    def run(self, level="quick", profile="auto", ref="main", steps=None, memory=0, cpus=0, keep=False, show=False):
        lv = self.cfg["levels"][level]
        steps = steps or lv["steps"]
        result = {"when": datetime.now().isoformat(timespec="seconds"), "level": level, "profile": profile, "ref": ref, "steps": [], "ok": False}
        self.out.mkdir(parents=True, exist_ok=True)
        name, made = self.cfg["clonePrefix"] + datetime.now().strftime("%m%d-%H%M%S"), False
        t0 = self.clock()
        try:
            folder, login, mb = self.ready(level, memory)
            sha = self.host.branch_head(self.cfg["repo"], ref)
            result.update(commit=sha, memoryMB=mb, vm=name)
            self.say("Test PC: %s, %.1f GB memory, %s version %s" % (name, mb / 1024, ref, sha[:8]))
            made = True
            self.disk_dir = folder.parent / name
            self.vbox.clone(name, str(folder.parent), mb, cpus or self.cfg["vmSettings"]["cpus"])
            self.vbox.start(name, show)
            g = Guest(self.vbox, name, login, self.out, self.say, self.sleep, self.clock)
            self.say("Waiting for Windows ...")
            g.wait_desktop()
            raw = "https://raw.githubusercontent.com/%s/%s/" % (self.cfg["repo"], sha)
            env = {"MICE_ROOT": self.cfg["root"], "MICE_BRANCH": ref, "MICE_PROFILE": profile, "MICE_ARGS": lv["args"]}
            if lv.get("optional"):
                env["MICE_OPTIONAL"] = lv["optional"]
            g.put({"root": self.cfg["root"], "port": self.cfg["port"], "hubWaitSeconds": 300, "installUrl": raw + "install.ps1",
                   "uninstallUrl": raw + "uninstall.ps1", "env": env})
            g.take_rights()
            before = g.phase("baseline", "00_baseline", 10, shot=False)
            result["windows"] = before.get("windows", "")
            for n, step in enumerate(steps, 1):
                self.say("%d/%d %s ..." % (n, len(steps), step))
                r = self.step(g, step, "%02d_%s" % (n, step), lv["minutes"], before["state"])
                result["steps"].append(r)
                self.say("    %s" % ("ok" if r["ok"] else "PROBLEM: " + "; ".join(r["problems"])[:600]))
                if not r["ok"] and step in ("install", "reboot"):
                    self.say("    the later steps need this one, stopping here")
                    break
            result["ok"] = len(result["steps"]) == len(steps) and all(r["ok"] for r in result["steps"])
        except Problem as e:
            result["problem"] = str(e)
            self.say("PROBLEM: %s" % e)
            if made and self.vbox.screenshot(name, str(self.out / "problem.png")):
                self.say("    picture of its screen: %s" % (self.out / "problem.png"))
        finally:
            result["minutes"] = round((self.clock() - t0) / 60, 1)
            if made and name in self.vbox.vms():
                if keep:
                    self.say("The test PC is kept: %s (remove it: python tools/deploy_qc.py clean)" % name)
                else:
                    try:
                        self.vbox.delete(name)
                    except Problem as e:
                        self.say("PROBLEM: %s" % e)
            (self.out / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
        return result

    def step(self, g, step, name, minutes, before):
        """One step, with a progress line every few minutes while it runs (information only, never touches the guest)."""
        self.beat = Heartbeat(self.say, self.clock, lambda: disk_bytes(self.disk_dir) if self.disk_dir else None, step, self.beat_every)
        if not self.beat_thread:
            return self._step(g, step, name, minutes, before)
        with self.beat.watch():
            return self._step(g, step, name, minutes, before)

    def _step(self, g, step, name, minutes, before):
        t = self.clock()
        if step == "reboot":
            g.reboot()
            r = {"ok": True, "problems": []}
        elif step == "bootcheck":
            r = g.phase("nosignin", name, 10, shot=False)
            if r["ok"]:
                seen = g.boot_without_signin(self.cfg["port"])
                bad = ([] if seen.get("hub") else ["the hub does not answer before anybody signs in %s" % seen.get("error", "")]) + \
                      (["somebody was signed in, so this look proves nothing"] if seen.get("user") or seen.get("desktops") else [])
                r = {"ok": not bad, "seen": seen, "problems": bad}
        elif step == "leftovers":
            # Windows finishes some uninstallers a moment later: a thing is a leftover when it is still there at the second look
            for look in (1, 2):
                new, gone = diff_state(before, g.phase("state", "%s%d" % (name, look), 10, shot=False)["state"], self.cfg["windowsNoise"])
                if not new and not gone:
                    break
                self.sleep(60 if look == 1 else 0)
            r = {"ok": not new and not gone, "new": new, "gone": gone,
                 "problems": ["left on the PC: " + x for x in new] + ["missing afterwards: " + x for x in gone]}
        else:
            r = g.phase({"repeat": "install"}.get(step, step), name, minutes)
        r.update(step=step, minutes=round((self.clock() - t) / 60, 1))
        return r
