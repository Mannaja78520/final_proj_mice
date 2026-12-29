"""The technician page's answer (GET /api/tech-room): boards, cables, cameras in use
and the latest problems, on one screen. The command room is for the organizer; this is
for whoever fixes things (user 2026-12-24).

It only READS what the hub already knows: the last network and cable search, the camera
claim files, the error reports and the log. The page asks every few seconds, so nothing
here may search, open a port or talk to a board or a camera.
"""
import json
import re
import time

import peers
from hub_modules import board_key

# one line of hub.log worth showing to the person who has to fix it
_BAD = re.compile(r"Traceback|Error\b|Exception\b|\berror:|\bfailed\b|\bFAIL", re.I)
LOG_BYTES = 200_000          # only the end of the log is read
MAX_LINES = 12


class TechRoom:
    def __init__(self, hub):
        self.hub = hub

    def boards(self):
        """Boards and robots from the last search, each once, with every way to reach it."""
        found = {}

        def add(mod, route):
            key = board_key(mod)        # the same rule as every other board list
            board = found.setdefault(key, {"name": "", "type": "", "id": "", "fw": "",
                                           "routes": []})
            for field in ("name", "type", "id", "fw"):
                # a late WiFi record may add a fact, never replace one
                if mod.get(field) not in (None, "") and not (mod.get("stale") and board[field] != ""):
                    board[field] = mod[field]
            if route not in board["routes"]:
                board["routes"].append(route)

        for port in self.hub._usbscan_cache["usb"]:
            if port.get("module"):
                add(port["module"], {"how": "cable", "at": port.get("port", "")})
            for mod in port.get("rs485") or []:
                add(dict(mod, _bus=port.get("port", "")), {"how": "bus", "at": port.get("port", "")})
        for mod in self.hub.MODULES.cached():
            if mod.get("ip"):
                add(mod, {"how": "wifi", "at": mod["ip"], "stale": bool(mod.get("stale"))})
        return sorted(found.values(), key=lambda b: (str(b["type"]), str(b["name"])))

    def searched(self):
        """Age in seconds of the oldest search that has run; None when none has."""
        cable = self.hub._usbscan_cache["at"]
        ages = [age for age in (time.time() - cable if cable else None, self.hub.MODULES.age)
                if age is not None]
        return int(max(ages)) if ages else None

    def ports(self):
        """Every serial port and what the hub is doing with it."""
        out = []
        for p in self.hub.serial_ports_cached():
            name = p.get("port", "")
            if name in self.hub._flash_ports:
                state = "writing"
            elif self.hub.usb_in_use(name):
                state = "busy"
            elif name in self.hub._usb_open:
                state = "open"
            else:
                state = "free"
            out.append({"port": name, "state": state})
        return out

    def cameras(self):
        """Cameras somebody holds. A claim whose owner no longer answers is left out."""
        out = []
        for path in sorted(peers.folder().glob("cam-*.json")):
            try:
                claim = json.loads(path.read_text(encoding="utf-8"))
                port = int(claim["port"])
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if peers.answers(port):
                out.append({"camera": str(claim.get("dev", "")), "port": port})
        return out

    def reports(self):
        """Complaints people filed that nobody has closed, newest first."""
        folder = self.hub.REPORTS
        out = []
        if not folder.is_dir():
            return out
        with self.hub._reports_lock:
            for path in sorted(folder.glob("*.json"), reverse=True):
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if data.get("status", "open") != "open":
                    continue
                out.append({"text": data.get("text") or "", "page": data.get("page") or "",
                            "at": data.get("time") or ""})
                if len(out) >= MAX_LINES:
                    break
        return out

    def log_problems(self):
        """The last error lines of the supervisor's log; [] when the hub runs without it."""
        path = self.hub.DATA / ".local" / "logs" / "hub.log"
        try:
            with open(path, "rb") as fh:
                fh.seek(max(0, path.stat().st_size - LOG_BYTES))
                text = fh.read().decode("utf-8", "replace")
        except OSError:
            return []
        lines = [line.strip()[:300] for line in text.splitlines() if _BAD.search(line)]
        return lines[-MAX_LINES:][::-1]

    def read(self, admin=False):
        out = {"ok": True, "failed": []}
        for key, source in (("boards", self.boards), ("searched", self.searched),
                            ("ports", self.ports), ("cameras", self.cameras),
                            ("reports", self.reports), ("log", self.log_problems)):
            if key == "log" and not admin:      # the log can name paths and addresses
                out[key] = None
                continue
            try:
                out[key] = source()
            except Exception as e:                  # noqa: BLE001 - one part never blanks the page
                print("[hub] technician page, %s: %s" % (key, e))
                out[key] = None if key == "searched" else []
                out["failed"].append(key)
        return out
