"""A pretend lab: same calls as the real Hub, boards answer like the firmware does (dry-run, no hardware).

The point is to rehearse the whole script - prompts, numbers, verdicts, record - tonight, so
tomorrow the only unknown is the hardware. A pass here says NOTHING about a real board
(CLAUDE.md: "tested against fakes"); the record of a dry run is labelled so.
"""
import json

from .core import Clock, VirtualClock

NONG = 67
IP = "192.168.137.92"
IP_AFTER_DROP = "192.168.137.215"      # a restarted hotspot hands out a new address (lab 2026-12-10)


class FakeWorld:
    def __init__(self):
        self.clock = VirtualClock()
        self.online = True
        self.dropped_at = None
        self.ip = IP
        self.distance = 1
        self.slot, self.boots, self.ota = "app0", 3, None     # ota = (start, end) in virtual s
        self.pace, self.move_end = "NORMAL cap=190 deg/s", 0.0
        self.g = {"state": "idle", "hits": 10, "stock": 12, "last": {}, "busy_until": 0.0}
        self.drop, self.mesh_n = 2, 0

    # ---- the boards the hub would list ----
    def modules(self):
        mods = [{"id": NONG, "name": "nong", "type": "nong", "routes": [{"kind": "wifi", "dev": "wifi:" + self.ip, "ip": self.ip}]}]
        if self.online or self.clock.now() - self.dropped_at < 6:
            pass
        else:
            mods = []
        mods += [{"id": 5, "name": "gacha", "type": "gacha", "routes": [{"kind": "usb", "dev": "usb:COM9:5"}]},
                 {"id": 11, "name": "lift-b", "type": "lift", "routes": [{"kind": "usb", "dev": "usb:COM10:11"}]}]
        mods += [{"id": i, "name": "bus%d" % i, "type": "nong", "routes": [{"kind": "rs485", "dev": "usb:COM21:%d" % i}]} for i in (21, 22, 23)]
        return mods

    def drop_wifi(self):
        self.online, self.dropped_at = False, self.clock.now()

    def restore_wifi(self):
        self.online, self.ip = True, IP_AFTER_DROP

    def _ota_state(self):
        if self.ota and self.clock.now() >= self.ota[1] and self.slot_pending:
            self.slot = "app1" if self.slot == "app0" else "app0"
            self.boots += 1
            self.slot_pending = False
        return self.ota

    slot_pending = False

    def cmd(self, dev, c):
        c = c.strip()
        now = self.clock.now()
        if dev.startswith("wifi:"):
            if not self.online or dev != "wifi:" + self.ip:
                self.clock.sleep(2.0)
                return "\x01ERR timed out"
            if self.ota and self.ota[1] <= now < self.ota[1] + 8:     # rebooting
                return "\x01ERR connection refused"
        self._ota_state()
        if c == "PING":
            if dev.startswith("usb:") and dev.count(":") == 2:        # a board on the RS485 bus answers with its bus id
                return "PONG %s bus%s nong" % (dev.rsplit(":", 1)[1], dev.rsplit(":", 1)[1])
            return "PONG %s nong nong" % NONG
        if c == "OTA":
            tgt = "app1" if self.slot == "app0" else "app0"
            return "OTA running=%s size=1638416 target=%s room=1966080 free=327664" % (self.slot, tgt)
        if c == "PERF?":
            return "PERF loop_avg_us=2003 loop_max_us=5013 frame_max_ms=21 heap_min=130796 boots=%d" % self.boots
        if c == "FILES /moves":
            return json.dumps([{"n": "bench-check.yaml", "s": 231}])
        if c.startswith("PACE MUSIC"):
            self.pace = "MUSIC cap=%s" % (c[11:] or "servo max only")
            return "OK " + self.pace
        if c.startswith("MOVE "):
            self.move_end = now + 30
            return "OK playing /moves/" + c[5:]
        if c == "PACE?":
            if now >= self.move_end:
                self.pace = "NORMAL cap=190 deg/s"
            return "PACE " + self.pace
        if c == "STOP" or c == "MOVE STOP":
            self.move_end, self.pace = 0, "NORMAL cap=190 deg/s"
            return "OK stopped"
        if c.startswith("SET MESH"):
            return "OK"
        if c == "MESH":
            return "MESH mode=on up=1 tx=0 rx=0"
        if c.startswith("MESH "):
            self.mesh_n += 1
            ok = self.distance <= 10 or (self.distance <= 20 and self.mesh_n % 5) or False
            self.clock.sleep(0.04)
            return "@%s PONG" % c.split()[1] if ok else "\x01ERR no reply"
        if c == "#* PING":
            return "\n".join("@%d PONG %d bus%d nong" % (i, i, i) for i in (21, 22, 23))
        if c == "INFO":
            return '{"id":21,"name":"bus21","type":"nong","fw":"fake-0001"}'
        if c in ("G?",) or c.startswith("G"):
            return self._gacha(c, now)
        return "ERR unknown " + c

    def _gacha(self, c, now):
        g = self.g
        if g["state"] == "busy" and now >= g["busy_until"]:
            g["state"] = "idle"
        if c == "G?":
            return json.dumps(dict(g, at_hall=True, cfg={"drop": self.drop}))
        if c == "GCFG?":
            return json.dumps({"magnets": 4, "slots": 4, "drop": self.drop, "speed": 700})
        if c.startswith("GCFG drop"):
            self.drop = int(c.split()[-1])
            return "OK drop=%d" % self.drop
        if c.startswith("GCFG"):
            return "OK"
        if c == "GSPIN 1":
            g["hits"] += 1
            return "OK turning 1 magnet(s)"
        if c.startswith("GDISPENSE"):
            g.update(state="busy", busy_until=now + 2.0, stock=g["stock"] - 1,
                     last={"seq": 1, "result": "done", "ms": 1830})
            return "OK dispensing seq=1 stock=%d" % g["stock"]
        return "OK"

    def get(self, path):
        self.clock.sleep(0.03)
        if path.startswith("/api/modules"):
            return 200, json.dumps({"modules": self.modules()})
        if path.startswith("/api/flash/images"):
            return 200, json.dumps({"images": [{"type": t, "ota_ready": True} for t in ("nong", "lift", "gacha")]})
        if path == "/api/flash":
            o = self.ota
            run = bool(o and self.clock.now() < o[1])
            pc = 0 if not o else min(100, int(100 * (self.clock.now() - o[0]) / (o[1] - o[0])))
            return 200, json.dumps({"running": run, "ok": bool(o) and not run, "percent": pc, "error": ""})
        if path.startswith("/api/dev/cmd"):
            import urllib.parse
            q = urllib.parse.parse_qs(urllib.parse.urlparse(path).query)
            r = self.cmd(q["dev"][0], q["c"][0])
            return (200, r) if not r.startswith("\x01") else (502, r)
        if path.startswith("/app/tv"):
            return 200, "<html>tv</html>"
        return 404, ""

    def post(self, path, body):
        if path.startswith("/api/ota"):
            self.ota, self.slot_pending = (self.clock.now(), self.clock.now() + 20), True
            return 200, "{}"
        if path == "/api/login":
            return 200, "{}"
        return 404, ""


class FakeHub:
    """Same surface as core.Hub; `clock` is the world's virtual one."""

    def __init__(self, world):
        self.w, self.clock, self.url = world, world.clock, "fake://hub"

    def get(self, path, timeout=40):
        return self.w.get(path)

    def post(self, path, body=None, timeout=40):
        return self.w.post(path, body)

    def json(self, path, timeout=40):
        try:
            return json.loads(self.get(path)[1])
        except ValueError:
            return {}

    def login(self, password):
        return True, ""

    def modules(self):
        return self.w.modules()

    def cmd(self, dev, c, timeout=40):
        r = self.w.cmd(dev, c)
        self.w.clock.sleep(0.05)
        return r


def responder(world):
    """Answers prompts like a cooperative person, and does what the person would do (unplug, carry)."""
    def answer(key, kind, kw):
        if key == "netdrop.off":
            world.drop_wifi()
        elif key == "netdrop.on":
            world.restore_wifi()
        elif key == "mesh.move":
            world.distance = kw["m"]
        if kind == "yn":
            if key in ("ota.cut.ask", "gacha.jam.ask", "dance.knock.ask"):
                return False
            return kw.get("n", 2) >= 2 if key == "gacha.fell.ask" else True
        return 1.5 if kind == "num" else None
    return answer
