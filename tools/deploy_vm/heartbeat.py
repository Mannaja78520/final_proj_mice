"""A plain progress line about every 5 minutes while one deploy-test step runs (user 2026-12-24).

Information only: it reads the size of the test PC's disk files on the host (os.stat), never calls VBoxManage, never opens a
guest session, never raises into the step. The clock and the size function are given, so a check can fake both.
"""
import threading
import time
from pathlib import Path

DISK_SUFFIXES = (".vdi", ".vmdk", ".vhd", ".vhdx")


def disk_bytes(folder):
    """Total size of the disk files under the copy's folder, or None when there are none or they cannot be read."""
    try:
        total, found = 0, False
        for f in Path(folder).rglob("*"):
            if f.suffix.lower() in DISK_SUFFIXES:
                total, found = total + f.stat().st_size, True
        return total if found else None
    except OSError:
        return None


def _mb(n):
    return "%.0f MB" % (n / 1048576.0)


class Heartbeat:
    def __init__(self, say, clock, size, label, every=300):
        self.say, self.clock, self.size, self.label, self.every = say, clock, size, label, every
        self.t0 = clock()
        self.next_at = self.t0 + every
        self.last = self._size()

    def _size(self):
        try:
            return self.size()
        except Exception:                       # a missing or locked file is never the step's problem
            return None

    def tick(self):
        """Print one line when it is due. True when a line was printed."""
        now = self.clock()
        if now < self.next_at:
            return False
        self.next_at = now + self.every
        size = self._size()
        if size is None:
            grown = "disk file not readable"
        elif self.last is None:
            grown = "disk file now %s" % _mb(size)
        else:
            grown = "disk file %s, %+.0f MB since the last line" % (_mb(size), (size - self.last) / 1048576.0)
        if size is not None:
            self.last = size
        try:
            self.say("    still running: %s, %d min so far, %s" % (self.label, (now - self.t0) // 60, grown))
        except Exception:
            return False
        return True

    def watch(self, poll=15):
        """Context manager: a daemon thread ticks while the step runs, and stops with it."""
        return _Watch(self, poll)


class _Watch:
    def __init__(self, beat, poll):
        self.beat, self.poll, self.stop = beat, poll, threading.Event()

    def _loop(self):
        while not self.stop.wait(self.poll):
            try:
                self.beat.tick()
            except Exception:
                pass

    def __enter__(self):
        threading.Thread(target=self._loop, daemon=True, name="deploy-heartbeat").start()
        return self.beat

    def __exit__(self, *a):
        self.stop.set()
        return False
