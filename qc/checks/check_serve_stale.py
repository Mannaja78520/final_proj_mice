"""A page poll never waits for a network, cable or webcam sweep it can answer from memory.

Measured 2026-12-01 (hub alone, cloud box, page polls every 0.5 s for 45 s):
/api/modules p50 1.8 ms but p95 7296 ms, /api/cameras p95 7265 ms. Each list
had a shelf life (modules 10 s, cables 8 s, webcams 60 s) and the first poll
after it ran the WHOLE sweep inside the request: 254 addresses (about 3 s on
the PC), every serial port (3-5 s on real cables, 2026-08-19), one ffmpeg
listing. Other pages waited behind it on the same lock. Starting a show
(hub_api_play) reads the same list, so a show could start seconds late.

The fix: past the shelf life, for a while, the last answer is returned at once
and ONE sweep runs in the background. After it: p95 4.5-7 ms. Nothing found is
lost: the next poll shows the fresh list, and `force` / a cold cache still wait.

This drives the three caches with slow fakes and asserts on timings and on
what the next read returns (not on how the code is written).
"""
import sys
import threading
import time

import qc as F

AREA = "connection"
TITLE = "page polls answer from the last list while the sweep runs behind"
SLOW = False

sys.path.insert(0, str(F.HUB))

SWEEP_S = 0.6          # each fake sweep; a read that waits for it is obvious


def _timed(fn):
    t0 = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t0


def _finder(t):
    import discovery

    calls = []

    class SlowSweep:
        def run(self, probe, my_ip, skip_self=False):
            calls.append(time.time())
            time.sleep(SWEEP_S)
            return [{"ip": "10.9.9.%d" % len(calls), "id": len(calls)}]

    f = discovery.Finder("qc-stale", lambda ip: None, ttl=1.0, sweep=SlowSweep(),
                         serve_stale=30)
    first, _ = _timed(lambda: f.find("10.9.9.1"))
    t.ok(len(calls) == 1 and first and first[0]["id"] == 1,
         "a cold Finder sweeps once and waits for it", "calls=%r got=%r" % (len(calls), first))
    time.sleep(1.1)                                   # past ttl
    got, took = _timed(lambda: f.find("10.9.9.1"))
    t.ok(took < SWEEP_S / 3,
         "past its shelf life a Finder answers at once from the last list",
         "took %.0f ms, the sweep is %.0f ms" % (took * 1000, SWEEP_S * 1000))
    t.ok(got and got[0]["id"] == 1, "that answer is the last list",
         "got %r" % (got,))
    # Many pages at once start ONE background sweep, not one each.
    ths = [threading.Thread(target=f.find, args=("10.9.9.1",)) for _ in range(8)]
    [x.start() for x in ths]
    [x.join() for x in ths]
    time.sleep(SWEEP_S + 0.2)                         # sweep done, still inside ttl
    t.ok(len(calls) == 2, "eight pages at once start one background sweep",
         "sweeps run: %d" % len(calls))
    fresh = f.find("10.9.9.1")
    t.ok(fresh and fresh[0]["id"] == 2, "the next read shows what the background sweep found",
         "got %r" % (fresh,))
    _, took = _timed(lambda: f.find("10.9.9.1", force=True))
    t.ok(took >= SWEEP_S * 0.9 and len(calls) == 3, "force still waits for a real sweep",
         "took %.0f ms, sweeps %d" % (took * 1000, len(calls)))
    # Too old to show: waits, as before.
    f._at = time.time() - 100                         # noqa: SLF001
    _, took = _timed(lambda: f.find("10.9.9.1"))
    t.ok(took >= SWEEP_S * 0.9, "a list older than serve_stale is not shown; the read waits",
         "took %.0f ms" % (took * 1000))

    import main
    for name in ("MODULES", "HUBS"):
        t.ok(getattr(main, name).serve_stale > 0, "the hub's %s serve the last list" % name,
             "serve_stale=%r" % getattr(main, name).serve_stale)


def _usb(t):
    import hub_probe

    calls = []
    real = hub_probe.serial_ports

    def slow_ports():
        calls.append(1)
        time.sleep(SWEEP_S)
        return []

    hub_probe.serial_ports = slow_ports
    try:
        hub_probe._usbscan_cache.update(at=time.time() - 9, usb=[{"port": "QC1"}])  # noqa: SLF001
        got, took = _timed(lambda: hub_probe.probe_usb_all(False))
        t.ok(took < SWEEP_S / 3 and got and got[0]["port"] == "QC1",
             "past 8 s the cable list answers at once from the last probe",
             "took %.0f ms, got %r" % (took * 1000, got))
        time.sleep(SWEEP_S + 0.3)
        t.ok(len(calls) == 1 and hub_probe._usbscan_cache["usb"] == [],  # noqa: SLF001
             "and the cables were probed again in the background", "probes=%d" % len(calls))
    finally:
        hub_probe.serial_ports = real
        hub_probe._usbscan_cache.update(at=0.0, usb=[])  # noqa: SLF001


def _webcams(t):
    import cam_relay

    calls = []
    real = cam_relay.subprocess.run

    class R:
        stdout = b'"QC Cam" (video)\n'
        stderr = b""

    def slow_run(*a, **k):
        calls.append(1)
        time.sleep(SWEEP_S)
        return R()

    cfg = {"list": ["qc-list-webcams"]}
    key = repr(cfg["list"])
    cam_relay.subprocess.run = slow_run
    try:
        cam_relay._found[key] = (time.time() - 61, ["Old Cam"])  # noqa: SLF001
        got, took = _timed(lambda: cam_relay.pc_devices(cfg))
        t.ok(took < SWEEP_S / 3 and got == ["Old Cam"],
             "past its minute the webcam list answers at once",
             "took %.0f ms, got %r" % (took * 1000, got))
        time.sleep(SWEEP_S + 0.3)
        t.ok(cam_relay.pc_devices(cfg) == ["QC Cam"] and len(calls) == 1,
             "and the next read has the fresh webcam list", "calls=%d" % len(calls))
        # "No webcam" is remembered only briefly: a camera plugged in shows up.
        cam_relay._found[key] = (time.time() - 6, [])  # noqa: SLF001
        calls.clear()
        got = cam_relay.pc_devices(cfg)
        time.sleep(SWEEP_S + 0.3)
        t.ok(cam_relay.pc_devices(cfg) == ["QC Cam"],
             "a remembered 'no webcam' is re-read within seconds", "got %r" % (got,))
    finally:
        cam_relay.subprocess.run = real
        cam_relay._found.pop(key, None)  # noqa: SLF001


def run(t):
    _finder(t)
    _usb(t)
    _webcams(t)
