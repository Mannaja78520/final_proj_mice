"""Android TV: page load + button-to-robot timing, legibility at 3 m, remote-only use (lab-day 4 / A9)."""
import socket

from .core import ERR, LabTest, Need, any_route, pct


def lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as x:
            x.connect(("192.0.2.1", 9))
            return x.getsockname()[0]
    except OSError:
        return "127.0.0.1"


class TvTest(LabTest):
    id = "tv"

    def needs(self):
        s = self.s
        return [self.need_hub(), self.need_login(),
                Need(s.t("tv.need.page.label"), lambda: (s.hub.get(self.p["page"], 20)[0] == 200, s.t("tv.need.page")))]

    def run(self):
        s, p, hub = self.s, self.p, self.s.hub
        ms = []
        for _ in range(p["loads"]):
            t0 = s.clock.now()
            hub.get(p["page"], 20)
            ms.append((s.clock.now() - t0) * 1000)
        s.note("page load ms p50 / p95 (server side, this PC)", "%.0f / %.0f" % (pct(ms, 50), pct(ms, 95)))
        mods = [m for m in hub.modules() if any_route(m)]
        if mods:                                     # what a TV button press costs after the page: one command to a board
            dev = any_route(mods[0])["dev"]
            rt = []
            for _ in range(p["pings"]):
                t0 = s.clock.now()
                r = hub.cmd(dev, "PING")
                if not r.startswith(ERR):
                    rt.append((s.clock.now() - t0) * 1000)
            s.note("command round trip ms p50 / p95", "%.0f / %.0f" % (pct(rt, 50), pct(rt, 95)))
            s.check("command p95 under %d ms" % p["cmdP95Ms"], bool(rt) and pct(rt, 95) <= p["cmdP95Ms"], "%.0f ms" % pct(rt, 95))
        s.check("page p95 under %d ms" % p["loadP95Ms"], pct(ms, 95) <= p["loadP95Ms"], "%.0f ms" % pct(ms, 95))
        url = "http://%s:%s%s" % (lan_ip(), p["port"], p["page"])
        s.say("tv.open", url=url)
        sec = s.ask("tv.press.ask", "num")
        s.note("press-to-robot seconds (by eye)", sec)
        s.check("readable at 3 m", s.ask("tv.read.ask", "yn"))
        s.check("works with the TV remote only (arrows + OK)", s.ask("tv.remote.ask", "yn"))
