"""Dance files with music pace: slow first, hand on STOP, stop at the first knock (lab-day 2 / A48-23)."""
import json

from .core import ERR, LabTest, Need, kv, wifi_route


class DanceTest(LabTest):
    id = "dance"

    def _board(self):
        return self.s.pick_board(lambda m: m.get("type") == "nong" and wifi_route(m))

    def _files(self, dev):
        try:
            return [f["n"] for f in json.loads(self.s.hub.cmd(dev, "FILES /moves"))]
        except (ValueError, TypeError, KeyError):
            return []

    def needs(self):
        s = self.s

        def have_file():
            m = self._board()
            names = self._files(wifi_route(m)["dev"]) if m else []
            return any(n in names for n in self.p["files"]), s.t("dance.need.file", files=", ".join(self.p["files"]))
        return [self.need_hub(), self.need_login(),
                Need(s.t("dance.need.board.label"), lambda: (bool(self._board()), s.t("dance.need.board"))),
                Need(s.t("dance.need.file.label"), have_file)]

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        m = self._board()
        dev = wifi_route(m)["dev"]
        names = self._files(dev)
        fname = next(n for n in p["files"] if n in names)
        s.meta.update(board="#%s %s" % (m.get("id"), m.get("name")), file=fname)
        s.ask("dance.safety", "enter")
        last_good = None
        for cap in p["capsDps"]:
            s.say("dance.rung", cap=cap or "servo max")
            hub.cmd(dev, "PACE MUSIC %s" % (cap or ""))
            r = hub.cmd(dev, "MOVE " + fname)
            if not r.startswith("OK"):
                s.check("MOVE accepted at %s" % cap, False, r[:80])
                break
            during = hub.cmd(dev, "PACE?")
            t0 = s.clock.now()
            done, took = s.wait_for(lambda: "NORMAL" in hub.cmd(dev, "PACE?"), p["playLimitS"], 1.0)
            if not done:
                hub.cmd(dev, "STOP")
            after = hub.cmd(dev, "PACE?")
            perf = kv(hub.cmd(dev, "PERF?"))
            knock = s.ask("dance.knock.ask", "yn")
            s.note("cap %s: wall s / PACE during / after" % (cap or "max"), "%.0f / %s / %s" % (took, during[:40], after[:40]))
            s.note("cap %s: loop_max_us / frame_max_ms / heap_min" % (cap or "max"), "%s / %s / %s" % (perf.get("loop_max_us"), perf.get("frame_max_ms"), perf.get("heap_min")))
            s.check("cap %s: pace back to normal after" % (cap or "max"), "NORMAL" in after, after[:50])
            if knock:
                s.check("cap %s: no knock/buzz/brown-out" % (cap or "max"), False, "stopped here; last good = %s" % last_good)
                break
            last_good = cap or "servo max"
        hub.cmd(dev, "STOP")
        s.note("last good music cap (user chooses music_dps, never higher)", last_good)
