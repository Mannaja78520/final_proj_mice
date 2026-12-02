"""Online apps (config/web_apps.json) open from the hub or say why not, plainly.

User 2026-12-01: the friend's games site (APOE) is deployed on GitHub Pages and
updates itself; open it from our hub and support this kind of app in general.
Then: *with no internet, tell the customer there is no internet, not just an
error*, and *apps that need no internet must open as usual* and *it must be
checkable*.

Held here, with throwaway local servers and no real internet:
  * an entry is a card at /app/<id>/ served by the one shared page;
  * a site that answers is "ready"; a dead one with the internet up is
    "site-down"; with the internet down too it is "no-internet";
  * an address on this PC / the LAN never says "no internet" (not-running);
  * a venue copy ("local") is opened when the online one is down;
  * X-Frame-Options/CSP decide whether it sits inside our page;
  * a broken entry is left out, never a broken hub list;
  * the shipped APOE entry is the deployed address and needs the internet;
  * the page keeps its plain notices, incl. "browser too old" below min_chrome
    (93, user 2026-12-02), and stays old-browser safe so that notice can show.
"""
import json
import os
import re
import socket
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "online apps open from the hub, or say no-internet / site down in plain words"


class _Site(BaseHTTPRequestHandler):
    deny_frame = False

    def log_message(self, *a):
        pass

    def do_GET(self):                                        # noqa: N802
        body = b"<!doctype html><title>site</title>ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        if self.deny_frame:
            self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class _NoFrame(_Site):
    deny_frame = True


def _serve(handler=_Site):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_port


def _dead():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return "http://127.0.0.1:%d/" % p


def _jsonc(path):
    sys.path.insert(0, str(F.CODE / "tools"))
    import registry                                         # noqa: E402
    return registry.load(path)


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    import web_apps as W                                    # noqa: E402

    # ---- plain rules -----------------------------------------------------------
    t.ok(not W.needs_internet("http://127.0.0.1:4173/") and not W.needs_internet("http://192.168.1.20/")
         and not W.needs_internet("http://booth-pc:8000/") and not W.needs_internet("http://mice.local/"),
         "this PC, the LAN and one-word names need no internet")
    t.ok(W.needs_internet("https://kittifirst.github.io/APOE/"), "a public site needs the internet")
    t.ok(not W.frame_allowed({"X-Frame-Options": "DENY"})
         and not W.frame_allowed({"Content-Security-Policy": "default-src 'self'; frame-ancestors 'self'"})
         and W.frame_allowed({}) and W.frame_allowed({"Content-Security-Policy": "frame-ancestors *"}),
         "X-Frame-Options and CSP frame-ancestors decide framing")

    # ---- the shipped list -----------------------------------------------------
    shipped = _jsonc(F.CODE / "config" / "web_apps.json").get("apps") or {}
    apoe = shipped.get("apoe") or {}
    t.eq(apoe.get("url"), "https://kittifirst.github.io/APOE/",
         "the friend's deployed games site is on the list (read from their Pages workflow)")
    t.ok(W.needs_internet(apoe.get("url")) and "local" not in apoe,
         "APOE needs the internet and has no venue copy yet", apoe)
    floor = _jsonc(F.CODE / "config" / "web_apps.json").get("min_chrome")
    t.eq(floor, 93, "the browser floor is Chrome 93 (user 2026-12-02)")

    # ---- the states, with throwaway sites --------------------------------------
    up, up_url = _serve()
    noframe, noframe_url = _serve(_NoFrame)
    net, net_url = _serve()            # stands in for "the internet answers"
    dead = _dead()
    cfg = {"internet_check": [net_url], "min_chrome": 93, "apps": {
        "web-up": {"name": "Up", "url": up_url, "needs_internet": True},
        "web-down": {"name": "Down", "url": dead, "needs_internet": True},
        "web-lan": {"name": "LAN", "url": dead},
        "web-copy": {"name": "Copy", "url": dead, "local": up_url, "needs_internet": True},
        "web-noframe": {"name": "Tab", "url": noframe_url},
        "web-tab": {"name": "Tab2", "url": up_url, "open": "tab"},
        "BAD id": {"url": up_url},
        "web-nourl": {"name": "x", "url": "javascript:alert(1)"},
    }}
    path = Path(tempfile.gettempdir()) / ("mice_qc_web_apps_%d.json" % os.getpid())
    path.write_text(json.dumps(cfg), encoding="utf-8")
    sys.path.insert(0, str(F.CODE / "tools"))
    import registry                                         # noqa: E402
    apps = W.WebApps(lambda: path, F.CODE / "main_python" / "web" / "webapp", load=registry.load)
    try:
        st = {i: apps.check(i, fresh=True) for i in ("web-up", "web-down", "web-lan", "web-copy",
                                                      "web-noframe", "web-tab")}
        t.eq(st["web-up"]["state"], "ready", "a site that answers is ready")
        t.ok(st["web-up"]["frame"], "and opens inside the hub page", st["web-up"])
        t.eq(st["web-down"]["state"], "site-down", "dead site, internet up: the site is down")
        t.eq(st["web-lan"]["state"], "not-running", "a LAN app never says no internet")
        t.ok(st["web-lan"]["needs_internet"] is False and st["web-lan"]["internet"] is None,
             "and the internet is not even asked for it", st["web-lan"])
        t.ok(st["web-copy"]["state"] == "local" and st["web-copy"]["open_url"] == up_url,
             "online copy down: the venue copy is opened", st["web-copy"])
        t.ok(st["web-noframe"]["state"] == "ready" and not st["web-noframe"]["frame"],
             "a site that refuses framing opens in the whole tab", st["web-noframe"])
        t.ok(not st["web-tab"]["frame"], "open: tab is obeyed", st["web-tab"])
        t.eq(st["web-up"]["min_chrome"], 93, "every app carries the Chrome floor to the page")
        t.ok(set(apps.entries()) == {"web-up", "web-down", "web-lan", "web-copy", "web-noframe", "web-tab"},
             "a bad id or a non-web address is left out, not fatal", sorted(apps.entries()))
        t.ok(not apps.check("nope")["ok"], "an unknown id is a plain error")

        net.shutdown()
        net.server_close()
        got = apps.check("web-down", fresh=True)
        t.ok(got["state"] == "no-internet" and got["internet"] is False,
             "dead site and no internet: it says no internet", got)
        t.eq(apps.check("web-up", fresh=True)["state"], "ready",
             "a site this PC still reaches opens even with the internet check down")

        # ---- through the hub ------------------------------------------------------
        os.environ["MICE_WEB_APPS"] = str(path)
        base, main = F.start_hub()
        code, body = F.get(base + "/api/apps")
        listed = {a["id"]: a for a in json.loads(body).get("apps", [])} if code == 200 else {}
        t.ok(listed.get("web-up", {}).get("path") == "/app/web-up/" and listed["web-up"].get("web"),
             "an online app is a hub card at /app/<id>/", body[:300])
        code, body = F.get(base + "/app/web-up/")
        t.ok(code == 200 and "/api/web-apps/check" in body, "/app/<id>/ serves the one shared page", code)
        code, body = F.get(base + "/api/web-apps/check?id=web-copy&fresh=1")
        d = json.loads(body) if code == 200 else {}
        t.ok(d.get("state") == "local" and d.get("open_url") == up_url,
             "the hub answers the page's question", body[:300])
        code, _ = F.get(base + "/api/web-apps/check?id=nope")
        t.eq(code, 404, "an unknown id is 404, not a crash")
    finally:
        os.environ.pop("MICE_WEB_APPS", None)
        for s in (up, noframe):
            s.shutdown()
            s.server_close()
        path.unlink(missing_ok=True)

    # ---- the page: Chrome 75 safe, four plain notices --------------------------
    page = (F.CODE / "main_python" / "web" / "webapp" / "index.html").read_text(encoding="utf-8")
    script = page.split("<script>", 1)[-1]
    t.ok(not re.search(r"\?\.|\?\?", script), "no ?. or ?? (Chrome 75 on the Android TV)")
    for state in ("no-internet", "site-down", "not-running", "missing", "old-browser"):
        t.contains(page, '"%s"' % state, "the page has words for " + state)
    t.contains(page, "No internet right now", "no internet is said in plain words")
    t.ok('id="siteContainer"' in page and 'id="openBtn"' in page and "Open in a new tab" in page,
         "online app page uses the same card + embedded box + Open in a new tab button as All-Jao Games")
