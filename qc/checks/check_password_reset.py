"""Reset to the factory passwords: local proof only, audited, never over the network.

Fakes only: partner apps are tiny scripts in a temporary folder and the board is
a fake serial port. No real login file, app or board is touched.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "auth"
TITLE = "reset to factory passwords: local proof only, audited, never over the network"
SLOW = False

SECRET = "N3w-random-pw-xyz"


class FakeCable:
    """A serial port that remembers what was written and answers like a module."""

    def __init__(self, reply):
        self.reply, self.wrote = reply, b""

    def open(self):
        pass

    def close(self):
        pass

    def reset_input_buffer(self):
        pass

    def write(self, data):
        self.wrote += data

    def readline(self):
        return self.reply


def _fake_apps(box):
    """Three installed apps (factory, random, broken) and one that is not installed."""
    exe = Path(sys.executable)
    scripts = {
        "fac": "import sys; open('got.txt','w').write(sys.stdin.readline())",
        "ran": "print('changed. New password (shown once):'); print('%s')" % SECRET,
        "bad": "import sys; print('booth is running'); sys.exit(2)",
    }
    apps = []
    for name, body in scripts.items():
        folder = box / "base" / name
        folder.mkdir(parents=True)
        (folder / "tool.py").write_text(body, encoding="utf-8")
        apps.append({"id": name, "title": name, "folder": name, "python": str(exe),
                     "needs": "tool.py", "args": ["tool.py"]})
    apps[0]["stdin"] = "factory"
    apps[1]["saveLogin"] = {"file": "login.json", "key": "ran", "username": "admin"}
    apps.append({"id": "gone", "title": "gone", "folder": "gone", "python": str(exe),
                 "needs": "tool.py", "args": ["tool.py"]})
    config = box / "apps.json"
    config.write_text(json.dumps({"targets": apps}), encoding="utf-8")
    return config


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    sys.path.insert(0, str(F.CODE / "main_python"))
    import hub_auth
    import hub_reset_password
    import hub_usb
    import reset_guard
    import reset_passwords as R

    box = Path(tempfile.mkdtemp(prefix="qc_pwreset_"))
    real_admin = reset_guard.is_admin
    try:
        config, audit = _fake_apps(box), box / "audit.log"
        kw = dict(base=box / "base", code=box, config=config, audit_path=audit)

        reset_guard.is_admin = lambda: False
        t.eq(R.main(["--yes", "--only", "fac,ran"], **kw), 3, "without administrator rights nothing is reset")
        t.ok(not (box / "base" / "fac" / "got.txt").exists() and not (box / "login.json").exists(),
             "and no app tool was run", "the rights are checked before the first reset")
        store = F.CODE / "main_python" / "qc_not_a_store.json"
        store.write_text("{}", encoding="utf-8")
        try:
            t.eq(hub_reset_password.main(["--yes", "--store", str(store)]), 3,
                 "the hub reset needs the rights for a store inside this folder")
        finally:
            store.unlink()

        reset_guard.is_admin = lambda: True
        t.eq(R.main(["--yes", "--only", "fac,ran,bad,gone"], **kw), 1, "one broken app makes the result a failure")
        t.eq((box / "base" / "fac" / "got.txt").read_text().strip(), hub_auth.DEFAULT_PASSWORD,
             "a factory app is given the shipped password on its input")
        saved = json.loads((box / "login.json").read_text(encoding="utf-8"))
        t.eq(saved["ran"]["password"], SECRET, "a random password is saved where MICE reads the login")
        log = audit.read_text(encoding="utf-8")
        t.ok("target=fac" in log and "target=bad\tresult=FAILED" in log and "target=gone" not in log,
             "the audit has one line for each reset tried", log)
        t.ok("user=" in log and "pc=" in log, "with who and which computer", log)
        t.ok(SECRET not in log and hub_auth.DEFAULT_PASSWORD not in log, "and never a password", log)

        # ---- the module: the cable only ------------------------------------
        cable = FakeCable(b"OK factory login: done\n")
        t.ok(R.reset_board("COMX", serial_factory=lambda: cable, settle=0), "a module that answers OK is reset")
        t.ok(b"\nFACTORY LOGIN\n" in cable.wrote, "the order reached the cable", repr(cable.wrote))
        old = FakeCable(b"ERR unknown command\n")
        t.ok(not R.reset_board("COMX", serial_factory=lambda: old, settle=0),
             "old module software is reported, not called a success")
        for sneaky in ("FACTORY LOGIN", "factory login", "PING\nFACTORY LOGIN", "FACTORY\r LOGIN"):
            try:
                hub_usb._usb_cmd_once("COM_NONE", sneaky)  # noqa: SLF001
                refused = False
            except PermissionError:
                refused = True
            except Exception:  # noqa: BLE001 - it got as far as opening the port
                refused = False
            t.ok(refused, "the hub never passes the order to a cable: %r" % sneaky)
        src = F.CODE / "firmware" / "src"
        t.ok('equalsIgnoreCase("FACTORY LOGIN")' in (src / "main.cpp").read_text(encoding="utf-8"),
             "the module takes the order on its USB port")
        t.ok("FACTORY LOGIN" not in (src / "core" / "CommandRouter.cpp").read_text(encoding="utf-8"),
             "and the router that serves WiFi and RS485 does not know it")
    finally:
        reset_guard.is_admin = real_admin
        shutil.rmtree(box, ignore_errors=True)
