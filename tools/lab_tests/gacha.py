"""Gachapon machine: spin, dispense, pockets-per-drop, speed, jam (lab-day 1 / A47-5)."""
import json

from .core import ERR, LabTest, Need, any_route


class GachaTest(LabTest):
    id = "gacha"

    def _board(self):
        return self.s.pick_board(lambda m: m.get("type") == "gacha" and any_route(m))

    def needs(self):
        s = self.s
        return [self.need_hub(), self.need_login(), Need(s.t("gacha.need.board.label"), lambda: (bool(self._board()), s.t("gacha.need.board")))]

    def _g(self, dev):
        try:
            return json.loads(self.s.hub.cmd(dev, "G?"))
        except ValueError:
            return {}

    def _idle(self, dev):
        v, _ = self.s.wait_for(lambda: self._g(dev).get("state") == "idle", self.p["settleLimitS"], 0.5)
        return bool(v)

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        m = self._board()
        dev = any_route(m)["dev"]
        s.meta["board"] = "#%s %s" % (m.get("id"), m.get("name"))
        cfg0 = hub.cmd(dev, "GCFG?")
        s.note("GCFG at start", cfg0[:200])
        g = self._g(dev)
        s.check("idle with hall seen", g.get("state") == "idle" and g.get("at_hall") is not False, "state=%s at_hall=%s" % (g.get("state"), g.get("at_hall")))
        # 1. test turn, no prize
        hits0 = g.get("hits", 0)
        hub.cmd(dev, "GSPIN 1")
        self._idle(dev)
        s.check("one pocket turned (hall counted)", self._g(dev).get("hits", 0) > hits0, "hits %s -> %s" % (hits0, self._g(dev).get("hits")))
        s.check("motor turned (seen)", s.ask("gacha.spin.ask", "yn"))
        # 2. pockets until a ball drops: try each `drop` value, restore afterwards
        drops = []
        try:
            for n in p["dropValues"]:
                hub.cmd(dev, "GCFG drop %d" % n)
                stock0 = self._g(dev).get("stock", 0)
                r = hub.cmd(dev, "GDISPENSE FORCE labtest")
                self._idle(dev)
                last = self._g(dev).get("last", {})
                fell = s.ask("gacha.fell.ask", "yn", n=n)
                drops.append((n, bool(fell)))
                s.note("drop=%d: result / ms / stock" % n, "%s / %s / %s->%s" % (last.get("result"), last.get("ms"), stock0, self._g(dev).get("stock")))
                s.note("drop=%d: one ball fell" % n, bool(fell) and last.get("result") == "done")
        finally:
            best = next((n for n, f in drops if f), None)
            try:
                orig = json.loads(cfg0).get("drop", 2)
            except ValueError:
                orig = None
            hub.cmd(dev, "GCFG drop %s" % orig if orig else "GCFG CLEAR")
        s.check("some drop value gives exactly one ball", best is not None, "first good: %s" % best)
        s.note("smallest drop that gives a ball (set it with GCFG drop N)", best if drops else "-")
        # 3. speed / settle: dispense once at each speed
        for sp in p["speeds"]:
            hub.cmd(dev, "GCFG speed %d" % sp)
            hub.cmd(dev, "GDISPENSE FORCE labtest")
            self._idle(dev)
            last = self._g(dev).get("last", {})
            s.note("speed %d: result / ms" % sp, "%s / %s" % (last.get("result"), last.get("ms")))
        # 4. jam (optional, a hand holds the wheel)
        if s.ask("gacha.jam.ask", "yn"):
            hub.cmd(dev, "GDISPENSE FORCE labtest")
            s.ask("gacha.jam.hold", "enter")
            self._idle(dev)
            last = self._g(dev).get("last", {})
            s.check("a held wheel ends as jam, not forever", last.get("result") in ("jam", "timed"), "result=%s" % last.get("result"))
        hub.cmd(dev, "STOP")
