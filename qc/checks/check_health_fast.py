"""Voice/face health never waits for the slow Windows hardware query.

Regression 2026-12-02 (PR #325): resource_hardware.windows_devices() switched to a
Get-PnpDevice + Win32_PnPSignedDriver query (~7 s on the PC). Capabilities.detect()
ran it on every 30 s snapshot inside Brain.health(), so health took 7.34 s, the hub
dropped the socket (WinError 10053) and 8 voice/face-photo full-QC tests failed.
Fix: DeviceCache keeps the rows in memory + .local/hardware/devices.json for
`inventoryCacheSeconds`; status paths call it with wait=False (stale rows now,
refresh in the background). A slow fake reader proves both halves.
"""
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "hub"
TITLE = "Health answers fast while the hardware query is slow"
SLOW = False

GPU = {"DeviceName": "NVIDIA GeForce RTX 4060", "DeviceClass": "DISPLAY", "DriverVersion": "1"}


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    import resource_hardware as hw

    calls = []

    def slow_read():
        calls.append(1)
        time.sleep(1.5)
        return [GPU]

    with tempfile.TemporaryDirectory() as work:
        disk = Path(work) / "devices.json"
        cache = hw.DeviceCache(slow_read, disk, ttl=3600)
        # no nvidia-smi: on a laptop with a sleeping GPU the real one takes over 1 s
        with patch.object(hw, "DEVICES", cache), patch.object(hw.shutil, "which", return_value=None):
            start = time.monotonic()
            got = hw.Capabilities().snapshot()
            took = time.monotonic() - start
            t.ok(took < 0.5, "health snapshot does not wait for the slow query", "took %.2f s" % took)
            t.ok(isinstance(got.get("adapters"), list), "snapshot still lists adapters", repr(got))
            deadline = time.monotonic() + 5
            while cache._busy and time.monotonic() < deadline:
                time.sleep(0.05)
            names = hw.adapter_names(wait=False)
            t.ok(names == [GPU["DeviceName"]], "background refresh fills the rows", repr(names))
            start = time.monotonic()
            hw.inventory()
            t.ok(time.monotonic() - start < 0.2, "fresh rows are reused, no second query",
                 "%d reads" % len(calls))
        t.ok(len(calls) == 1, "one slow read for many callers", "%d reads" % len(calls))
        again = hw.DeviceCache(slow_read, disk, ttl=3600)
        start = time.monotonic()
        rows = again.rows(wait=False)
        t.ok(rows == [GPU] and time.monotonic() - start < 0.2, "a new process starts from the disk copy",
             repr(rows))
        t.ok(len(calls) == 1, "disk copy avoids the query after a restart", "%d reads" % len(calls))
    # Race found 2026-12-13 (Full QC linux 3): _busy cleared before the disk copy was
    # written, so "refresh done" could still leave no file (about 1 in 4 runs here).
    def short_read():
        time.sleep(0.01)
        return [GPU]

    missing = 0
    with tempfile.TemporaryDirectory() as work:
        for i in range(40):
            disk = Path(work) / ("devices%d.json" % i)
            quick = hw.DeviceCache(short_read, disk, ttl=3600)
            quick.rows(wait=False)
            deadline = time.monotonic() + 5
            while quick._busy and time.monotonic() < deadline:
                time.sleep(0.0005)
            missing += not disk.exists()
    t.ok(missing == 0, "the disk copy is written before the refresh counts as done",
         "%d of 40 refreshes had no file yet" % missing)
    t.ok(hw.load_vendors().get("inventoryCacheSeconds", 0) >= 60, "cache time comes from config/gpu_vendors.json",
         repr(hw.load_vendors().get("inventoryCacheSeconds")))
