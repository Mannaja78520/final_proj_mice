"""The on-demand deploy test: works in its own copy of the clean Windows, always deletes it, and never misses a leftover.

User 2026-12-03: simulate the install in a VM, but only when asked. This check does NOT start a VM: it drives the real
tools/deploy_vm code against a pretend VBoxManage that behaves like the real one (a copy appears in the list, files land
in the result folder). What only a real VM shows is the test itself: python tools/deploy_qc.py run.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

import qc as F

AREA = "tools"
TITLE = "the deploy test uses its own copy of Windows, deletes it, and reports every leftover"

CLEAN = ["program Microsoft Edge", "folder C:\\Windows", "folder C:\\Users\\t", "path C:\\Windows", "power STANDBYIDLE 1800"]


class FakeVBox:
    """VBoxManage with one clean VM, somebody's other VM, and a Windows that answers the phases from `script`."""

    def __init__(self, script=None, desktop=True, hang=(), crash=()):
        self.vms, self.running, self.calls = {"clean", "other"}, {"other"}, []
        self.script, self.desktop, self.hang = script or {}, desktop, hang
        self.files, self.states, self.boots, self.ejected = {}, 0, 1, set()
        self.crash = set(crash)
        self.asked = self.yes = self.locked = self.busy = False

    def answer(self, phase, name):
        a = {"phase": phase, "ok": True, "problems": []}
        if phase in ("baseline", "state"):
            a["state"] = list(CLEAN)
            if phase == "state":
                self.states += 1
                a["state"] = list(self.script.get("after%d" % self.states, self.script.get("after", CLEAN)))
        a.update(self.script.get(phase, {}))
        return a

    def __call__(self, args, timeout):
        self.calls.append(args)
        verb = args[0]
        if verb == "list":
            names = self.vms if args[1] == "vms" else self.running
            return 0, "\n".join('"%s" {%s}' % (n, "0a-" * 4) for n in sorted(names))
        if verb == "showvminfo" and self.locked and args[1].startswith("mice-deploy-"):
            return 1, "error: The machine '%s' is already locked for a session (or being unlocked)" % args[1]
        if verb == "showvminfo":
            disc = "" if args[1] in self.ejected else 'D:/win11.viso'
            return 0, 'CfgFile="%s"\nSnapshotName="snap"\n"SATA-0-0"="disk.vdi"\n"SATA-1-0"="%s"\n' % (str(self.home / "clean" / "clean.vbox").replace("\\", "\\\\"), disc)
        if verb == "storageattach" and args[-1] == "emptydrive":
            self.ejected.add(args[1])
        if verb == "controlvm" and args[2] == "keyboardputscancode":
            self.yes = self.yes or (self.asked and args[3:] == ["38", "15", "95", "b8"])      # Alt+Y on the window that asks
        if verb == "startvm" and args[1] not in self.ejected:
            self.desktop = False                             # what the first real run met: Windows setup starts instead of Windows
        if verb == "clonevm":
            self.vms.add(args[args.index("--name") + 1])
        elif verb == "startvm":
            self.running.add(args[1])
        elif verb == "unregistervm":
            self.vms.discard(args[1])
            self.running.discard(args[1])
        elif verb == "guestcontrol":
            text = base64.b64decode(args[-1]).decode("utf-16-le") if "-EncodedCommand" in args else args[-1]
            if "miceqc0" in text:
                self.asked = True
            if "00_ready" in text:
                return 0, "finished" if self.yes else ""
            if "MICE_BOOTCHECK" in text:
                self.boots += 1                              # the system task restarts it again, back to the desktop
                return 0, "MICE_BOOTCHECK " + json.dumps(self.script.get("boot", {"hub": "v1", "user": "", "desktops": 0}))
            if "explorer" in text and not self.busy:
                self.busy = True                             # the first one is refused while the test PC is busy
                return 1, "VBoxManage.exe: error: Error starting guest session (current status is: starting)"
            if "explorer" in text:
                return (0, "desktop") if self.desktop else (1, "not signed in")
            if "boot=" in text and ".done" not in text:
                return 0, "boot=%d" % self.boots
            if "shutdown.exe" in text:
                self.boots += 1
            m = re.search(r'"phase": "(\w+)", "name": "(\w+)"', text)
            if m:
                self.files[m.group(2) + ".json"] = json.dumps(self.answer(*m.groups()))
                return 0, "started"
            m = re.search(r"Test-Path C:\\qc\\(\w+)\.done", text)
            if m and any(h in m.group(1) for h in self.crash):
                self.crash, self.hang, self.boots = set(), tuple(self.hang) + (m.group(1),), self.boots + 1
            if m:
                return 0, "boot=%d" % self.boots if any(h in m.group(1) for h in self.hang) else "finished"
            if "Get-WinEvent" in text:
                return 0, "event 1001 The computer has rebooted from a bugcheck."
            if args[2] == "copyfrom":
                name = text.rsplit("\\", 1)[-1]
                if name not in self.files:
                    return 1, "no such file"
                if not args[args.index("--target-directory") + 1].endswith(("/", "\\")):
                    return 1, "Destination on the host already exists and is a directory"     # the real one wants the last slash
                (Path(args[args.index("--target-directory") + 1]) / name).write_text(self.files[name], encoding="utf-8")
        return 0, ""


class FakeHost:
    def __init__(self, mb=16000, gb=200):
        self.mb, self.gb = mb, gb

    def free_mb(self):
        return self.mb

    def free_gb(self, folder):
        return self.gb

    def branch_head(self, repo, ref):
        return "c0ffee" * 6


def check_shortcuts(t, guest, install, optional):
    if os.name != "nt":
        return
    script = guest.decode("ascii").split("function Get-ExpectedShortcuts", 1)[1].split("function Run-Logged", 1)[0]
    sc = install["shortcuts"]
    names = [sc["hub"] + ".lnk"]
    if sc.get("network", "").strip():
        names.append(sc["network"].strip() + ".lnk")
    names += [row["name"].strip() + ".lnk" for row in optional["shortcuts"] if row["name"] and row["launcher"]]
    powershell_names = ", ".join("'" + n.replace("'", "''") + "'" for n in names)
    python = sys.executable.replace("'", "''")
    root = str(F.CODE).replace("'", "''")
    driver = "function Get-ExpectedShortcuts" + script + f'''
$ErrorActionPreference = 'Stop'
$expected = @(Get-ExpectedShortcuts '{python}' '{root}')
$valid = @({powershell_names})
if (@(Compare-DesktopShortcuts $valid $expected).Count -ne 0) {{ exit 1 }}
$changed = @($valid | Where-Object {{ $_ -ne $valid[0] }}) + 'Unexpected.lnk'
$issues = @(Compare-DesktopShortcuts $changed $expected)
if ($issues.Count -ne 2 -or $issues -notcontains ('missing shortcut: ' + $valid[0]) -or
    $issues -notcontains 'unexpected shortcut: Unexpected.lnk') {{ exit 2 }}
'SHORTCUT_SET_CHECKED'
'''
    encoded = base64.b64encode(driver.encode("utf-16-le")).decode("ascii")
    r = subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", encoded], capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode == 0 and "SHORTCUT_SET_CHECKED" in r.stdout,
         "VM accepts its configured shortcuts and reports a missing and an extra name", r.stdout + r.stderr)


def check_install_end(t, guest):
    """The install phase believes the installer's own last line, read by the real PowerShell function."""
    if sys.platform != "win32" or not shutil.which("powershell"):
        t.ok(True, "how the install ended is not checked here: no Windows PowerShell")
        return
    body = "function Get-InstallProblem" + guest.decode("ascii").split("function Get-InstallProblem", 1)[1].split("function Run-Logged", 1)[0]
    cases = {"good": "00:49:31 === install ended, code 0 ===",
             "disk": "00:49:31 === install ended, code 1 | hardware: Not enough disk space: needs about 26 GB ===",
             "cut": "00:03:41   Downloading nvidia_cublas-13.6.0.2-py3-none-win_amd64.whl (394.6 MB)"}
    script = body + "".join("\n'%s=' + (Get-InstallProblem @('00:00:01 [1/16] x', '%s'))" % kv for kv in cases.items())
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    r = subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", encoded], capture_output=True, text=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    got = dict(x.split("=", 1) for x in r.stdout.splitlines() if "=" in x)
    t.ok(got.get("good") == "", "an install that ended with code 0 has no problem", r.stdout + r.stderr)
    t.ok("26 GB" in got.get("disk", "") and "code 1" in got.get("disk", ""), "an install that stopped is a failed step and the reason is passed on", r.stdout + r.stderr)
    t.ok("cut off" in got.get("cut", ""), "an install log without its last line was cut off", r.stdout + r.stderr)


def check_on_github(t, real):
    """The same test on GitHub's Windows: only when asked, never on a person's PC, same leftover rule."""
    from deploy_vm import on_github as G
    flow = (F.CODE / ".github" / "workflows" / "install-test.yml").read_text(encoding="utf-8")
    on = flow.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    t.eq(re.findall(r"(?m)^  (\w+):", on), ["workflow_dispatch", "pull_request"], "GitHub's install test starts by hand or by a label on a PR")
    when = flow.split("    if: >-", 1)[1].split("runs-on:", 1)[0]
    t.eq(re.findall(r"label\.name == '([^']+)'", when), ["install-test", "install-test-full"], "only the two exact labels start it")
    t.ok("types: [labeled]" in on and "startsWith" not in when, "a push or another label never starts it")
    t.ok("contents: read" in flow and "secrets." not in flow, "it can only read the repo and gets no secrets")
    t.ok(not G.allowed({}) and not G.allowed({"GITHUB_ACTIONS": "true"}) and not G.allowed({"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "self-hosted"})
         and G.allowed({"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted"}), "it refuses every PC that is not GitHub's own")
    t.eq(G.main({}), 2, "on this PC it stops before it touches anything")
    s = G.settings(real, "quick", "auto", "b/x", "abc")
    t.ok(s["installUrl"].endswith("/abc/install.ps1") and s["env"]["MICE_BRANCH"] == "b/x" and s["env"]["MICE_OPTIONAL"] == "none", "it installs the asked commit with the level's options", repr(s))

    def play(level, **answers):
        asked = []

        def ask(phase, name, minutes):
            asked.append(phase)
            return dict({"ok": True, "problems": [], "state": list(CLEAN)}, **answers.get(phase, {}))
        return G.run_level(real, level, ask, say=lambda s: None, sleep=lambda s: None), asked
    t.ok("ref: ${{ env.INSTALL_SHA }}" in flow, "the test program and the installer come from the same commit")
    r, asked = play("full")
    t.eq([s["step"] for s in r["steps"]], ["install", "check", "repeat", "check", "uninstall", "leftovers"], "without the restart the two checks around it are one")
    t.ok(r["ok"] and r["skipped"] == ["reboot"] and asked.count("install") == 2 and "reboot" not in asked, "full runs every step but the restart, and says so", repr(asked))
    r, asked = play("quick", install={"ok": False, "problems": ["x"]})
    t.ok(not r["ok"] and asked == ["baseline", "install"], "a failed install stops the run and is a failure", repr(asked))
    r, asked = play("quick", state={"state": CLEAN + ["folder C:\\MICE"]})
    t.ok(not r["ok"] and r["steps"][-1]["new"] == ["folder C:\\MICE"] and asked.count("state") == 2, "a leftover is looked at twice and fails the run", repr(r["steps"][-1]))
    fox, made = "folder C:\\Program Files\\Mozilla Firefox", "folder C:\\Users\\r\\AppData\\Local\\Mozilla"
    r, asked = play("quick", baseline={"state": CLEAN + [fox]}, state={"state": CLEAN + [fox, made]})
    t.ok(r["ok"], "the folders of a Firefox that was there before are not a leftover", repr(r["steps"][-1]))
    r, asked = play("quick", state={"state": CLEAN + [made]})
    t.ok(not r["ok"], "without Firefox the same folder is a leftover")
    box, given = Path(tempfile.mkdtemp()), []
    with mock.patch.dict(os.environ, {"PSModulePath": "C:/7/Modules"}):
        G.phase("install", "x", 1, box, lambda *a, **k: given.append(k["env"]))
    t.ok(given and "PSMODULEPATH" not in {k.upper() for k in given[0]}, "the install starts without the module path of PowerShell 7, like on a person's PC")

    def hang(cmd, timeout, **kw):
        raise subprocess.TimeoutExpired(cmd, timeout)
    t.ok(not G.phase("install", "x", 1, box, hang)["ok"] and not G.phase("install", "x", 1, box, lambda *a, **k: None)["ok"], "a step that hangs or gives no answer is a problem, not a pass")
    shutil.rmtree(str(box), ignore_errors=True)


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import registry
    import deploy_qc
    from deploy_vm import session as S
    from deploy_vm import guest as GUEST
    from deploy_vm.vbox import Problem, VBox
    real = registry.load(F.CODE / "config" / "deploy_qc.json")

    # ---- only when asked -------------------------------------------------------------------------------------
    users = [p for pat in ("qc/*.py", "qc/lib/*.py", "qc/checks/*.py", ".github/workflows/*.yml", "main_python/*.py", "main_python/launchers/*.bat", "tools/*.py", "config/*.json")
             for p in F.CODE.glob(pat) if p.name not in ("check_deploy_qc.py", "deploy_qc.py", "deploy_qc.json", "layout.json", "install-test.yml")]
    called = [str(p.relative_to(F.CODE)) for p in users if re.search(r"deploy_qc\.py|import deploy_qc|deploy_vm", p.read_text(encoding="utf-8", errors="replace"))]
    t.ok(not called, "nothing starts the deploy test by itself: not run_qc.py, not CI, not the hub", repr(called))
    check_on_github(t, real)
    guest = (F.CODE / "tools" / "deploy_vm" / "guest.ps1").read_bytes()
    check_install_end(t, guest)
    check_shortcuts(t, guest, registry.load(F.CODE / "config/install.json"),
                    registry.load(F.CODE / "config/install_optional.json"))
    t.ok(all(b < 128 for b in guest), "the script for the test PC is ASCII (Windows PowerShell reads it without a BOM)")
    t.ok(not re.search(rb"(?m)^\s*[^#\r\n]*\bStop-Service\b", guest), "guest.ps1 does not use blocking Stop-Service (can hang take_rights on busy Windows Update)")
    t.ok(b"[Win32.MiceAwake]::SetThreadExecutionState(" in guest, "guest.ps1 keeps the headless VM awake during phases without changing powercfg")
    handled = set(re.findall(r"^\s+'(\w+)' \{", guest.decode("ascii"), re.M)) | {"reboot", "bootcheck", "leftovers", "repeat"}
    steps = {s for v in real["levels"].values() for s in v["steps"]}
    t.ok(steps <= handled, "every step in config/deploy_qc.json is something the code can do", repr(steps - handled))
    t.ok(all(v["steps"][-2:] == ["uninstall", "leftovers"] for v in real["levels"].values()), "every level ends with the uninstall and the look for leftovers")

    # ---- what counts as a leftover: the Windows noise list must not hide ours --------------------------------------
    ours = ["folder C:\\Mice", "folder C:\\Users\\mice\\.cache", "folder C:\\Users\\mice\\.insightface", "folder C:\\Users\\mice\\.ssh", "task MICE Hub",
            "folder C:\\Users\\mice\\AppData\\Local\\MICE", "folder C:\\Users\\mice\\AppData\\Local\\pip", "folder C:\\Users\\mice\\AppData\\Local\\npm-cache",
            "folder C:\\Users\\mice\\AppData\\Local\\Programs\\Python", "folder C:\\Program Files\\Git", "program Git", "program Python 3.13.12 (64-bit)",
            "program Microsoft Visual C++ 2015-2022 Redistributable (x64)", "shortcut C:\\Users\\mice\\Desktop\\MICE Hub.lnk", "power STANDBYIDLE 0",
            "path C:\\Mice\\mice_system\\.local\\node", "firewall C:\\Mice\\mice_system\\.local\\venv\\Scripts\\python.exe", "service MiceHub", "variable MICE_ROOT",
            "folder C:\\Users\\mice\\Documents\\MICE-backup-20261203"]
    new, gone = S.diff_state(CLEAN, CLEAN + ours, real["windowsNoise"])
    t.ok(set(new) == set(ours) and not gone, "every kind of thing an installer leaves is reported, none is taken for Windows' own noise", repr(set(ours) - set(new)))
    new, gone = S.diff_state(CLEAN, CLEAN + ["folder C:\\Users\\m\\AppData\\Local\\Temp", "task OneDrive Reporting Task-S-1"], real["windowsNoise"])
    t.ok(not new, "what Windows makes by itself is not a leftover", repr(new))

    box = Path(tempfile.mkdtemp(prefix="qc_deploy_"))
    cfg = json.loads(json.dumps(real))
    cfg.update(vboxmanage=[], base={"vm": "clean", "snapshot": "snap"})
    (box / "clean").mkdir()
    (box / "code" / ".local").mkdir(parents=True)
    secret = "pw-9f3k"
    (box / "clean" / "Unattended-x-autounattend.xml").write_text(
        '<?xml version="1.0"?><u xmlns="urn:x"><AutoLogon><Password><Value>%s</Value></Password><Enabled>true</Enabled><Username>tester</Username></AutoLogon></u>' % secret)

    class Clock:
        now = 0.0

        def sleep(self, s):
            self.now += s

        def time(self):
            return self.now

    def go(name, fake=None, host=None, **kw):
        fake = fake or FakeVBox()
        fake.home = box
        clock, said = Clock(), []
        vbox = VBox(cfg, run=fake)
        vbox.retry = 0                                       # no real VirtualBox, so no real waiting between tries
        test = S.DeployTest(cfg, box / "code", box / name, vbox, host or FakeHost(), said.append, clock.sleep, clock.time)
        return test.run(**kw), fake, "\n".join(said)

    def untouched(fake):
        """Only copies are changed; the clean VM is read and cloned, somebody else's VM is not even named."""
        wrote = [c for c in fake.calls if c[0] not in ("list", "showvminfo", "clonevm", "guestproperty") and not c[1].startswith(cfg["clonePrefix"])]
        return not wrote and not any("other" in c for c in fake.calls) and fake.vms == {"clean", "other"} and fake.running == {"other"}

    # ---- runs --------------------------------------------------------------------------------------------------------
    for level in real["levels"]:
        r, fake, said = go("ok_" + level, level=level, profile="cpu", ref="b/x")
        t.ok(r["ok"] and [s["step"] for s in r["steps"]] == real["levels"][level]["steps"], "%s: all its steps run in order and pass on a PC that comes back clean" % level, said + json.dumps(r)[:800])
        t.ok(untouched(fake), "%s: the copy is deleted, the clean VM and other people's VMs are left alone" % level, repr((fake.vms, fake.running)))
    for seen, why in (({"hub": "", "user": "", "desktops": 0}, "does not answer"), ({"hub": "v1", "user": "PC\\me", "desktops": 1}, "proves nothing")):
        r, fake, said = go("boot_" + why[:4].strip(), FakeVBox({"boot": seen}), level="boot", profile="cpu", ref="b/x")
        t.ok(not r["ok"] and why in said, "boot level fails when the start-up look shows: " + why, said[-800:])
    clone = next(c for c in fake.calls if c[0] == "clonevm")
    t.ok("link" in clone and clone[clone.index("--snapshot") + 1] == "snap", "the copy is a linked clone of the clean snapshot (seconds, not 20 GB)", repr(clone))
    mod = next(c for c in fake.calls if c[0] == "modifyvm")
    t.ok("--graphicscontroller" in mod and mod[mod.index("--graphicscontroller") + 1] == "vboxsvga",
         "the Windows copy uses vboxsvga (not Linux vmsvga, which freezes Windows 11 at display idle)", repr(mod))
    t.ok(any(c[0] == "controlvm" and c[2] == "keyboardputscancode" and c[3:] == ["1d", "9d"] for c in fake.calls),
         "guest control nudges the VM with a harmless Left Ctrl keystroke on session retry / phase polling to break VirtualBox NEM freezes")

    class Frozen:                                            # takes every key, but opens no session until pause + resume (run 11)
        calls, awake = [], False

        def keys(self, vm, codes):
            return True

        def call(self, *a, **kw):
            self.calls.append(a)
            self.awake = self.awake or (a[0] == "controlvm" and a[2] == "resume")
            return (True, "") if a[0] != "guestcontrol" or self.awake else (False, "Error starting guest session (current status is: starting)")

    stuck, said_unfreeze = Frozen(), []
    worked, _ = GUEST.Guest(stuck, "vm", ("u", "p"), box, said_unfreeze.append, lambda s: None).ps("'x'")
    t.ok(worked and [c[2] for c in stuck.calls if c[0] == "controlvm"] == ["pause", "resume"] and any("pausing and resuming" in s for s in said_unfreeze),
         "a frozen test PC that still takes keys is woken with pause and resume and logs it", repr((stuck.calls, said_unfreeze)))

    class StuckBeforeInstall:                                # stays frozen past pause/resume in take_rights until reset (runs 11-12)
        def __init__(self):
            self.calls, self.reset_seen, self.copied_after_reset, self.asked_after_reset = [], False, [], False

        def keys(self, vm, codes):
            return True

        def call(self, *a, **kw):
            self.calls.append(a)
            if a[0] == "guestproperty":
                return True, "Value: mice"
            if a[0] == "controlvm" and a[2] == "reset":
                self.reset_seen = True
                return True, ""
            if a[0] == "guestcontrol":
                if a[2] == "copyto" and self.reset_seen:
                    self.copied_after_reset.append(Path(a[-1]).name)
                    return True, ""
                cmd = base64.b64decode(a[-1]).decode("utf-16-le") if "-EncodedCommand" in a else ""
                if not self.reset_seen:
                    if "miceqc0" in cmd:
                        return True, "asked"
                    return False, "VBoxManage.exe: error: VBOX_E_IPRT_ERROR"
                if "explorer" in cmd:
                    return True, "desktop"
                if "miceqc0" in cmd and "guest.ps1" in self.copied_after_reset and "settings.json" in self.copied_after_reset:
                    self.asked_after_reset = True
                    return True, "asked"
                if "00_ready.done" in cmd and self.asked_after_reset:
                    return True, "finished"
            return True, ""

    stuck_dir = box / "stuck_reset"
    stuck_dir.mkdir(exist_ok=True)
    (stuck_dir / "settings.json").write_text("{}", encoding="utf-8")
    hard_stuck, said_reset = StuckBeforeInstall(), []
    GUEST.Guest(hard_stuck, "vm", ("u", "p"), stuck_dir, said_reset.append, lambda s: None).take_rights(seconds=60)
    ctrl = [c[2] for c in hard_stuck.calls if c[0] == "controlvm"]
    t.ok("reset" in ctrl and "pause" in ctrl and any("resetting once" in s for s in said_reset)
         and hard_stuck.copied_after_reset == ["guest.ps1", "settings.json"],
         "take_rights resets once, restores C:\\qc files, and retries when a pre-install freeze survives pause/resume",
         repr((ctrl, hard_stuck.copied_after_reset, said_reset)))
    s = json.loads((box / "ok_full" / "settings.json").read_text())
    t.ok("c0ffee" in s["installUrl"] and s["env"]["MICE_BRANCH"] == "b/x" and s["env"]["MICE_PROFILE"] == "cpu", "the test PC gets exactly the asked version and kind of PC", repr(s))
    t.ok(secret not in "".join(p.read_text(encoding="utf-8", errors="replace") for p in (box / "ok_full").rglob("*") if p.is_file()) and secret not in said,
         "the test PC's password is in no result file")

    r, fake, said = go("left", FakeVBox({"after": CLEAN + ["folder C:\\Mice", "power STANDBYIDLE 0"]}))
    t.ok(not r["ok"] and "left on the PC: folder C:\\Mice" in json.dumps(r["steps"][-1]["problems"]).replace("\\\\", "\\") and untouched(fake), "a leftover makes the test fail and is named", repr(r["steps"][-1]))
    win11_noise = [
        "firewall C:\\Program Files (x86)\\Microsoft\\EdgeWebView\\Application\\159.0.4402.72\\msedgewebview2.exe",
        "firewall C:\\Program Files (x86)\\Microsoft\\Copilot\\Application\\undocked_copilot\\copilotapphost.exe",
        "folder C:\\Users\\mice\\AppData\\Local\\IconCache.db",
        "folder C:\\Users\\mice\\AppData\\Local\\Package Cache",
        "task PlatformExperiencesHelper_Daily",
        "task SoftLandingDeferralTask-{78d31e99-ef34-461a-adf9-0bd24ac6f429}",
        "task SoftLandingTriggerTask-128000000001615609-render-{331daa31-97c1-4a54-8847-754d75ce9a25}",
    ]
    real_left = [
        "folder C:\\Users\\mice\\.ollama",
        "folder C:\\Users\\mice\\AppData\\Local\\MICE",
        "firewall C:\\users\\mice\\appdata\\local\\programs\\python\\python313\\python.exe",
    ]
    r, fake, said = go("win11noise", FakeVBox({"after": CLEAN + win11_noise + real_left}))
    got_new = set(r["steps"][-1]["new"])
    t.ok(got_new == set(real_left), "Win11 26300 OS noise is ignored while real MICE leftovers are still reported", repr(got_new))
    r, fake, said = go("gone", FakeVBox({"after": [x for x in CLEAN if "Users" not in x]}))
    t.ok(not r["ok"] and "missing afterwards: folder C:" in repr(r["steps"][-1]), "a folder that was there before and is gone afterwards fails the test", repr(r["steps"][-1]))
    r, fake, said = go("slow", FakeVBox({"after1": CLEAN + ["program Git"], "after2": CLEAN}))
    t.ok(r["ok"], "an uninstaller that finishes a minute later is not a leftover")
    r, fake, said = go("badinstall", FakeVBox({"install": {"ok": False, "problems": ["no internet"]}}))
    t.ok(not r["ok"] and len(r["steps"]) == 1 and "no internet" in said and untouched(fake), "a failed install stops the run, says why, and the copy is deleted", said)
    r, fake, said = go("badcheck", FakeVBox({"check": {"ok": False, "problems": ["hub does not answer"]}}))
    t.ok(not r["ok"] and len(r["steps"]) == 4, "a failed check still runs the uninstall, so both are known from one run", repr([s["step"] for s in r["steps"]]))
    r, fake, said = go("hang", FakeVBox(hang=("install",)))
    t.ok(not r["ok"] and "not finished after" in said and any(c[0] == "controlvm" and c[2] == "screenshotpng" for c in fake.calls) and untouched(fake),
         "an install that hangs ends at the time limit with a picture of the screen", said)
    r, fake, said = go("bluescreen", FakeVBox(crash=("install",)))
    t.ok(not r["ok"] and len(r["steps"]) == 1 and "restarted by itself during 'install'" in said and "bugcheck" in said and r["steps"][0]["minutes"] < 10
         and untouched(fake), "a test PC that goes down in the middle of the install is noticed at once and said, not waited out", said)
    r, fake, said = go("nologin", FakeVBox(desktop=False))
    t.ok(not r["ok"] and "desktop" in r["problem"] and untouched(fake), "a Windows that never signs in ends the run and the copy is deleted", repr(r))
    r, fake, said = go("keep", keep=True)
    t.ok(len(fake.vms) == 3 and "clean" in said, "--keep leaves the copy and says how to remove it", said)
    t.ok(VBox(cfg, run=fake).clones() == [v for v in fake.vms if v.startswith(cfg["clonePrefix"])], "clean finds it again")

    # ---- no room: said before anything is made -------------------------------------------------------------------------------
    r, fake, said = go("noram", host=FakeHost(mb=3000))
    t.ok("memory" in r["problem"] and "other" in r["problem"] and not any(c[0] == "clonevm" for c in fake.calls), "too little memory: refused in plain words, the running VM is named, nothing is made", repr(r))
    r, fake, said = go("lowram", host=FakeHost(mb=real["vmSettings"]["minMemoryMB"] + real["vmSettings"]["hostKeepFreeMB"] + 300))
    got = next(c for c in fake.calls if c[0] == "modifyvm")
    t.ok(r["ok"] and real["vmSettings"]["minMemoryMB"] <= int(got[got.index("--memory") + 1]) < real["vmSettings"]["memoryMB"], "a short PC gives the copy less memory", repr(got))
    r, fake, said = go("nodisk", host=FakeHost(gb=5))
    t.ok("disk" in r["problem"] and not any(c[0] == "clonevm" for c in fake.calls), "too little disk is said before anything is made", repr(r))

    fake = FakeVBox()
    fake.vms.add(cfg["clonePrefix"] + "old")
    fake.locked = True
    r, fake, said = go("stuck", fake)
    t.ok("hangs" in r["problem"] and "Save the machine state" in r["problem"] and not any(c[0] == "clonevm" for c in fake.calls),
         "a VirtualBox that hangs is said in plain words before another copy is made", repr(r))

    # ---- the guards ------------------------------------------------------------------------------------------------------------
    fake = FakeVBox()
    fake.home = box
    for what in ("delete", "start"):
        try:
            getattr(VBox(cfg, run=fake), what)("clean")
            raised = False
        except Problem:
            raised = True
        t.ok(raised and not fake.calls, "%s refuses a VM that is not one of its own copies" % what, repr(fake.calls))
    text = deploy_qc.summary({"ok": False, "level": "quick", "profile": "cpu", "ref": "main", "minutes": 3, "steps": [{"step": "install", "ok": False, "minutes": 1.5, "problems": ["x"]}]})
    t.ok("FAIL" in text and "install" in text and "- x" in text, "the summary names the step and the reason", text)

    # ---- the progress line of a long step (fake clock, fake disk file, no VM) ------------------------------------------------------
    from deploy_vm.heartbeat import Heartbeat, disk_bytes
    disk = box / "copy" / "disk.vdi"
    disk.parent.mkdir()
    disk.write_bytes(b"x" * 1048576)
    clk, lines = Clock(), []
    hb = Heartbeat(lines.append, clk.time, lambda: disk_bytes(disk.parent), "install", 300)
    clk.now = 299
    hb.tick()
    t.ok(not lines, "a short step stays quiet (nothing before 5 minutes)", repr(lines))
    disk.write_bytes(b"x" * 6 * 1048576)
    clk.now = 301
    hb.tick()
    t.ok(len(lines) == 1 and "install" in lines[0] and "5 min" in lines[0] and "+5 MB" in lines[0], "the line appears at 5 minutes with the step, the time and the disk growth", repr(lines))
    clk.now = 400
    hb.tick()
    clk.now = 601
    hb.tick()
    t.ok(len(lines) == 2 and "10 min" in lines[1] and "+0 MB" in lines[1], "then one line about every 5 minutes, not more", repr(lines))
    disk.unlink()
    clk.now = 905
    hb.tick()
    t.ok(len(lines) == 3 and "not readable" in lines[2], "a missing disk file gives a plain line and does not break the step", repr(lines))
    boom = Heartbeat(lines.append, clk.time, lambda: 1 / 0, "install", 300)
    clk.now += 400
    boom.tick()
    t.ok(len(lines) == 4, "a failing size reader is swallowed", repr(lines))
    r, fake, said = go("beat", level="quick", profile="cpu", ref="b/x")
    t.ok(r["ok"] and "still running" not in said, "a normal fast step prints no progress line", said[-300:])
    shutil.rmtree(str(box), ignore_errors=True)
