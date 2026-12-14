"""OTA firmware update over WiFi: slot flips, board reboots once, comes back (lab-day 3 / A13-8)."""
from .core import ERR, LabTest, Need, kv, wifi_route


class OtaTest(LabTest):
    id = "ota"

    def _board(self):
        return self.s.pick_board(lambda m: m.get("type") == self.p["type"] and wifi_route(m))

    def needs(self):
        s, t = self.s, self.p["type"]

        def image():
            ims = s.hub.json("/api/flash/images").get("images", [])
            ok = any(i.get("type") == t and i.get("ota_ready") for i in ims)
            return ok, s.t("ota.need.image", type=t)

        def build():
            import subprocess
            from .core import ROOT
            r = subprocess.run(self.p["buildCmd"].format(type=t), shell=True, cwd=ROOT / "firmware",
                               capture_output=True, timeout=900, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return r.returncode == 0   # truthy = fixed; the check runs again right after

        def board():
            return bool(self._board()), s.t("ota.need.board", type=t)

        return [self.need_hub(), self.need_login(),
                Need(s.t("ota.need.image.label"), image, fix=None if s.dry else build),
                Need(s.t("ota.need.board.label"), board)]

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        m = self._board()
        r = wifi_route(m)
        ip, dev = r.get("ip") or r["dev"].split(":", 1)[-1], r["dev"]
        s.meta.update(board="#%s %s (%s)" % (m.get("id"), m.get("name"), ip), type=p["type"])
        before = kv(hub.cmd(dev, "OTA"))
        boots0 = int(kv(hub.cmd(dev, "PERF?")).get("boots", 0))
        s.note("slot before / target", "%s / %s" % (before.get("running"), before.get("target")))
        s.check("room for the image in the other slot", int(before.get("free", 0)) > 0, "free=%s" % before.get("free"))
        s.say("ota.go")
        st, body = hub.post("/api/ota?ip=%s&type=%s" % (ip, p["type"]), {"user": p.get("user", ""), "password": p.get("password", "")})
        s.check("hub accepted the update", st == 200, body[:100])
        t0 = s.clock.now()

        def finished():
            f = hub.json("/api/flash")
            return f if not f.get("running") else None
        f, took = s.wait_for(finished, p["writeLimitS"], 1.0)
        s.check("image written", bool(f and f.get("ok")), "%.0f s %s" % (took, (f or {}).get("error", "")))
        s.note("write seconds", "%.1f" % took)
        # Wait for the board to go down for reboot (or bump boots) before polling PING for recovery.
        s.wait_for(lambda: hub.cmd(dev, "PING").startswith(ERR) or int(kv(hub.cmd(dev, "PERF?")).get("boots", 0)) > boots0, 15.0, 0.5)
        up, back = s.wait_for(lambda: not hub.cmd(dev, "PING").startswith(ERR), p["rebootLimitS"], 1.0)
        s.check("board came back after reboot", bool(up), "%.0f s" % back)
        s.note("reboot seconds", "%.1f" % (s.clock.now() - t0 - took))
        after = kv(hub.cmd(dev, "OTA"))
        s.check("slot flipped", after.get("running") == before.get("target"),
                "%s -> %s" % (before.get("running"), after.get("running")))
        perf = kv(hub.cmd(dev, "PERF?"))
        s.check("rebooted exactly once", int(perf.get("boots", 0)) == boots0 + 1, "boots %d -> %s" % (boots0, perf.get("boots")))
        s.note("after: loop_max_us / heap_min", "%s / %s" % (perf.get("loop_max_us"), perf.get("heap_min")))
        if s.ask("ota.cut.ask", "yn"):
            self._cut(dev, ip)

    def _cut(self, dev, ip):
        """Optional: power lost half way must leave the old firmware running (the whole point of two slots)."""
        s, p, hub = self.s, self.p, self.s.hub
        slot = kv(hub.cmd(dev, "OTA")).get("running")
        hub.post("/api/ota?ip=%s&type=%s" % (ip, p["type"]), {"user": p.get("user", ""), "password": p.get("password", "")})
        s.wait_for(lambda: hub.json("/api/flash").get("percent", 0) >= p["cutAtPercent"], p["writeLimitS"], 0.2)
        s.ask("ota.cut.pull", "enter")
        s.ask("ota.cut.plug", "enter")
        up, _ = s.wait_for(lambda: not hub.cmd(dev, "PING").startswith(ERR), p["rebootLimitS"], 1.0)
        now = kv(hub.cmd(dev, "OTA")).get("running")
        s.check("half update: board still boots the old firmware", bool(up) and now == slot, "%s -> %s" % (slot, now))
