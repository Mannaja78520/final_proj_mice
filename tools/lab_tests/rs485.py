"""RS485 bus: every board answers a census and replies come back whole (no NUL runs; tools/rs485_test.py)."""
from .core import ERR, LabTest, Need, any_route, pct


class Rs485Test(LabTest):
    id = "rs485"

    def _bus(self):
        return [(m, r) for m in self.s.hub.modules() for r in m.get("routes", []) if r.get("kind") == "rs485" and not r.get("stale")]

    def needs(self):
        s = self.s
        return [self.need_hub(), self.need_login(),
                Need(s.t("rs485.need.board.label"), lambda: (bool(self._bus()), s.t("rs485.need.board")))]

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        bus = self._bus()
        s.meta["boards"] = ", ".join("#%s %s" % (m.get("id"), m.get("name")) for m, _ in bus)
        s.say("rs485.go", n=len(bus), rounds=p["rounds"])
        # census: how many answered a broadcast PING, every round (the unreliable part past ~12 boards)
        want = {str(m.get("id")) for m, _ in bus}
        got_all, ms = [], []
        # The hub already addresses a board ("usb:COM15:67" -> "#67 ..."), so a "#* PING" broadcast through it
        # reaches the board as a literal command ("ERR unknown cmd: #*", 2026-12-19). Ask each board in turn.
        for _ in range(p["censusRounds"]):
            t0 = s.clock.now()
            seen = set()
            for m, r in bus:
                reply = hub.cmd(r["dev"], "PING")
                if "PONG %s " % m.get("id") in reply:
                    seen.add(str(m.get("id")))
            ms.append((s.clock.now() - t0) * 1000)
            got_all.append(seen)
        missed = sorted(want - set.intersection(*got_all)) if got_all else sorted(want)
        s.check("every board in every census", not missed, "missing: %s" % (", ".join(missed) or "none"))
        s.note("census ms p50 / p95", "%.0f / %.0f" % (pct(ms, 50), pct(ms, 95)))
        # replies whole: a NUL byte = the half-character framing bug measured 2026-08-20
        s.out("  %-24s %-7s %s" % ("module", "whole", "NULs"))
        for m, r in bus:
            whole = nulls = 0
            silent = True
            for _ in range(p["rounds"]):
                reply = hub.cmd(r["dev"], p["cmd"])
                if reply.startswith(ERR):
                    continue
                silent = False
                n = reply.count("\x00")
                nulls += n
                whole += 1 if n == 0 and len(reply) > 8 else 0
            s.out("  %-24s %d/%-5d %d" % (("#%s %s" % (m.get("id"), m.get("name")))[:24], whole, p["rounds"], nulls))
            s.check("#%s replies whole" % m.get("id"), not silent and nulls == 0 and whole == p["rounds"],
                    "whole %d/%d, NULs %d%s" % (whole, p["rounds"], nulls, ", SAID NOTHING" if silent else ""))
