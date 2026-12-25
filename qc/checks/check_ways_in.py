"""Every app opens by every way in: card, visitor screen, show mode, typed address.

User 2026-12-03: "check that every app can be entered by every way, I tried it
and there were a great many bugs". The real browser + real friend apps version
is tools/entry_check.py (needs them installed); this holds, with a fake booth
and no friend app, each thing that was broken:
  * a booth answers "Kiosk not paired" unless the browser used a one-time code:
    the hub pairs it on the way in, keeps a paired one as it is (pairing again
    signs their admin out), and sends them no cookie but their own;
  * that door is for a browser on this PC, once per address, and in show mode
    only for an app ticked for visitors, never its admin page;
  * in show mode a visitor at the hub's own PC cannot stop the hub or run a lab test;
  * a partner that is not running costs a short connect, not the HTTP timeout
    (the pages waited 4-5 s);
  * /app/<id> without the last slash, whose own files were asked one folder up;
  * a page that uses a colour the theme does not have ("Tap to play" was white on white);
  * from the visitor screen the way back is that screen, with no technical switch.
"""
import json
import os
import re
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import browser
import qc as F

AREA = "hub"
TITLE = "every app opens by every way in (booth pairing, visitor screen, show mode, typed address)"

COOKIE = "pb_device_main"


class _Booth(BaseHTTPRequestHandler):
    """Photobooth's pairing as their code has it (modules/kiosk/api.py)."""
    runtime = None
    codes, seen, paired, busy = 0, [], set(), 0

    def log_message(self, *a):
        pass

    def _end(self, code, body=b"", headers=()):
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):                                       # noqa: N802
        cls = type(self)
        if self.headers.get("X-Photobooth-Launcher") != "launch-me":
            return self._end(401)
        if cls.busy:
            cls.busy -= 1
            return self._end(429)
        cls.codes += 1
        (cls.runtime / "pairing.code").write_text("code-%d" % cls.codes, encoding="utf-8")
        self._end(204)

    def do_GET(self):                                        # noqa: N802
        cls = type(self)
        cookie = self.headers.get("Cookie") or ""
        if self.path == "/api/kiosk/status":
            cls.seen.append(cookie)
            return self._end(200, json.dumps({"paired": cookie.split("=")[-1] in cls.paired}).encode())
        if self.path.startswith("/kiosk/pair"):
            if not self.path.endswith("code=code-%d" % cls.codes):
                return self._end(403)
            token = "tok-%d" % cls.codes
            cls.paired.add(token)
            return self._end(303, b"", [("Location", "/#pair-key=key-%d" % cls.codes), (
                "Set-Cookie", "%s=%s; HttpOnly; Path=/; SameSite=strict" % (COOKIE, token))])
        self._end(200, b"<!doctype html><title>booth</title>booth screen", [("Content-Type", "text/html")])


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def ask(url, body=None, headers=None):
    """A browser nobody signed in with. (status, headers, text)"""
    req = urllib.request.Request(url, data=body, headers=headers or {}, method="GET" if body is None else "POST")
    try:
        with urllib.request.build_opener(_Stay).open(req, timeout=30) as r:
            return r.status, r.headers, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode(errors="replace")


def check_colours(t):
    css = "".join((F.CODE / "shared/web" / n).read_text(encoding="utf-8") for n in ("MICE.css", "themes.css"))
    known = set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
    bad = []
    pages = sorted((F.CODE / "apps").glob("*/index.html")) + sorted((F.CODE / "main_python/web").glob("*/index.html"))
    for p in pages:
        text = p.read_text(encoding="utf-8")
        if "/mice.css" not in text:
            continue
        own = set(re.findall(r"(--[a-z0-9-]+)\s*:", text)) | set(re.findall(r'setProperty\(["\'](--[a-z0-9-]+)', text))
        bad += ["%s %s" % (p.relative_to(F.CODE).as_posix(), v)
                for v in sorted(set(re.findall(r"var\((--[a-z0-9-]+)\)", text)) - known - own)]
    t.ok(len(pages) > 8 and not bad, "every page uses colours and sizes the theme really has", "; ".join(bad))


def run(t):
    check_colours(t)
    base, main = F.start_hub()
    sys.path.insert(0, str(F.CODE / "main_python"))
    import partner_enter
    import partner_launch

    # ---- a partner that is not running is said fast -----------------------------------
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        shut = "http://127.0.0.1:%d/" % s.getsockname()[1]
    at = time.perf_counter()
    up = partner_launch.answers(shut, 5.0)
    took = time.perf_counter() - at
    t.ok(not up and took < 1.0, "a closed port on this PC is known in under a second, not after the timeout",
         "%.2f s" % took)

    box = Path(tempfile.mkdtemp(prefix="mice_qc_ways_"))
    _Booth.runtime = box / "run"
    _Booth.runtime.mkdir()
    (_Booth.runtime / "launcher.token").write_text("launch-me\n", encoding="utf-8")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Booth)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    booth = "http://127.0.0.1:%d" % srv.server_address[1]
    entry = {"name": "Photobooth", "open": booth + "/", "guestPath": "/booth", "admin": booth + "/admin", "api": booth,
             "health": "/api/health", "folder": str(box), "pair": {"cookie": COOKIE, "runtime": "run"},
             "launch": [{"name": "booth", "cwd": "", "run": ["echo"], "check": booth + "/"}]}
    entry["screen"] = booth + "/tv"
    listed = box / "partners.json"
    listed.write_text(json.dumps({"photobooth": entry}), encoding="utf-8")
    was = os.environ.get("MICE_PARTNERS")
    os.environ["MICE_PARTNERS"] = str(listed)
    main.PLAY_GAMES.at = -1e9
    self_was = main.is_self
    live_was = partner_launch.live
    partner_launch.live = lambda pid, cfg: cfg if pid == "photobooth" else live_was(pid, cfg)
    try:
        # ---- the door itself ------------------------------------------------------------
        door = partner_enter.Door(entry)
        _Booth.busy = 1                         # they allow one new code a second
        url, cookies = door.open("admin", "mice_session=secret")
        t.ok(url == booth + "/admin#pair-key=key-1" and len(cookies) == 1 and "tok-1" in cookies[0],
             "an unpaired browser is paired and lands on the page it asked for", "%s %s" % (url, cookies))
        url, cookies = door.open("guest", "mice_session=secret; %s=tok-1" % COOKIE)
        t.ok(url == booth + "/booth" and not cookies and _Booth.codes == 1,
             "a paired browser is let through as it is (pairing again would sign their admin out)",
             "%s codes=%d" % (url, _Booth.codes))
        t.ok(_Booth.seen and not any("secret" in c for c in _Booth.seen), "the hub's own cookie never reaches them",
             str(_Booth.seen))
        (_Booth.runtime / "launcher.token").write_text("old", encoding="utf-8")
        try:
            door.open("open", "")
            said = ""
        except partner_enter.EnterError as e:
            said = str(e)
        t.ok("let this screen in" in said, "a booth that refuses is said in words, not a 500", said)
        (_Booth.runtime / "launcher.token").write_text("launch-me", encoding="utf-8")

        # ---- through the hub, as a browser on this PC -----------------------------------
        page = {"Origin": base, "Content-Type": "application/json"}
        _c, _h, body = ask(base + "/api/partners/enter?id=photobooth&to=open", b"{}", page)
        go = json.loads(body).get("open") or ""
        code, head, landing = ask(go) if go else (0, {}, "")
        t.ok(code == 302 and (head.get("Location") or "").startswith(booth + "/#pair-key=")
             and COOKIE in (head.get("Set-Cookie") or ""),
             "opening the booth from a hub page pairs the browser and arrives at the booth home", "%s %s" % (code, landing[:650] if code != 302 else body))
        code, head, _b = ask(go)
        t.ok(code == 302 and head.get("Location") == "/", "that address works once", "%s %s" % (code, head.get("Location")))
        code, _h, _b = ask(base + "/api/partners/enter?id=photobooth", b"{}", {"Origin": "http://evil.example"})
        t.eq(code, 401, "a website open on this PC cannot open the door")
        def screen_up():
            _c, _h, got = ask(base + "/api/partners/enter?id=photobooth&to=guest", b"{}", page)
            return json.loads(got).get("screen_up")
        up = screen_up()
        listed.write_text(json.dumps({"photobooth": dict(entry, screen=shut + "/tv")}), encoding="utf-8")
        down = screen_up()
        listed.write_text(json.dumps({"photobooth": entry}), encoding="utf-8")
        t.ok(up is True and down is False and "p.screenUp && p.links.screen" in
             (F.CODE / "shared" / "web" / "MICE-ui.js").read_text(encoding="utf-8"),
             "a booth with no TV listener is shown itself, not a blank frame", "%s %s" % (up, down))
        main.is_self = lambda ip: False
        _c, _h, body = ask(base + "/api/partners/enter?id=photobooth", b"{}", page)
        t.ok(not json.loads(body).get("open"), "a phone outside show mode gets no loopback pairing ticket", body[:200])
        _code, _head, guest = ask(base + "/api/partners/enter?id=photobooth&to=guest", b"{}", page)
        t.eq(json.loads(guest).get("screen"), booth + "/tv",
             "an explicit Guest visit on LAN still opens the TV pairing screen with show mode off")
        denied, _head, _body = ask(base + "/api/partners/enter?id=photobooth&to=guest", b"{}", {"Origin": "http://evil.example"})
        t.eq(denied, 401, "guest entry from another site is refused")
        main.is_self = self_was

        # ---- show mode: the visitor's screen is this PC ---------------------------------
        ids = {a["id"] for a in json.loads(F.get(base + "/api/apps?view=guest")[1])["apps"]}
        t.ok("photobooth" in ids and not ids & {"studio", "camera", "voice", "gacha", "tv"},
             "until somebody chooses, visitors are offered only the apps made for them", str(sorted(ids)))
        F.post(base + "/api/extensions/show", b'{"on": true}')
        try:
            q_code, _h, _b = ask(base + "/api/quit", b"{}", page)
            lab, _h, _b = ask(base + "/api/lab-tests/run", b'{"id": "x"}', page)
            adm, _h, _b = ask(base + "/api/partners/enter?id=photobooth&to=admin", b"{}", page)
            ok_, _h, body = ask(base + "/api/partners/enter?id=photobooth&to=guest", b"{}", page)
            t.ok((q_code, lab, adm) == (403, 401, 401), "a visitor cannot stop the hub, run a lab test or open a booth's admin",
                 "%s %s %s" % (q_code, lab, adm))
            t.ok(ok_ == 200 and json.loads(body).get("open"), "a visitor can open a booth that is on their screen", body[:200])
            guest_code, guest_head, _body = ask(json.loads(body)["open"])
            t.ok(guest_code == 302 and (guest_head.get("Location") or "").startswith(booth + "/booth#pair-key="),
                 "a local guest skips the booth home and starts at capture")
            main.is_self = lambda ip: False
            try:
                _code, _head, body = ask(base + "/api/partners/enter?id=photobooth&to=guest", b"{}", page)
                answer = json.loads(body)
                t.ok(answer.get("screen") == booth + "/tv" and not answer.get("open"),
                     "a guest on the network enters the TV pairing page", body[:200])
                code, _head, _body = ask(base + "/api/partners/enter?id=photobooth&to=admin", b"{}", page)
                t.eq(code, 401, "a guest TV cannot open booth admin")
            finally:
                main.is_self = self_was
            F.post(base + "/api/extensions/guest", b'{"ids": ["apoe"]}')
            no, _h, _b = ask(base + "/api/partners/enter?id=photobooth&to=open", b"{}", page)
            t.eq(no, 401, "and not one the organizer took off it")
        finally:
            F.post(base + "/api/extensions/show", b'{"on": false}')
            F.post(base + "/api/extensions/guest", b'{"ids": null}')

        # ---- one app by itself: a way back only while a hub runs ------------------------
        import alone
        import peers
        mode = alone.AloneMode({"id": "tv", "name": "TV", "path": "/app/tv/"}, 8655)
        real, found = peers.peers, []
        peers.peers = lambda app=None, cap=None, skip_port=None: found if app == "hub" else []
        try:
            none = mode.way_back()
            found.append({"url": "http://127.0.0.1:8642"})
            some = mode.way_back()
        finally:
            peers.peers = real
        ui = (F.CODE / "shared/web/MICE-ui.js").read_text(encoding="utf-8")
        t.ok(b'"home": ""' in none and b"8642/" in some and "!(alone && !alone.home)" in ui,
             "an app running by itself shows the way back only while a hub is there to go to", "%s %s" % (none, some))

        # ---- typed addresses ------------------------------------------------------------
        code, head, _b = ask(base + "/app/gacha?from=guest")
        t.ok(code == 302 and head.get("Location") == "/app/gacha/?from=guest",
             "an address typed without the last slash reaches the app with its own files", "%s %s" % (code, head.get("Location")))

        # ---- a page that froze reads the hub's answer before it gives up -----------------
        if browser.available():
            import fake_serial
            fake_serial.reset()
            browser.raw_page("""<body><script src="/MICE-ui.js"></script><script>
              addEventListener("load", async () => {
                await qcWaitFor(() => window.MICE && MICE.Api, 8000);
                const going = MICE.Api.get("/api/version", {timeout: 300});
                const until = Date.now() + 2500;
                while (Date.now() < until) { /* frozen, as while Windows loads a font */ }
                const a = await going;
                qcMark("FROZE " + a.ok); qcMark("done");
              });</script>""", base, seconds=20)
            t.ok(any(m.startswith("FROZE true") for m in fake_serial.qc_marks),
                 "a page that was frozen past its timeout still uses the answer that came", str(fake_serial.qc_marks[-3:]))

        # ---- the visitor's page in a real browser ---------------------------------------
        if browser.available():
            for q, back, switch in (("?from=guest", "/guest/", False), ("", "/", True)):
                out = box / ("dom%d.html" % len(q))
                browser.dump_dom(base + "/app/photobooth/" + q, str(box / ("prof%d" % len(q))), str(out), 6000)
                dom = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
                at_ = re.search(r'<a class="topbar-home"[^>]*href="([^"]+)"', dom)
                t.ok(bool(at_) and at_.group(1) == back and ('id="advOn"' in dom) == switch,
                     "%s: the way back is %s%s" % ("from the visitor screen" if q else "opened by itself", back,
                                                   "" if switch else ", with no technical switch"),
                     at_.group(0) if at_ else dom[:200])
                if q:
                    t.ok('class="topbar-peek"' in dom and not re.search(r'<body[^>]*head-open', dom),
                         "and the visitor head starts closed: only the way back and the small dots", dom[dom.find("topbar-home") - 100:][:400])
                    cfg = main.read_page_access().get("guestHeader") or {}
                    t.ok(bool(cfg.get("revealKey")), "and the key that opens the rest of the head is set in page_access.json", str(cfg))
                    t.ok('id="mice-stage"' in dom, "and the booth's own screen is inside the page, under the way back", dom[-400:])
    finally:
        main.is_self = self_was
        partner_launch.live = live_was
        srv.shutdown()
        if was is None:
            os.environ.pop("MICE_PARTNERS", None)
        else:
            os.environ["MICE_PARTNERS"] = was
        main.PLAY_GAMES.at = -1e9
