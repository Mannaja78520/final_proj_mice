"""Talks to the Windows inside the test VM: copy a file in or out, start one phase of guest.ps1, wait for its answer.

A phase runs from a scheduled task on the signed-in desktop, so the installer meets what a person has (a real window,
a Desktop folder, the same rights as after pressing Yes) and keeps running when the connection drops. The host only
asks "is the .done file there yet?" now and then."""
import base64
import json
import os
import time
from pathlib import Path

from .vbox import Problem

HERE = Path(__file__).resolve().parent
# A task the signed-in person may make without administrator rights; it asks for them once (the "Yes" window).
ASK = ("$a = New-ScheduledTaskAction -Execute powershell.exe -Argument '-NoProfile -ExecutionPolicy Bypass -File C:\\qc\\guest.ps1 -Phase elevate -Name 00_ask'; "
       "Register-ScheduledTask -TaskName miceqc0 -Action $a -Principal (New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive) -Force -ErrorAction Stop | Out-Null; "
       "Start-ScheduledTask -TaskName miceqc0 -ErrorAction Stop; 'asked'")
NEXT = "[IO.File]::WriteAllText('C:\\qc\\next.json', '%s'); Start-ScheduledTask -TaskName miceqc -ErrorAction Stop; 'started'"
ALT_Y, LEFT_ENTER = ("38", "15", "95", "b8"), ("e0", "4b", "e0", "cb", "1c", "9c")      # keyboard codes: Alt+Y (English), or Left then Enter
CTRL = ("1d", "9d")                                          # harmless PS/2 Left Ctrl tap: breaks VirtualBox 7.2 NEM vCPU spinlock freezes without triggering Sticky Keys (2026-12-21)
BOOT = "'boot=' + (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.Ticks"
SESSION_STUCK = ("starting guest session", "VBOX_E_IPRT_ERROR", "WaitForArray", "no answer in")


def boot_id(out):
    """When Windows last started, from what BOOT printed; empty when it is not there."""
    return out.split("boot=")[1].split()[0] if "boot=" in out else ""


class Guest:
    def __init__(self, vbox, vm, login, out, say, sleep=time.sleep, clock=time.time):
        self.vbox, self.vm, self.login, self.out, self.say = vbox, vm, login, Path(out), say
        self.sleep, self.clock = sleep, clock

    def _nudge(self):
        """Wake a Windows 11 guest stuck in a VirtualBox 7.2 NEM vCPU spinlock.
        If the PS/2 queue is full (guest completely frozen), pause+resume breaks the WinHvPlatform deadlock (2026-12-21)."""
        if not self.vbox.keys(self.vm, CTRL):
            self._unfreeze()

    def _unfreeze(self):
        self.say("Test PC froze; pausing and resuming ...")
        self.vbox.call("controlvm", self.vm, "pause", ok=True)
        self.sleep(2)
        self.vbox.call("controlvm", self.vm, "resume", ok=True)

    def _stuck(self, out):
        return any(w in out for w in SESSION_STUCK)

    def _control(self, verb, *args, timeout=60):
        user, password = self.login
        timeout = max(timeout, 180)                          # the first session on a fresh Windows takes minutes; killing VBoxManage early leaves a half-open session that blocks the next one
        for n in range(8):
            worked, out = self.vbox.call("guestcontrol", self.vm, verb, "--username", user, "--password", password, *args, ok=True, timeout=timeout)
            if worked or not self._stuck(out):
                break                                            # a busy test PC answers "current status is: starting" or times out opening the session: it did nothing yet
            self._nudge()                                        # wake a Windows 11 guest frozen in a VirtualBox NEM spinlock before retrying
            if n % 3 == 2:                                       # a frozen guest can still accept the key and stay frozen (run 11, 2026-12-21)
                self._unfreeze()
            self.sleep(15)
        return worked, out

    def ps(self, text, timeout=90):
        code = base64.b64encode(("$ProgressPreference='SilentlyContinue'; " + text).encode("utf-16-le")).decode()      # no quoting rules on the way in
        return self._control("run", "--exe", "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", "--timeout", timeout * 1000,
                             "--wait-stdout", "--wait-stderr", "--", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", code, timeout=timeout + 30)

    def wait_signed_in(self, seconds=600):
        """Windows says (Guest Additions property) that somebody is signed in, before any guestcontrol call.
        Calls made earlier pile up as half-open guest sessions ("current status is: starting") that never finish (2026-12-20)."""
        end, n = self.clock() + seconds, 0
        while self.clock() < end:
            worked, out = self.vbox.call("guestproperty", "get", self.vm, "/VirtualBox/GuestInfo/OS/LoggedInUsersList", ok=True, timeout=30)
            if worked and "No value set" not in out:
                self.sleep(20)                               # the guest-session service needs a moment after the sign-in
                return
            if n % 6 == 5:
                self._nudge()
            n += 1
            self.sleep(5)

    def wait_desktop(self, seconds=900):
        """Signed in, and the desktop program is running (a task 'on the desktop' does nothing before that)."""
        self.wait_signed_in()
        end = self.clock() + seconds
        out = ""
        while self.clock() < end:
            worked, out = self.ps("if ((Get-Process explorer -ErrorAction SilentlyContinue) -and (Test-Path $env:USERPROFILE\\Desktop)) { 'desktop' }", 240)
            if worked and "desktop" in out:
                return
            self.sleep(10)
        raise Problem("Windows in the test VM did not reach its desktop in %d minutes: %s" % (seconds // 60, out.strip()[-300:]))

    def _copy_qc_files(self):
        self.ps("New-Item -ItemType Directory -Force C:\\qc | Out-Null")
        files = [HERE / "guest.ps1"]
        if (self.out / "settings.json").exists():
            files.append(self.out / "settings.json")
        for f in files:
            worked, out = self._control("copyto", "--target-directory", "C:\\qc\\", str(f))
            if not worked:
                return (f.name, out)
        return None

    def put(self, settings):
        (self.out / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
        for attempt in range(2):
            failed = self._copy_qc_files()
            if not failed:
                return
            if attempt == 0 and self._stuck(failed[1]):
                # Early VirtualBox 7.2 NEM freeze right after logon: reset once before anything is installed.
                self.say("Test PC froze while copying setup files; resetting once ...")
                self.vbox.call("controlvm", self.vm, "reset", ok=True)
                self.sleep(10)
                self.wait_desktop()
                continue
            raise Problem("Could not copy %s into the test VM: %s" % (failed[0], failed[1].strip()[-300:]))

    def take_rights(self, seconds=600):
        """Administrator rights for the test's own task, by pressing Yes as a person does. All phases then run without a question."""
        end, out, last_err, reset_done = self.clock() + seconds, "", "", False
        n = 0
        while n < 1000:
            if n % 6 == 0:                                   # the window can be missed while Windows is still busy signing in
                worked, out = self.ps(ASK)
                if not worked:
                    last_err = out
                self.sleep(8)
            self.vbox.keys(self.vm, ALT_Y if n % 2 == 0 else LEFT_ENTER)
            self.sleep(5)
            worked, got = self.ps("if (Test-Path C:\\qc\\00_ready.done) { 'finished' }", 120)
            if worked and "finished" in got:
                return
            if not worked:
                last_err = got
                if not reset_done and self._stuck(got):
                    # Early NEM freeze survived pause/resume before anything is installed (runs 11-12): reset once, restore C:\qc files, and retry.
                    self.say("Test PC still frozen before install; resetting once ...")
                    self.vbox.call("controlvm", self.vm, "reset", ok=True)
                    self.sleep(10)
                    self.wait_desktop()
                    failed = self._copy_qc_files()
                    if failed:
                        raise Problem("Could not restore %s after pre-install reset: %s" % (failed[0], failed[1].strip()[-300:]))
                    reset_done, end, n = True, self.clock() + seconds, 0
                    continue
            if self.clock() > end:
                detail = (last_err or out).strip()[-300:]
                raise Problem("The test PC did not give administrator rights in %d minutes: %s" % (seconds // 60, detail))
            n += 1

    def get(self, name):
        """Copy C:\\qc\\<name> to the result folder; False when it is not there."""
        worked, _ = self._control("copyfrom", "--target-directory", str(self.out) + os.sep, "C:\\qc\\" + name, timeout=120)
        return worked and (self.out / name).exists()

    def phase(self, phase, name, minutes, shot=True):
        """Run one phase to its end and return its answer."""
        boot = self._boot()
        for attempt in range(3):
            worked, out = self.ps(NEXT % json.dumps({"phase": phase, "name": name}))
            if worked and "started" in out:
                break
            self.sleep(10)
        else:
            raise Problem("Could not start '%s' in the test VM: %s" % (phase, out.strip()[-400:]))
        end, wait = self.clock() + minutes * 60, 5
        while self.clock() < end:
            self.sleep(wait)
            wait = min(30, wait + 5)
            self._nudge()                                    # keep the headless VM out of VirtualBox NEM timer spinlocks during long phases
            worked, out = self.ps("if (Test-Path C:\\qc\\%s.done) { 'finished' }; %s" % (name, BOOT), 60)
            if worked and "finished" in out:
                break
            now = boot_id(out) if worked else ""
            if boot and now and now != boot:                 # a blue screen (2026-12-24): the phase died with it and will never answer
                return self._restarted(phase, name)
        else:
            self.vbox.screenshot(self.vm, str(self.out / (name + "_stuck.png")))
            for f in (name + ".log", name + ".install.log"):
                self.get(f)
            return {"phase": phase, "ok": False, "problems": ["not finished after %d minutes (picture: %s_stuck.png)" % (minutes, name)]}
        if shot:
            self.vbox.screenshot(self.vm, str(self.out / (name + ".png")))
        for f in (name + ".log", name + ".install.log"):
            self.get(f)
        if not self.get(name + ".json"):
            raise Problem("'%s' finished but its answer could not be read" % phase)
        return json.loads((self.out / (name + ".json")).read_text(encoding="utf-8-sig"))

    def _restarted(self, phase, name):
        """Windows went down in the middle of a phase: say so now, with what Windows wrote about it."""
        self.wait_desktop()
        _, out = self.ps("Get-WinEvent -FilterHashtable @{LogName='System';Id=1001,6008,1074} -MaxEvents 3 -ErrorAction SilentlyContinue | "
                         "ForEach-Object { 'event ' + $_.Id + ' ' + ($_.Message -replace '\\s+', ' ') }", 120)
        for f in (name + ".log", name + ".install.log"):
            self.get(f)
        told = "; ".join(x.strip()[:200] for x in out.splitlines() if x.startswith("event "))
        return {"phase": phase, "ok": False, "restarted": True,
                "problems": ["the test PC restarted by itself during '%s'%s" % (phase, " (%s)" % told if told else "")]}

    def reboot(self):
        self._restart()
        return self.wait_desktop()

    def boot_without_signin(self, port):
        """Restart to the sign-in screen (phase 'nosignin' was run first): does the hub answer with nobody signed in?
        Returns what the PC showed, then waits for the second restart that brings the desktop back."""
        first = self._restart()
        look = ("$h=''; $end=(Get-Date).AddSeconds(150); do { try { $h=(Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "
                "'http://127.0.0.1:%d/api/version').Content } catch { Start-Sleep 3 } } while (-not $h -and (Get-Date) -lt $end); "
                "'MICE_BOOTCHECK ' + (ConvertTo-Json -Compress @{hub=\"$h\"; user=\"$((Get-CimInstance Win32_ComputerSystem).UserName)\"; "
                "desktops=@(Get-Process explorer -ErrorAction SilentlyContinue).Count})" % port)
        worked, out = self.ps(look, 200)
        line = out.split("MICE_BOOTCHECK ", 1)[1].splitlines()[0] if "MICE_BOOTCHECK " in out else ""
        try:
            seen = json.loads(line)
        except ValueError:                               # nothing came back, or the answer was cut off
            seen = {"hub": "", "user": "", "desktops": 0, "error": out.strip()[-300:]}
        self.say("Seen before sign-in: %s" % json.dumps(seen))     # kept even when the next restart hangs
        # 'nosignin' restarts again by itself 10 minutes after this start and turns sign-in back on
        self._wait_new_boot(first, 1500, 900, "The test PC did not restart back to the desktop after the no-sign-in look")
        self.wait_desktop()
        return seen

    def _restart(self):
        self.ps("Remove-Item C:\\qc\\up.txt -ErrorAction SilentlyContinue; (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.Ticks")
        before = self._boot()
        self.ps("shutdown.exe /r /t 2 /f")
        return self._wait_new_boot(before, 3600, 300, "Windows in the test VM did not come back after the restart")

    def _wait_new_boot(self, before, seconds, reset_after, problem):
        t0, end, reset_done = self.clock(), self.clock() + seconds, False
        while self.clock() < end:
            self._nudge()
            self.sleep(10)
            now = self._boot()
            if now and now != before:
                return now
            if not reset_done and self.clock() - t0 > reset_after:
                # Windows 11 under VirtualBox 7.2 NEM can hang on the final ACPI reset ("Restarting" screen) after stopping services (2026-12-20).
                self.vbox.call("controlvm", self.vm, "reset", ok=True)
                reset_done = True
        raise Problem(problem)

    def _boot(self):
        worked, out = self.ps(BOOT, 60)
        return boot_id(out) if worked else ""
