"""Is nobody using this PC right now? Background work on the graphics card starts and stops by this answer.

User 2027-01-01: the local model works only while the PC is really free, and stops by itself for a game. All signs are
read from Windows without administrator rights: keyboard and mouse, a game controller, a big QC run, a program that fills the screen, the charger, and how
much every OTHER program works on a graphics chip. The last one also sees a game in a window, the voice,
the face recognition and CAD, without a list of program names.

python tools/pc_free.py      say what keeps the PC busy now
Settings: config/ai_watch.json `local_jobs`.
"""
import ctypes
import os
import re
import struct
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import polite

USUAL = {"idle_minutes": 5, "gpu_percent": 15, "card_free_mb": 10500, "probe_seconds": 3}
PID = re.compile(r"pid_(\d+)_luid_0x\w+?_0x(\w+?)_")
WINDOWS = 4                     # "System": moves graphics memory for other programs, also while our own model loads


def card():
    """Windows' id of the graphics card with the most memory of its own, the one the model runs on, or None."""
    import winreg
    found = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\DirectX") as all_of_them:
        for n in range(winreg.QueryInfoKey(all_of_them)[0]):
            try:
                with winreg.OpenKey(all_of_them, winreg.EnumKey(all_of_them, n)) as one:
                    found.append([winreg.QueryValueEx(one, v)[0] for v in ("DedicatedVideoMemory", "LastSeen", "AdapterLuid")])
            except OSError:
                pass                        # not a card
    return max(found)[2] if found else None


class Gpu:
    """Per program: how busy it kept its busiest part of the model's graphics card since the last look, in percent. Drawing on the
    screen by the other chip (the Claude app itself, 2027-01-02) takes nothing from the model."""

    class _Item(ctypes.Structure):
        _fields_ = [("name", ctypes.c_wchar_p), ("status", ctypes.c_ulong), ("value", ctypes.c_double)]

    def __init__(self):
        self.pdh, self.card = ctypes.WinDLL("pdh"), card()
        self.query, self.counter = ctypes.c_void_p(), ctypes.c_void_p()
        if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.query)) or self.pdh.PdhAddEnglishCounterW(
                self.query, r"\GPU Engine(*)\Utilization Percentage", None, ctypes.byref(self.counter)):
            raise OSError("Windows has no graphics counters")
        self.pdh.PdhCollectQueryData(self.query)             # the first look only sets the start of the time span

    def read(self):
        size, count, kind = ctypes.c_ulong(0), ctypes.c_ulong(0), 0x200        # 0x200 = as a double
        args = self.counter, kind, ctypes.byref(size), ctypes.byref(count)
        self.pdh.PdhCollectQueryData(self.query)
        self.pdh.PdhGetFormattedCounterArrayW(*args, None)
        room = ctypes.create_string_buffer(size.value + 1)
        bad = not size.value or self.pdh.PdhGetFormattedCounterArrayW(*args, room)
        if bad:
            raise OSError("the graphics counters cannot be read (%s)" % ("empty" if bad is True else hex(bad & 0xFFFFFFFF)))
        use = defaultdict(float)
        for item in ctypes.cast(room, ctypes.POINTER(self._Item))[:count.value]:
            pid, chip = PID.match(item.name).groups()
            if self.card is not None and int(chip, 16) != self.card & 0xFFFFFFFF:
                continue
            pid = int(pid)
            use[pid] = max(use[pid], item.value)
        return use


def card_free():
    """Free memory of the graphics card in MB, or None on a PC without an NVIDIA card. A model that waits for work uses no time there, only memory."""
    try:
        return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split()[0])
    except (OSError, ValueError, IndexError):
        return None


def family(pid):
    """This process and everything it started."""
    import psutil
    return {pid} | {c.pid for c in psutil.Process(pid).children(recursive=True)}


def listener(port):
    """The program that answers on this port of the PC, or None."""
    import psutil
    return next((c.pid for c in psutil.net_connections("tcp") if c.status == "LISTEN" and c.laddr.port == port), None)


def program(pid):
    try:
        import psutil
        return psutil.Process(pid).name()
    except Exception:                       # noqa: BLE001 - it has ended, or Windows keeps its name secret
        return "program %s" % pid


def controller():
    """Somebody holds a button, a trigger or a stick of a game controller now. A light game in a window shows no other sign.
    shortcut: only controllers that Windows knows as Xbox ones, upgrade when somebody here plays with another kind."""
    try:
        pads = ctypes.WinDLL("xinput1_4")
    except OSError:
        return False
    now = ctypes.create_string_buffer(16)
    for n in range(4):
        if pads.XInputGetState(n, now) == 0:
            _, buttons, left, right, *sticks = struct.unpack("<IHBB4h", now.raw)
            if buttons or max(left, right) > 30 or max(map(abs, sticks)) > 12000:      # a worn stick rests a little beside the middle
                return True
    return False


def charger():
    """False on battery; True on the charger and on a PC without a battery."""
    class Power(ctypes.Structure):
        _fields_ = [("ac", ctypes.c_ubyte), ("rest", ctypes.c_ubyte * 11)]
    now = Power()
    return not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(now)) or now.ac != 0


class Busy:
    """Call it again and again: the reason why the PC is not free, or ''. Keyboard, mouse and graphics count over two looks,
    so one bump of the mouse, one short flash on the screen or one look that Windows does not answer stops nothing. `port`: a model service that already ran works for us too."""

    def __init__(self, cfg=None, port=None):
        self.port = port
        self.cfg, self.before, self.touched, self.blind = dict(USUAL, **(cfg or {})), None, False, False
        self.gpu = Gpu()

    def __call__(self):
        import idle_improve
        idle, ours = polite.user_idle_ms(), family(os.getpid())
        service = self.port and listener(self.port)
        if service:
            ours |= family(service)
        touched, self.touched = self.touched, idle is None or idle < self.cfg["probe_seconds"] * 1000
        try:
            now = self.gpu.read()
            self.blind = False
        except OSError as e:                # 4 times in the first 2 hours, cause not found
            if self.blind:
                return str(e)
            self.blind, now = True, {}
        before, self.before = self.before, now
        if self.touched and touched:
            return "somebody uses the PC"
        if controller():
            return "somebody uses a game controller"
        if not charger():
            return "the charger is not plugged in"
        if idle_improve.fullscreen():
            return "a program fills the whole screen"
        for pid, percent in now.items():
            if before is not None and pid not in ours and pid != WINDOWS and (percent + before.get(pid, 0)) / 2 > self.cfg["gpu_percent"]:
                return "%s uses the graphics card" % program(pid)
        return tests(ours)


def tests(ours=()):
    """A big QC run of somebody else is on. Two heavy loads at once overheat the laptop until its USB ports lose data (2027-01-02)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "qc" / "lib"))
    import runlock
    now = runlock.holder()
    return "a QC run uses the PC" if now and now.get("pid") not in ours and runlock.pid_alive(now.get("pid")) else ""


def why_not(cfg=None):
    """Why background work must not START now, or ''. Takes three looks, unless the keyboard or a QC run already gives the answer."""
    cfg = dict(USUAL, **(cfg or {}))
    idle = polite.user_idle_ms()
    if idle is None or idle < cfg["idle_minutes"] * 60000:
        return "somebody used the PC in the last %g minutes" % cfg["idle_minutes"]
    if tests():
        return tests()
    free = card_free()
    if free is not None and free < cfg["card_free_mb"]:
        return "another program holds the memory of the graphics card"
    busy = Busy(cfg)
    for _ in range(3):
        time.sleep(1)
        why = busy()
        if why:
            return why
    return ""


if __name__ == "__main__":
    print(why_not() or "free")
    sys.exit(0)
