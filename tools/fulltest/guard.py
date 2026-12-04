"""Is somebody else using the graphics chip? A benchmark taken then measures them, not us (user 2026-12-04: skip above 20 %)."""
import json
import subprocess
import time

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WINDOWS_COUNTER = ("$s=(Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples;"
                   "$s|Group-Object {($_.InstanceName -split '_')[2]}|ForEach-Object{($_.Group|Measure-Object CookedValue -Sum).Sum}|ConvertTo-Json -Compress")


def read_gpu_percent():
    """The busiest graphics chip's use in percent right now, or None when this PC cannot say (then nothing blocks)."""
    best = None
    for cmd in (["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                ["powershell", "-NoProfile", "-Command", WINDOWS_COUNTER]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=25, creationflags=NO_WINDOW).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        try:
            if cmd[0] == "nvidia-smi":
                vals = [float(x) for x in out.split()]
            else:
                got = json.loads(out) if out.strip() else []
                vals = [float(x) for x in (got if isinstance(got, list) else [got])]
        except ValueError:
            continue
        if vals:
            best = max([best or 0.0] + vals)
    return best


class BusyGuard:
    """Waits (a little) for the graphics chip to be quiet. busy_percent = the limit, wait_seconds = how long we are patient."""

    def __init__(self, busy_percent=20, wait_seconds=120, reader=read_gpu_percent, sleep=time.sleep, clock=time.monotonic):
        self.limit, self.wait, self.reader, self.sleep, self.clock = busy_percent, wait_seconds, reader, sleep, clock

    def check(self):
        """(ok, percent): ok False only when a reading above the limit lasted for the whole waiting time."""
        end = self.clock() + self.wait
        pct = self.reader()
        while pct is not None and pct > self.limit and self.clock() < end:
            self.sleep(10)
            pct = self.reader()
        return (pct is None or pct <= self.limit), pct
