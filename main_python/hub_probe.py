"""Which module is on which cable: list the ports, then ask each one.

Moved out of main.py on 2026-09-22 (A26-93, see docs/systems/hub-usb.md).
Nothing here changed in behaviour; main.py imports these names back. The
probe talks only through hub_usb's shared port table, never its own handle.
"""
import json
import re
import sys
import threading
import time
import bus_ids
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutTimeout

from hub_usb import (_drain_to_line_boundary, _flash_ports, _usb_get, _usb_ident,
                     usb_close, usb_in_use)

INFO_BUDGET_S = 8.0     # time the bus scan may spend asking boards for INFO


_ports_cache = {"at": 0.0, "val": []}
_ports_lock = threading.Lock()


def serial_ports_cached(ttl=2.0):
    """serial_ports() at most once per `ttl` seconds: 200 pages polling
    /api/ports each enumerated the OS device list (3.5 s p95, 2026-11-21)."""
    with _ports_lock:
        if time.time() - _ports_cache["at"] > ttl:
            _ports_cache["val"] = serial_ports()
            _ports_cache["at"] = time.time()
        return [dict(p) for p in _ports_cache["val"]]


def serial_ports():
    """USB serial ports on this PC, WITH their device type — so Bluetooth
    phantom ports (which hang for ~40 s when opened) can be skipped up
    front instead of probed. Returns [{"port","desc","bt"}]."""
    out = []
    try:
        from serial.tools import list_ports
        for p in sorted(list_ports.comports(), key=lambda x: x.device):
            desc = (p.description or "") + " " + (p.hwid or "")
            bt = "bluetooth" in desc.lower() or "BTHENUM" in desc
            out.append({"port": p.device, "desc": p.description or "", "bt": bt})
        return out
    except ImportError:
        pass
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DEVICEMAP\SERIALCOMM")
            i = 0
            while True:
                try:
                    name, val, _ = winreg.EnumValue(key, i)
                    out.append({"port": str(val), "desc": str(name),
                                "bt": "BTHENUM" in str(name)})
                    i += 1
                except OSError:
                    break
        except OSError:
            pass
    else:
        import glob
        for p in sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")):
            out.append({"port": p, "desc": "", "bt": False})
    return out


# ---------------- USB / RS485 probing (which module is on which port?) ----
# Opens each port briefly, asks INFO (a module plugged in directly answers
# with its identity + WiFi ip), then broadcasts "#* PING" so every module on
# the RS485 bus behind that port answers too — works both through a module
# (it bridges '#' lines onto the bus) and through a bare USB-RS485 dongle.
def _read_lines(ser, seconds, quiet=0.0, at_least=0.0):
    """Lines for `seconds`, or until the port has been quiet for `quiet`.

    The quiet rule exists for the RS485 census. Modules stagger their answers
    to a broadcast by their own id so the replies do not collide, so the LAST
    board to speak is the one with the highest id - which makes a fixed window
    a limit on which boards exist as far as the hub is concerned. Measured on
    the bench 2026-08-19: a nong with id 67 answered 1344 ms after the
    broadcast, while this waited 0.8 s. It was invisible, and reported no
    error, which reads exactly like an empty bus.

    Waiting for quiet instead means one quick board costs a fifth of a second
    and a high id is still found, up to the cap.
    """
    lines, buf = [], b""
    started = time.time()
    end = started + seconds
    last = started
    while time.time() < end:
        chunk = ser.read(256)
        if not chunk:
            # Quiet only counts AFTER the floor. A quick board answers in 20 ms
            # and the next one may be a second behind it, so stopping at the
            # first silence hears the fast boards and calls the rest absent -
            # which is the bug this whole rule exists to fix, moved rather than
            # removed.
            if (quiet and lines
                    and (time.time() - started) >= at_least
                    and (time.time() - last) >= quiet):
                break
            continue
        last = time.time()
        buf += chunk
        while (chr(10).encode()) in buf:
            ln, buf = buf.split(chr(10).encode(), 1)
            t = ln.decode(errors="replace").strip()
            if t and not t.startswith("["):
                lines.append(t)
    return lines


def _wifi_of(st):
    w = st.get("wifi") or {}
    return {"ip": w.get("ip", ""), "wifi_mode": w.get("mode", "")}


def probe_usb_port(port, full=False):
    """Identify the module on a COM port + every RS485 module behind it.

    While a client is DRIVING that cable (module website open, Nong Studio
    connected) the full probe is skipped: it would hold the port's lock for
    ~1.5 s every round and stutter their commands. The identity is already
    known from the first probe, so the cached answer is returned with
    "inuse": True instead.

    `full` forces the bus census anyway: Studio asks for it once, right after
    its own commands on that cable got no reply (an RS485 adapter, 2026-09-17)."""
    out = {"port": port, "module": None, "rs485": [], "error": ""}
    try:
        import serial  # noqa: F401
    except ImportError:
        out["error"] = "pyserial not installed (pip install pyserial)"
        return out
    light = usb_in_use(port) and not full
    # ONE LOOKUP, not a test and then a read. Another thread pops this key the
    # moment a command changes a board's identity (GROUP, SET NAME) - exactly
    # while `light` is true, which is the only case this path is for - so the
    # test could pass and the read raise KeyError, turning a cached answer into
    # a bare 500. Found 2026-08-21.
    cached = _usb_ident.get(port) if light else None
    if cached is not None:
        cached = dict(cached)
        cached["inuse"] = True
        return cached
    try:
        ent = _usb_get(port)  # shared manager: no conflict with the proxy
    except Exception as e:  # held by an outside program, or not a module
        out["error"] = str(e)
        return out
    close_after = False
    with ent["lock"]:
        ent["last"] = time.time()
        ser = ent["ser"]
        try:
            _drain_to_line_boundary(ser)
            # 1) directly connected module?
            ser.write(b"INFO\n")
            for ln in _read_lines(ser, 0.6):
                if ln.startswith("{"):
                    try:
                        st = json.loads(ln)
                        out["module"] = {"id": st.get("id"), "name": st.get("name"),
                                         "type": st.get("type"),
                                         "group": st.get("group", ""),
                                         # The chip MAC, when the board runs
                                         # firmware new enough to report it.
                                         # Without it the same board found on a
                                         # cable and on WiFi cannot be told to
                                         # be one board - see modules_here.
                                         "chip": st.get("chip", ""),
                                         # "audio" = a speaker (A4-3)
                                         "caps": st.get("caps") or [],
                                         **_wifi_of(st)}
                        break
                    except ValueError:
                        pass
            if light:  # in use: identify only, never hold the cable for a bus census
                out["inuse"] = True
                if out["module"]:
                    _usb_ident[port] = dict(out)
                return out
            # 2) census of the RS485 bus behind this port
            _drain_to_line_boundary(ser)
            ser.write(b"#* PING\n")
            seen = {}
            # 5.4 s is the worst case an OLD board can take: the stagger
            # was id x 20 ms and ids go to 247. It almost never costs
            # that, because the read stops once the bus has been quiet
            # for 300 ms - one board with a low id is a fifth of a
            # second. Current firmware answers id x 6 ms after the ping
            # (BusSlot.h): 1.53 s for id 255, one slot per id, no collisions.
            # 1.6 s floor, then stop when the bus goes quiet, cap 5.4 s.
            #
            # The floor is what makes a late board findable: with the OLD
            # stagger of id x 20 ms it covers every id up to 80, and current
            # firmware answers by 1.53 s whatever the id. The cap is the
            # true worst case, id 247 on old firmware.
            #
            # THE LIMIT, said out loud: a board running old firmware with an id
            # above 80 answers after the floor and may be missed if nothing
            # else is talking. Reflashing it fixes that permanently, because
            # the bounded stagger lands every board inside the floor.
            junk = 0
            for ln in _read_lines(ser, 5.4, quiet=0.3, at_least=1.6):
                m = re.match(r"^@(\d+)\s+PONG\s+(\d+)\s+(.+)\s+(\S+)$", ln)
                if m:
                    seen[int(m.group(1))] = {"id": int(m.group(1)), "name": m.group(3),
                                             "type": m.group(4), "ip": "", "wifi_mode": ""}
                else:
                    junk += 1
            # Wreckage on the wire, or a crowd: ~10 boards share each 10 ms slot
            # on a full bus and destroy each other (qc/lib/bus_sim.py: a plain
            # PING finds 0 of 247). Ask range by range instead (bus_ids.py). It
            # takes ~4 s per 247 ids, so it runs at most once a minute per
            # port; in between, the last answer stands.
            if junk or len(seen) >= 12:
                cached = _bus_census.get(port)
                if not cached or time.time() - cached[0] > 60:
                    def _xr(line, seconds):
                        _drain_to_line_boundary(ser)
                        ser.write((line + "\n").encode())
                        return _read_lines(ser, seconds + 1.0, quiet=0.3, at_least=seconds)
                    cached = (time.time(), bus_ids.BusIds(_xr).census())
                    _bus_census[port] = cached
                for ident, v in cached[1].items():
                    seen.setdefault(ident, {"id": ident, "name": v["name"], "type": v["type"],
                                            "ip": "", "wifi_mode": ""})
            # ask each bus module for its INFO to learn its WiFi ip (for links)
            #
            # THE LIMIT, said out loud: INFO is asked in id order until a time
            # budget (INFO_BUDGET_S) runs out, no longer a count of six
            # (2026-11-21: a bus of 30 boards left 24 with an empty group and
            # chip). A board answers in ~20 ms, so the wait stops at 0.15 s of
            # quiet instead of the whole 0.6 s. Boards past the budget are
            # listed and reachable but read "not linked", as before.
            _info_end = time.time() + INFO_BUDGET_S
            for mid in sorted(seen):
                if time.time() > _info_end:
                    break
                _drain_to_line_boundary(ser)
                ser.write(("#%d INFO\n" % mid).encode())
                for ln in _read_lines(ser, 0.6, quiet=0.15, at_least=0.05):
                    if ln.startswith("@%d {" % mid):
                        try:
                            st = json.loads(ln.split(" ", 1)[1])
                            seen[mid].update(_wifi_of(st))
                            # ...and its chip, from the same answer. A module
                            # behind an RS485 bus is reachable over WiFi too,
                            # so it is exactly a board the hub can meet twice.
                            if st.get("chip"):
                                seen[mid]["chip"] = st["chip"]
                            if st.get("caps"):
                                seen[mid]["caps"] = st["caps"]
                            # ...AND ITS GROUP (A3-5). The Network tab and
                            # /api/allmods have always read this field for bus
                            # boards; nothing ever filled it, so a module
                            # behind the bus read "not linked" however it was
                            # grouped — and ticking it to fix that would send
                            # GROUP to a board that already had one.
                            seen[mid]["group"] = st.get("group", "")
                        except ValueError:
                            pass
                        break
            # Past six boards nobody asked INFO, so those boards have no chip and
            # the hub would name them by id - and ids repeat across buses and
            # clash inside one. CHIPS gets every chip in one pass per range
            # (BusAddr.h). A bus of old firmware just answers nothing here and
            # keeps the old behaviour. Two chips on one id = a duplicate, kept
            # visible on the entry instead of silently merged.
            known = _bus_chips.setdefault(port, {})
            for ident, v in seen.items():          # remembered: chips never change
                if not v.get("chip") and known.get(ident, ("",))[0:1] == (v["name"],):
                    v["chip"] = known[ident][1]
            if len(seen) > 6 and any(not v.get("chip") and not v.get("dupChips")
                                     for v in seen.values()):
                def _xchg(line, seconds):
                    _drain_to_line_boundary(ser)
                    ser.write((line + "\n").encode())
                    return _read_lines(ser, seconds + 1.0, quiet=0.3, at_least=seconds)
                got = bus_ids.BusIds(_xchg, salts=(1,)).chips()
                for ident, chips in got.items():
                    if ident in seen and not seen[ident].get("chip"):
                        if len(chips) == 1:
                            seen[ident]["chip"] = next(iter(chips))
                            known[ident] = (seen[ident]["name"], seen[ident]["chip"])
                        else:
                            seen[ident]["dupChips"] = sorted(chips)
            # A board on its OWN cable answers the broadcast too, so "no
            # direct answer, one board in the census" is ambiguous: it is
            # either an RS485 adapter with one module behind it, or a board
            # whose direct probe was simply missed. Ask it plainly once more -
            # an adapter has nothing to answer with, a board does. Without
            # this, a camera on a plain USB cable was listed as a module on a
            # bus, with an addressed dev string it did not need.
            if not out["module"] and len(seen) == 1:
                _drain_to_line_boundary(ser)
                ser.write(b"INFO" + chr(10).encode())
                for ln in _read_lines(ser, 1.2):
                    if ln.startswith("{"):
                        try:
                            st = json.loads(ln)
                            out["module"] = {"id": st.get("id"),
                                             "name": st.get("name"),
                                             "type": st.get("type"),
                                             "group": st.get("group", ""),
                                             "chip": st.get("chip", ""),
                                             "caps": st.get("caps") or [],
                                             **_wifi_of(st)}
                        except ValueError:
                            pass
                        break
            mod_id = out["module"]["id"] if out["module"] else None
            out["rs485"] = [v for k, v in sorted(seen.items()) if k != mod_id]
            if out["module"] or out["rs485"]:
                _usb_ident[port] = dict(out)   # answer to reuse while in use
            elif not usb_in_use(port):
                close_after = True
        except Exception as e:  # noqa: BLE001
            out["error"] = str(e)
            if "hEvent" in out["error"]:  # pyserial's way of saying "not usable"
                out["error"] = "port not usable (Bluetooth or half-open) — skipped"
            close_after = True
    if close_after:
        usb_close(port)  # close outside ent["lock"] so usb_close can acquire it
    return out


# per port: when the ranged census last ran + what it found; id -> (name, chip)
_bus_census = {}
_bus_chips = {}

_usbscan_lock = threading.Lock()
_usbscan_cache = {"at": 0.0, "usb": []}


def probe_usb_one(port, timeout=8, full=False):
    """Probe a single port with a watchdog (used by the streaming hub UI:
    each port renders the moment IT answers — nobody waits for the slow ones)."""
    ex = ThreadPoolExecutor(max_workers=1)
    f = ex.submit(probe_usb_port, port, full)
    try:
        return f.result(timeout=timeout)
    except FutTimeout:
        return {"port": port, "module": None, "rs485": [],
                "error": "no answer within %d s — skipped" % timeout}
    finally:
        ex.shutdown(wait=False)


# Past the 8 s shelf life, for this long the last answer is returned at once
# and the cables are asked again in the background. Measured 2026-12-01: every
# page poll after 8 s otherwise waited the whole probe (3-5 s on real cables).
USB_SERVE_STALE = 60


def probe_usb_all(force=False):
    at = _usbscan_cache["at"]
    if not force and at and 8 <= time.time() - at < 8 + USB_SERVE_STALE:
        if _usbscan_lock.acquire(blocking=False):      # one probe at a time
            threading.Thread(target=_usb_refresh, name="usb-probe", daemon=True).start()
        return _usbscan_cache["usb"]
    with _usbscan_lock:
        if not force and time.time() - _usbscan_cache["at"] < 8:
            return _usbscan_cache["usb"]
        return _probe_usb_all_locked()


def _usb_refresh():
    """The background probe; the caller already holds _usbscan_lock."""
    try:
        _probe_usb_all_locked()
    except Exception as e:                                      # noqa: BLE001
        print("[hub] background usb probe:", e)
    finally:
        _usbscan_lock.release()


def _probe_usb_all_locked():
    # all NON-Bluetooth ports in parallel (Bluetooth phantom ports are known
    # from the device type and never opened) with a shared watchdog
    infos = serial_ports()
    out = []
    # A port being flashed is not probed: opening it would fight esptool
    # for the cable, and the identity is about to change anyway.
    real = [i["port"] for i in infos
            if not i["bt"] and i["port"] not in _flash_ports]
    for i in infos:
        if i["bt"]:
            out.append({"port": i["port"], "module": None, "rs485": [],
                        "error": "Bluetooth port — skipped", "bt": True})
        elif i["port"] in _flash_ports:
            out.append({"port": i["port"], "module": None, "rs485": [],
                        "error": "being flashed right now", "flashing": True})
    if real:
        ex = ThreadPoolExecutor(max_workers=len(real))
        futs = [(p, ex.submit(probe_usb_port, p)) for p in real]
        # ONE budget for all of them, because they run at the same time -
        # there is a worker per port, so the wall clock is the slowest port
        # and not the sum. What it must cover, measured on four real cables
        # 2026-08-19: an ordinary port answers in about 3 s, and a port with
        # an RS485 bus behind it takes 4.7 s, because the census waits for
        # the bus to go quiet and boards stagger their answers by id.
        #
        # It was 7 s, which was comfortable until the bus census got its
        # floor - then a four-cable bench spent 10.8 s and reported 2 boards
        # of 5, with the bus module among the missing. The ports that lose
        # are simply the ones waited on last, which is why it looked like a
        # bus fault and was not one.
        budget = 20
        deadline = time.time() + budget
        for p, f in futs:
            try:
                out.append(f.result(timeout=max(0.1, deadline - time.time())))
            except FutTimeout:
                out.append({"port": p, "module": None, "rs485": [],
                            "error": "no answer within %d s — skipped. A port "
                                     "with an RS485 bus behind it is the "
                                     "slowest thing here" % budget})
        ex.shutdown(wait=False)
    out.sort(key=lambda u: u["port"])
    _usbscan_cache.update(at=time.time(), usb=out)
    return out
