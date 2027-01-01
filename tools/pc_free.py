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
import sys
import time
from collections import defaultdict
from pathlib import Path

import polite

USUAL = {"idle_minutes": 5, "gpu_percent": 15, "probe_seconds": 3}
PID = re.compile(r"pid_(\d+)_")
WINDOWS = 4                     # "System": moves graphics memory for other programs, also while our own model loads


class Gpu:
    """Per program: how busy it kept its busiest part of a graphics chip since the last look, in percent."""

    class _Item(ctypes.Structure):
        _fields_ = [("name", ctypes.c_wchar_p), ("status", ctypes.c_ulong), ("value", ctypes.c_double)]

    def __init__(self):
        self.pdh = ctypes.WinDLL("pdh")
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
        if not size.value or self.pdh.PdhGetFormattedCounterArrayW(*args, room):
            raise OSError("the graphics counters cannot be read")
        use = defaultdict(float)
        for item in ctypes.cast(room, ctypes.POINTER(self._Item))[:count.value]:
            pid = int(PID.match(item.name)[1])
            use[pid] = max(use[pid], item.value)
        return use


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
    so one bump of the mouse or one short flash on the screen stops nothing. `port`: a model service that already ran works for us too."""

    def __init__(self, cfg=None, port=None):
        self.port = port
        self.cfg, self.before, self.touched = dict(USUAL, **(cfg or {})), None, False
        self.gpu = Gpu()

    def __call__(self):
        import idle_improve
        idle, ours = polite.user_idle_ms(), family(os.getpid())
        service = self.port and listener(self.port)
        if service:
            ours |= family(service)
        touched, self.touched = self.touched, idle is None or idle < self.cfg["probe_seconds"] * 1000
        now = self.gpu.read()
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
