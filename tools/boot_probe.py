#!/usr/bin/env python3
"""What still works when MICE starts at power-on with nobody signed in (session 0).

    python tools/boot_probe.py            check in this window (the signed-in reference)
    python tools/boot_probe.py --as-boot  check as the boot task would run (Windows asks once to allow it)

--as-boot registers a temporary task with the same sign-in type the boot start uses (S4U), runs it
once, prints both results side by side and removes the task. Nothing else on the PC changes.
Results: .local/boot_probe/<mode>.json
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".local" / "boot_probe"
TASK = "MICE boot probe"


def session_id():
    n = ctypes.c_ulong(0)
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(n))
    return n.value


def cameras(most=4):
    try:
        import cv2
    except ImportError as e:
        return {"error": str(e)}
    found = {}
    for name, api in (("dshow", cv2.CAP_DSHOW), ("msmf", cv2.CAP_MSMF)):
        for i in range(most):
            cap = cv2.VideoCapture(i, api)
            try:
                if cap.isOpened():
                    for _ in range(20):                 # first frames are often black while exposure settles
                        ok, frame = cap.read()
                    # a blocked camera can "open" and then deliver nothing or pure black
                    found["%s %d" % (name, i)] = "%dx%d mean %.0f" % (frame.shape[1], frame.shape[0], frame.mean()) if ok else "opens, no picture"
            finally:
                cap.release()
    return found or "none"


def openvino_devices():
    try:
        import openvino as ov
        core = ov.Core()
        return {d: str(core.get_property(d, "FULL_DEVICE_NAME")) for d in core.available_devices}
    except Exception as e:                      # a missing package or driver is the answer, not a crash
        return {"error": str(e)[:200]}


def cuda():
    try:
        import torch
        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else "not available"
    except Exception as e:
        return "no torch: %s" % str(e)[:100]


def probe():
    return {
        "session": session_id(),
        "cameras": cameras(),
        "openvino": openvino_devices(),
        "cuda": cuda(),
        "speakers": ctypes.windll.winmm.waveOutGetNumDevs(),
        "microphones": ctypes.windll.winmm.waveInGetNumDevs(),
    }


def task_script(exe, script, root):
    q = lambda s: "'" + str(s).replace("'", "''") + "'"           # noqa: E731
    return "\r\n".join([
        "$ErrorActionPreference = 'Stop'",
        "$me = [Security.Principal.WindowsIdentity]::GetCurrent().Name",
        "$act = New-ScheduledTaskAction -Execute %s -Argument %s -WorkingDirectory %s" % (q(exe), q('"%s" --mode boot' % script), q(root)),
        "$pri = New-ScheduledTaskPrincipal -UserId $me -LogonType S4U -RunLevel Limited",
        "Register-ScheduledTask -TaskName %s -Action $act -Principal $pri -Force | Out-Null" % q(TASK),
        "try {",
        "  Start-ScheduledTask -TaskName %s" % q(TASK),
        "  Start-Sleep -Seconds 3",
        "  for ($i = 0; $i -lt 120 -and (Get-ScheduledTask -TaskName %s).State -eq 'Running'; $i++) { Start-Sleep -Seconds 1 }" % q(TASK),
        "} finally { Unregister-ScheduledTask -TaskName %s -Confirm:$false }" % q(TASK),
    ]) + "\r\n"


def run_as_boot():
    sys.path.insert(0, str(ROOT / "tools"))
    from installer import firewall
    result = OUT / "boot.json"
    result.unlink(missing_ok=True)
    ps = OUT / "boot_task.ps1"
    ps.write_text(task_script(sys.executable, Path(__file__).resolve(), ROOT), encoding="utf-8-sig")
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps)] if firewall.is_admin() else firewall.elevate_command(ps)
    code = subprocess.run(cmd).returncode
    for _ in range(10):
        if result.is_file():
            return json.loads(result.read_text(encoding="utf-8"))
        time.sleep(1)
    raise SystemExit("No result (code %d). 9 = Windows was not allowed to make the task." % code)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--as-boot", action="store_true")
    ap.add_argument("--mode", default="signed_in", choices=["signed_in", "boot"])
    a = ap.parse_args(argv)
    if sys.platform != "win32":
        print("Windows only.")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    got = probe()
    (OUT / (a.mode + ".json")).write_text(json.dumps(got, indent=2), encoding="utf-8")
    if sys.stdout:                              # pythonw (the task) has no window to print to
        print("signed in: " + json.dumps(got, indent=2))
    if a.as_boot:
        print("as boot:   " + json.dumps(run_as_boot(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
