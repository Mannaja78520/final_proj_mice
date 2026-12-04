"""Stop and update MICE from the hub page (user 2026-12-02: one "MICE Hub" shortcut on the desktop, with Update and Stop
as buttons inside the hub instead of two more icons).

Stop asks the supervisor (the program that keeps the hub running) to end, the same word `supervisor.py --stop`
sends; asking the hub alone to quit would only make the supervisor start it again. Update runs `Update MICE.bat`,
which the one-command installer writes beside the program folder; a hub that was not set up that way has no such
file and is simply not offered the button.

Restart (user 2026-12-04): after the server code on disk changed (a git pull), the running hub is still the old program.
The hub notices, and Restart MICE makes it quit so that the supervisor starts it again. Never a PC reboot."""
import hashlib
import json
import os
import re
import socket
import subprocess
from pathlib import Path


# The server code a running hub holds in memory. Web pages are read from disk, so they need no restart.
CODE = ("main_python/*.py", "tools/registry.py", "tools/jobsched.py")


def code_stamp(root):
    h = hashlib.sha1()
    for pattern in CODE:
        for f in sorted(Path(root).glob(pattern)):
            if not f.name.startswith("_"):
                try:
                    h.update(f.name.encode() + f.read_bytes().replace(b"\r\n", b"\n"))
                except OSError:
                    pass
    return h.hexdigest()


_STARTED = {}


def remember(root):
    """Call once when the hub starts: what the code on disk looked like then."""
    _STARTED[str(root)] = code_stamp(root)


def code_changed(root):
    was = _STARTED.get(str(root))
    return was is not None and code_stamp(root) != was


class Lifecycle:
    def __init__(self, root, hub_port, spawn=subprocess.Popen, connect=socket.create_connection, windows=None):
        self.root, self.hub_port = Path(root), int(hub_port)
        self.spawn, self.connect = spawn, connect
        self.windows = (os.name == "nt") if windows is None else windows        # tests say True

    def lock_port(self):
        """The supervisor's command port: config/supervisor.json, else the hub port minus 2 (as supervisor.py works it out)."""
        try:                                                     # // comments allowed, as supervisor.py reads it
            text = re.sub(r"(?m)^\s*//.*$", "", (self.root / "config" / "supervisor.json").read_text(encoding="utf-8"))
            cfg = json.loads(text)
        except (OSError, ValueError):
            cfg = {}
        return int(cfg.get("lockPort") or (self.hub_port - 2))

    def update_bat(self):
        return self.root.parent / "Update MICE.bat"

    def supervised(self):
        try:
            with self.connect(("127.0.0.1", self.lock_port()), timeout=1):
                return True                                      # connecting alone sends nothing: the supervisor ignores it
        except OSError:
            return False

    def state(self):
        up = self.supervised()
        return {"ok": True, "canStop": up, "canRestart": up, "changed": code_changed(self.root),
                "canUpdate": self.windows and self.update_bat().is_file()}

    def stop(self):
        try:
            with self.connect(("127.0.0.1", self.lock_port()), timeout=3) as c:
                c.sendall(b"STOP")
            return True
        except OSError:
            return False

    def update(self):
        bat = self.update_bat()
        if not self.windows or not bat.is_file():
            return False
        # its own console window, so the person sees the update run and the hub going down under it does not close it
        self.spawn(["cmd", "/c", "start", "MICE update", str(bat)], cwd=str(bat.parent),
                   creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        return True
