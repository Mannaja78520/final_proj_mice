#!/usr/bin/env python3
"""What still works when MICE starts at power-on with nobody signed in (session 0).

    python tools/boot_probe.py            check in this window (the signed-in reference)
    python tools/boot_probe.py --as-boot  check as the boot task would run (Windows asks once to allow it)

--as-boot registers a temporary task with the same sign-in type the boot start uses (S4U), runs it
once, prints both results side by side and removes the task. Nothing else on the PC changes.
--sound also plays a 1.5 second tone the way the hub speaks (winsound) and listens with the
microphone and on the loopback input. Only loudness numbers are kept; no recording is saved.
Results: .local/boot_probe/<mode>.json
"""
import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".local" / "boot_probe"
TASK = "MICE boot probe"


def session_id():
    n = ctypes.c_ulong(0)
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(n))
    return n.value


def cameras():
    try:
        import cv2
    except ImportError as e:
        return {"error": str(e)}
    from gemini_guard import PHONE
    names = camera_names()
    if not isinstance(names, list) or not names:
        return {"not opened": "without the camera names a number could be the user's phone (%s)" % names}
    phones = {i for i, n in enumerate(names) if PHONE.search(n)}
    found = {"dshow %d" % i: "a phone, not opened" for i in phones}
    # msmf counts in its own order, so with a phone around its numbers are not safe to open
    for name, api in (("dshow", cv2.CAP_DSHOW), ("msmf", cv2.CAP_MSMF))[:1 if phones else 2]:
        for i in sorted(set(range(len(names))) - phones):      # only a number that has a name
            cap = cv2.VideoCapture(i, api)
            try:
                if cap.isOpened():
                    for _ in range(20):                 # first frames are often black while exposure settles
                        ok, frame = cap.read()
                    # a blocked camera can "open" and then deliver nothing or pure black
                    found["%s %d" % (name, i)] = "%dx%d mean %.0f" % (frame.shape[1], frame.shape[0], frame.mean()) if ok else "opens, no picture"
                    if ok and frame.mean() < 5:
                        # seen on the laptop: the running hub held the camera and a second reader got black frames
                        found["%s %d" % (name, i)] += " BLACK (in use by another program such as the MICE hub, or covered)"
            finally:
                cap.release()
    return found or "none"


def camera_names():
    """Which device each dshow number is. A phone or screen-sharing "virtual camera" also gets a number,
    and shows a black placeholder picture that is easy to mistake for the PC's own camera."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return re.findall(r'"([^"]+)" \((?:video|none)\)', r.stderr)
    except (OSError, subprocess.SubprocessError) as e:
        return "no ffmpeg: %s" % str(e)[:100]


def via_hub(names, base="http://127.0.0.1:8642"):
    """The same cameras as a running MICE hub sees them. A webcam the hub is already reading gives a second
    program black frames, so this is the picture to believe then. Nothing is saved."""
    got = {}
    if not isinstance(names, list) or not names:
        return got
    from gemini_guard import PHONE
    for name in names:
        if "virtual" in name.lower() or PHONE.search(name):
            continue
        try:
            import cv2
            import numpy as np
            with urllib.request.urlopen(base + "/api/dev/cam.jpg?dev=" + urllib.parse.quote("pc:" + name),
                                        timeout=20) as r:
                frame = cv2.imdecode(np.frombuffer(r.read(), np.uint8), cv2.IMREAD_COLOR)
            got[name] = "%dx%d mean %.0f" % (frame.shape[1], frame.shape[0], frame.mean())
        except Exception as e:                  # no hub, no such camera or no package is the answer
            got[name] = "not through a hub: %s" % str(e)[:80]
    return got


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


def sound(rate=16000, hz=1000, seconds=1.5):
    """Play a tone and listen for it: proves speaker and microphone together, not only that they exist."""
    try:
        import wave
        import winsound

        import numpy as np
        import sounddevice as sd
        t = np.arange(int(rate * seconds)) / rate
        tone = OUT / "tone.wav"
        with wave.open(str(tone), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes((np.sin(2 * np.pi * hz * t) * 16000).astype("<i2").tobytes())

        def listen(play, device=None):
            r = int(sd.query_devices(device, "input")["default_samplerate"])
            heard = sd.rec(int(r * seconds), samplerate=r, channels=1, dtype="float32", device=device)
            if play:
                winsound.PlaySound(str(tone), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            sd.wait()
            winsound.PlaySound(None, 0)
            x = heard[int(r * 0.3):, 0]                 # skip the start: the tone begins a moment late
            level = abs(np.dot(x, np.exp(-2j * np.pi * hz * np.arange(len(x)) / r))) * 2 / len(x)
            return float(level), float(np.sqrt((x ** 2).mean()))

        quiet, loud = listen(False), listen(True)
        got = {"mic_signal": round(loud[1], 5), "tone_in_mic": bool(loud[0] > 0.001 and loud[0] > 5 * quiet[0])}
        # Many laptop microphones cancel the PC's own sound, so also listen on the loopback input when there is one.
        for i, d in enumerate(sd.query_devices()):
            if "Stereo Mix" in d["name"] and d["max_input_channels"]:
                got["tone_in_loopback"] = bool(listen(True, i)[0] > 0.001)
                break
        return got
    except Exception as e:                      # no device or no package is the answer
        return {"error": str(e)[:200]}


def probe(with_sound=False):
    names = camera_names()
    direct = cameras()                        # before the hub: it holds a camera 2 s after a look
    got = {
        "session": session_id(),
        "cameras": direct,
        "camera_names": names,
        "cameras_via_hub": via_hub(names),
        "openvino": openvino_devices(),
        "cuda": cuda(),
        "speakers": ctypes.windll.winmm.waveOutGetNumDevs(),
        "microphones": ctypes.windll.winmm.waveInGetNumDevs(),
    }
    if with_sound:
        got["sound"] = sound()
    return got


def task_script(exe, script, root, user, extra=""):
    q = lambda s: "'" + str(s).replace("'", "''") + "'"           # noqa: E731
    return "\r\n".join([
        "$ErrorActionPreference = 'Stop'",
        "$me = %s" % q(user),                   # read before the "Yes" window, which may belong to another account
        "$act = New-ScheduledTaskAction -Execute %s -Argument %s -WorkingDirectory %s" % (q(exe), q('"%s" --mode boot%s' % (script, extra)), q(root)),
        "$pri = New-ScheduledTaskPrincipal -UserId $me -LogonType S4U -RunLevel Limited",
        "Register-ScheduledTask -TaskName %s -Action $act -Principal $pri -Force | Out-Null" % q(TASK),
        "try {",
        "  Start-ScheduledTask -TaskName %s" % q(TASK),
        "  Start-Sleep -Seconds 3",
        "  for ($i = 0; $i -lt 120 -and (Get-ScheduledTask -TaskName %s).State -eq 'Running'; $i++) { Start-Sleep -Seconds 1 }" % q(TASK),
        "} finally { Unregister-ScheduledTask -TaskName %s -Confirm:$false }" % q(TASK),
    ]) + "\r\n"


def run_as_boot(with_sound=False):
    sys.path.insert(0, str(ROOT / "tools"))
    from installer import firewall
    from installer.steps import windows_user
    result = OUT / "boot.json"
    result.unlink(missing_ok=True)
    ps = OUT / "boot_task.ps1"
    ps.write_text(task_script(sys.executable, Path(__file__).resolve(), ROOT, windows_user(),
                              " --sound" if with_sound else ""), encoding="utf-8-sig")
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
    ap.add_argument("--sound", action="store_true", help="also play a short tone and listen for it")
    a = ap.parse_args(argv)
    if sys.platform != "win32":
        print("Windows only.")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    got = probe(a.sound)
    (OUT / (a.mode + ".json")).write_text(json.dumps(got, indent=2), encoding="utf-8")
    if sys.stdout:                              # pythonw (the task) has no window to print to
        print("signed in: " + json.dumps(got, indent=2))
    if a.as_boot:
        print("as boot:   " + json.dumps(run_as_boot(a.sound), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
