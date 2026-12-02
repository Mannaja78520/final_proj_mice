"""ESP-NOW mesh range: A sends `MESH <idB> PING` while B is carried to each distance (lab-day 4 / A20)."""
from .core import ERR, LabTest, Need, any_route, pct


class MeshTest(LabTest):
    id = "mesh"

    def _two(self):
        mods = [m for m in self.s.hub.modules() if any_route(m)]
        return mods

    def needs(self):
        s = self.s
        return [self.need_hub(), self.need_login(),
                Need(s.t("mesh.need.two.label"), lambda: (len(self._two()) >= 2, s.t("mesh.need.two")))]

    def _dev(self, m):
        return any_route(m)["dev"]

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        mods = self._two()
        if s.board is not None:
            mods.sort(key=lambda m: str(m.get("id")) != str(s.board))
        a, b = mods[0], mods[1]
        da, db = self._dev(a), self._dev(b)
        s.meta["boards"] = "A #%s %s, B #%s %s" % (a.get("id"), a.get("name"), b.get("id"), b.get("name"))
        for d in (da, db):
            hub.cmd(d, "SET MESH ON")
        s.check("mesh on, both boards", all("MESH" in hub.cmd(d, "MESH") for d in (da, db)),
                hub.cmd(da, "MESH")[:80])
        try:
            for dist in p["distancesM"]:
                s.ask("mesh.move", "enter", m=dist)
                ok, ms = 0, []
                for _ in range(p["pings"]):
                    t0 = s.clock.now()
                    r = hub.cmd(da, "MESH %s PING" % b.get("id"))
                    if "PONG" in r and not r.startswith(ERR):
                        ok += 1
                        ms.append((s.clock.now() - t0) * 1000)
                pc = 100.0 * ok / p["pings"]
                s.note("%g m: replies / p50 ms / p95 ms" % dist, "%d/%d / %.0f / %.0f" % (ok, p["pings"], pct(ms, 50), pct(ms, 95)))
                # only the first (closest) spot must pass; farther spots are the measurement itself
                if dist == p["distancesM"][0]:
                    s.check("%g m: at least %d%% answered" % (dist, p["passPercent"]), pc >= p["passPercent"], "%.0f%%" % pc)
                else:
                    s.note("%g m: usable (>= %d%%)" % (dist, p["passPercent"]), "yes" if pc >= p["passPercent"] else "no")
                if pc == 0 and dist > p["distancesM"][0]:
                    s.say("mesh.lost")
                    break
        finally:
            s.ask("mesh.back", "enter")
            for d in (da, db):
                hub.cmd(d, "SET MESH OFF")
