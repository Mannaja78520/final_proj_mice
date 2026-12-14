"""Put every password back to its factory value (the double-click "Reset All Passwords").

For the day a customer forgot a password. It runs ON the computer that holds the
app, with administrator rights, and writes an audit line for each reset.

  python tools/reset_passwords.py               the hub and every installed partner app
  python tools/reset_passwords.py --only hub    just these (comma separated)
  python tools/reset_passwords.py --board COM5  one robot module, over its USB cable
  python tools/reset_passwords.py --list        what would be reset, changes nothing
  python tools/reset_passwords.py --yes         no question (for scripts)

A robot module takes the order only on its USB cable ("FACTORY LOGIN"): not over
WiFi, its own hotspot, RS485 or the hub, so a person has to hold the board.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "main_python"))
sys.path.insert(0, str(ROOT / "tools"))

import hub_auth  # noqa: E402
import hub_reset_password  # noqa: E402
import reset_guard  # noqa: E402

CONFIG = ROOT / "config" / "password_reset.json"
BOARD_ORDER = "FACTORY LOGIN"


def targets(config=None):
    return json.loads(Path(config or CONFIG).read_text(encoding="utf-8"))["targets"]


def installed(target, base):
    """-> the app's folder when it is installed on this computer, else None."""
    folder = Path(base) / target["folder"]
    return folder if (folder / target["python"]).is_file() and (folder / target["needs"]).is_file() else None


def save_login(spec, password, code):
    """Keep the new random password where MICE reads this app's login."""
    path = Path(code) / spec["file"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data[spec["key"]] = {"username": spec["username"], "password": password}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def reset_app(target, folder, code=ROOT, out=print):
    """Run the app's own password tool -> True when it worked."""
    piped = hub_auth.DEFAULT_PASSWORD + "\n" if target.get("stdin") == "factory" else None
    try:
        res = subprocess.run([str(folder / target["python"])] + target["args"], cwd=str(folder),
                             input=piped, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=180, env=dict(os.environ, PYTHONUTF8="1"), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        out("    could not run: %s" % e)
        return False
    lines = [x for x in (res.stdout or "").splitlines() if x.strip()]
    if res.returncode:
        for line in (lines + (res.stderr or "").strip().splitlines())[-4:]:
            out("    " + line)
        return False
    for line in lines[-3:]:
        out("    " + line)
    if target.get("saveLogin") and lines:
        save_login(target["saveLogin"], lines[-1].strip(), code)
        out("    Saved for MICE in %s. Write the password down now." % target["saveLogin"]["file"])
    return True


def reset_board(port, out=print, serial_factory=None, wait=10.0, settle=2.0):
    """Send the cable-only order to the module on `port` -> True when it answered OK."""
    if serial_factory is None:
        import serial
        serial_factory = serial.Serial
    ser = serial_factory()
    ser.port, ser.baudrate, ser.timeout = port, 115200, 0.5
    ser.dtr = ser.rts = False                  # opening the cable must not restart the board
    try:
        ser.open()
    except Exception as e:  # noqa: BLE001 - pyserial raises its own types
        out("  %s could not be opened (%s). Close the hub or the serial monitor first." % (port, e))
        return False
    try:
        time.sleep(settle)
        ser.reset_input_buffer()
        ser.write(("\n%s\n" % BOARD_ORDER).encode())
        end = time.time() + wait
        while time.time() < end:
            line = ser.readline().decode("utf-8", "replace").strip()
            if line.startswith("OK factory login"):
                out("  " + line)
                return True
            if line.startswith("ERR"):
                out("  %s - this module's software is too old for the reset: update it first." % line)
                return False
        out("  no answer from %s" % port)
        return False
    finally:
        ser.close()


def main(argv=None, base=None, code=ROOT, config=None, audit_path=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", help="hub and/or app ids, comma separated")
    ap.add_argument("--board", help="serial port of one robot module (USB cable)")
    ap.add_argument("--list", action="store_true", help="show what would be reset")
    ap.add_argument("--yes", action="store_true", help="do not ask first")
    args = ap.parse_args(argv)
    base = Path(base or ROOT.parent)
    apps = targets(config)
    known = ["hub"] + [a["id"] for a in apps]
    wanted = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else (
        [] if args.board else known)
    unknown = [x for x in wanted if x not in known]
    if unknown:
        print("  Unknown: %s. Choose from: %s" % (", ".join(unknown), ", ".join(known)))
        return 2

    plan = []                                   # (id, title, folder or store list)
    for name in wanted:
        if name == "hub":
            stores = hub_reset_password.stores()
            if stores:
                plan.append(("hub", "MICE hub: admin and super_admin", stores))
            else:
                print("  hub: no login file here, it already uses the shipped login")
            continue
        app = next(a for a in apps if a["id"] == name)
        folder = installed(app, base)
        if folder:
            plan.append((name, app["title"], folder))
        else:
            print("  %s: not installed on this computer, skipped" % name)
    if args.board:
        plan.append(("board", "robot module on %s" % args.board, args.board))
    if not plan:
        print("  Nothing to reset.")
        return 0
    print("\n  These passwords go back to the factory value:")
    for _name, title, _where in plan:
        print("    - " + title)
    if args.list:
        return 0
    if reset_guard.refuse_without_admin():
        return 3
    if not args.yes and input("  Type YES to reset: ").strip().upper() != "YES":
        print("  Nothing was changed.")
        return 1

    failed = []
    for name, title, where in plan:
        print("\n  %s" % title)
        try:
            if name == "hub":
                for store in where:
                    hub_reset_password.reset(store)
                ok = True
            elif name == "board":
                ok = reset_board(where)
            else:
                ok = reset_app(next(a for a in apps if a["id"] == name), where, code=code)
        except Exception as e:  # noqa: BLE001 - one broken app must not stop the others
            print("    failed: %s" % e)
            ok = False
        reset_guard.audit("board:%s" % where if name == "board" else name,
                          "reset" if ok else "FAILED", audit_path)
        if not ok:
            failed.append(name)
    print()
    if failed:
        print("  NOT reset: %s (read the lines above)" % ", ".join(failed))
        return 1
    print("  Done. Log in with the factory password and choose a new one at once.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
