"""Network drop: WiFi gone -> board marked missing fast, commands fail fast, everything back without a reboot."""
from .core import ERR, LabTest, Need, kv, wifi_route


class NetDropTest(LabTest):
    id = "netdrop"

    def _board(self):
        return self.s.pick_board(lambda m: wifi_route(m))

    def needs(self):
        s = self.s
        return [self.need_hub(), self.need_login(), Need(s.t("netdrop.need.board.label"), lambda: (bool(self._board()), s.t("netdrop.need.board")))]

    def _dev(self, bid):
        """The board's WiFi address NOW: a restarted hotspot or router may hand out a new one."""
        return next((wifi_route(m)["dev"] for m in self.s.hub.modules() if str(m.get("id")) == str(bid) and wifi_route(m)), None)

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        m = self._board()
        bid, dev = m.get("id"), wifi_route(m)["dev"]
        s.meta["board"] = "#%s %s (%s)" % (bid, m.get("name"), dev)
        boots0 = kv(hub.cmd(dev, "PERF?")).get("boots")
        s.check("answers before the drop", not hub.cmd(dev, "PING").startswith(ERR))
        s.ask("netdrop.off", "enter")
        t_off = s.clock.now()
        gone, took = s.wait_for(lambda: not self._dev(bid), p["detectLimitS"], 1.0)
        s.note("seconds until the hub shows it missing", "%.1f" % took if gone else "never (limit %d s)" % p["detectLimitS"])
        s.check("shown missing within %d s" % p["detectLimitS"], bool(gone), "%.1f s" % took)
        t0 = s.clock.now()
        r = hub.cmd(dev, "PING", timeout=p["cmdTimeoutS"])
        waited = s.clock.now() - t0
        s.check("a command during the outage fails fast (no hang)", r.startswith(ERR) and waited <= p["cmdTimeoutS"] + 1, "%.1f s" % waited)
        s.ask("netdrop.on", "enter")
        def answers():
            d = self._dev(bid)
            return d if d and not hub.cmd(d, "PING", timeout=p["cmdTimeoutS"]).startswith(ERR) else None
        back, took = s.wait_for(answers, p["recoverLimitS"], 1.0)
        s.note("seconds until it answers again", "%.1f" % took if back else "never (limit %d s)" % p["recoverLimitS"])
        s.check("back within %d s without touching it" % p["recoverLimitS"], bool(back), "%.1f s" % took)
        s.note("address before / after", "%s / %s" % (dev, back or "-"))
        boots1 = kv(hub.cmd(back or dev, "PERF?")).get("boots")
        s.check("board did not reboot", boots0 == boots1, "boots %s -> %s" % (boots0, boots1))
