"""The hub's routes for the app launcher, page access, partners and the voice helper.

Moved out of main.py's Handler.api() on 2026-09-22 (A26-93). Handler inherits
AppRoutes, and api() asks it before carrying on down its own chain. Names
that live in main.py are read late through _hub, so a check that swaps
main.<name> reaches this code too.
"""
from pathlib import Path
import html
import json
import os
import shutil
import ai_status
import command_room
import tech_room
import peers
import partner_enter
import show_mode
import hub_api_resources
import lab_test_api
import subprocess
import sys
import urllib.request

NOT_MINE = object()   # no route here matched: api() carries on
_hub = None           # the main module, set by bind()


def bind(hub):
    global _hub
    _hub = hub


def _lab_catalog():
    roots = [_hub.DATA, *getattr(_hub, "_ROOTS", ())]
    asset_dir = _hub.asset("config", "lab_tests.d")
    asset_root = asset_dir.parents[1] if asset_dir else _hub.DATA
    return lab_test_api.LabTestCatalog(_hub.DATA, asset_root=asset_root, roots=roots)


class AppRoutes:
    def visitor_here(self):
        """In show mode, is this a browser nobody signed in with? Then "this PC"
        proves nothing: the visitor's screen IS this PC. A program on it sends
        no Origin, a browser's POST always does."""
        return bool(_hub.EXT.state()["showMode"] and not self.logged_in()
                    and self.headers.get("Origin"))

    def visitor_may_open(self, pid):
        """A visitor may start and enter an app the organizer ticked for them."""
        return self.origin_is_hub() and pid and any(
            a.get("needs") == pid for a in _hub.EXT.guest_apps(
                [a for a in _hub.hub_apps() if a.get("show", True)]))

    def start_refused(self, method, pid="", *, guest=False):
        """None when allowed, True after a refusal has already been sent.

        POST only, so an <img> on any website cannot start one. With no login,
        only the hub's own page or a program at this PC: a website open in
        this PC's browser comes from 127.0.0.1 too (2026-09-29).
        """
        if method != "POST":
            self.send_err("starting a program needs POST", 405)
            return True
        if self.visitor_here() or guest:
            if self.headers.get("Origin") and self.visitor_may_open(pid):
                return None
        elif self.logged_in() or (_hub.is_self(self.client_address[0])
                                  and self.origin_is_hub()):
            return None
        self.drain()
        self.send_bytes(json.dumps(
            {"ok": False, "need_login": True,
             "error": "log in first, or open this on the PC itself"}).encode(),
            _hub.MIME[".json"], 401)
        return True

    def api_apps(self, method, path, q):
        if path == "/api/ai-status" and method == "GET":
            # Task handoff text is visible only to a Hub administrator.
            user = self.logged_in_user()
            if not user:
                return self.send_err("Sign in to view AI work.", 401)
            if not _hub.auth().is_super(user):
                return self.send_err("Ask a Hub administrator to view AI work.", 403)
            return self.send_json(ai_status.AiStatus.from_config(
                _hub.DATA, _hub.asset("config", "ai_status.json")).read())

        if path == "/api/room" and method == "GET":
            # staff only: the numbers and faults are not for visitors
            if not self.logged_in():
                return self.send_err("Sign in to view the command room.", 401)
            return self.send_json(command_room.CommandRoom(_hub).read(
                here=_hub.is_self(self.client_address[0]),
                # AI work is for administrators only, the same as /api/ai-status
                admin=_hub.auth().is_super(self.logged_in_user())))

        if path == "/api/tech-room" and method == "GET":
            # staff only; the log lines are for administrators
            if not self.logged_in():
                return self.send_err("Sign in to view the technician page.", 401)
            return self.send_json(tech_room.TechRoom(_hub).read(
                admin=_hub.auth().is_super(self.logged_in_user())))

        if path == "/api/lab-tests" and method == "GET":
            return self.send_json({"ok": True, "tests": _lab_catalog().list_tests()})

        if path == "/api/lab-tests/run":
            refused = self.start_refused(method)
            if refused is not None:
                return refused
            try:
                body = json.loads(self.body(16384).decode() or "{}")
            except ValueError:
                body = {}
            try:
                res = _lab_catalog().run(
                    str(body.get("id") or ""), mode=str(body.get("mode") or "dry_run"))
            except ValueError as e:
                return self.send_json({"ok": False, "error": str(e)}, 400)
            return self.send_json(res)

        if path == "/api/apps":
            # what the hub page offers to open — rendered from the registry, so
            # a new app appears without editing hub.html
            if not _hub.registry:
                return self.send_json({"ok": False, "apps": [],
                                       "error": "registry unavailable"})
            # A MALFORMED app.json IS THE LIKELY FAULT, and it used to be the
            # worst-reported one: registry.apps() raises RegistryError naming
            # the file and the line, nothing caught it, the request became a
            # 500, and the page said *the hub may have stopped* - which is
            # false, and throws away the only detail that fixes it. Answer with
            # the reason instead, so the screen can print the file and line.
            try:
                # this PC's list (A51-2): removed ones and ones whose
                # partner is not installed here are left out
                view = (q.get("view") or [""])[0]
                visible = [a for a in _hub.hub_apps() if a.get("show", True)]
                if view == "guest":
                    visible = _hub.EXT.guest_apps(visible)
                mode = _hub.ALONE[0]
                if mode and len({p.get("app") for p in peers.peers()} | {mode.app["id"]}) < 2:
                    # one app alone has nothing to gather in one place
                    visible = [a for a in visible if a.get("id") != "room"]
                out = [{k: a.get(k) for k in ("id", "name", "blurb", "icon", "image",
                                              "path", "order", "help", "web",
                                              "needs_internet", "tech")}
                       for a in _hub.EXT.tell_apart(visible)]
                out.sort(key=lambda a: (a["order"], (a["name"] or "").lower()))
            except Exception as e:                          # noqa: BLE001
                return self.send_json({"ok": False, "apps": [],
                                       "error": str(e)[:300]})
            result = {"ok": True, "apps": out, "view": view or "hub"}
            if view == "guest":
                result["guestTheme"] = _hub.EXT.state()["guestTheme"]
            return self.send_json(result)

        if path == "/api/access":
            # Which pages work with no login, and which cards on the hub ask
            # first. Open on purpose: a page has to be able to draw itself
            # before anybody has signed in, and this says nothing secret - it
            # is the same list a person can read on the help page.
            #
            # Read per request, never cached: a designer editing the file
            # should see the screen change on the next refresh, not after a
            # restart. That is the same bargain config/voice.json already made.
            return self.send_json(_hub.read_page_access())

        if path == "/api/partners":
            # Where each outside program lives, and what each of its event
            # sources can and cannot report. Open like /api/access and for the
            # same reason: a page shows the tile before anybody has signed in,
            # and there is nothing secret in an address.
            return self.send_json(_hub.read_partners())

        if path == "/api/partners/version":
            # Which version of theirs is installed, read from files in their
            # folder - never by running git there (A9). Only tells.
            pid = (q.get("id") or [""])[0]
            entry, error = _hub.read_partner(pid)
            if not entry:
                return self.send_json({"ok": False, "error": error})
            return self.send_json(_hub.partner_version.report(entry))

        if path in ("/api/web-apps", "/api/web-apps/check"):
            # An online app (config/web_apps.json): can it open, and if not, is
            # it this PC's internet or their site (user 2026-12-01: say "no
            # internet" in plain words, not just an error). Open like
            # /api/partners/health: the page asks before anybody signs in.
            pid = (q.get("id") or [""])[0]
            if path == "/api/web-apps":
                return self.send_json({"ok": True, "apps": list(_hub.WEB_APPS.entries().values())})
            fresh = (q.get("fresh") or [""])[0] == "1"
            got = _hub.WEB_APPS.check(pid, fresh=fresh)
            return self.send_json(got, 200 if got.get("ok") else 404)

        if path == "/api/partners/health":
            # Is it up, asked BY THE HUB (A41-2). The app pages used to probe
            # 127.0.0.1 from the browser, which on a phone opened from the
            # hub's QR is the phone itself: always "not running". Read-only
            # and open, like /api/partners.
            pid = (q.get("id") or [""])[0]
            entry, error = _hub.read_partner(pid)
            if not entry:
                return self.send_json({"ok": False, "error": error})
            # read_partner() already moved api/open to where it answered last.
            url = (entry.get("api") or entry.get("open") or "").rstrip("/") + (entry.get("health") or "/")
            return self.send_json({"ok": True, "up": _hub.partner_launch.answers(url, 1.0),
                                   "checked": url})

        if path == "/api/quit":
            # ONE-CLICK STOP (user 2026-11-22). Only from this PC itself and
            # never by a link on a website (POST + our own origin): a phone on
            # the WiFi must not be able to shut the venue's hub down.
            if method != "POST" or self.visitor_here() or not (
                    _hub.is_self(self.client_address[0]) and self.origin_is_hub()):
                self.drain()
                return self.send_err("stopping the hub is only possible from the hub's own PC", 403)
            try:                    # {"all": false} = the supervisor restarting us, apps stay
                everything = json.loads(self.body(4096) or b"{}").get("all", True)
            except (ValueError, AttributeError):
                everything = True
            names = _hub.stop_hub(everything=bool(everything))
            return self.send_json({"ok": True, "stopped": names})

        if path == "/api/partners/start":
            # Starts a configured outside program on THIS PC. No hub login
            # from this PC itself (user 2026-09-17: Reconize and Jao have
            # their own logins); from the network it still needs one.
            pid = (q.get("id") or [""])[0]
            refused = self.start_refused(method, pid, guest=(q.get("view") or [""])[0] == "guest")
            if refused is not None:
                return refused
            entry, error = _hub.read_partner(pid)
            if not entry:
                return self.send_json({"ok": False, "error": error})
            return self.send_json(_hub.partner_launch.start(pid, entry, (q.get("try") or [""])[0]))

        if path == "/api/partners/enter":
            # An app that only lets paired browsers in (partner_enter.py). Who
            # may come in is decided here; the address it answers works once.
            pid, which = (q.get("id") or [""])[0], (q.get("to") or ["open"])[0]
            public = which in ("open", "guest")
            refused = self.start_refused(method, pid if public else "", guest=which == "guest")
            if refused is not None:
                return refused
            entry, error = _hub.read_partner(pid)
            if not entry or not entry.get("pair"):
                return self.send_json({"ok": False, "error": error or "this app needs no pairing"})
            if not _hub.is_self(self.client_address[0]):
                screen = (entry.get("screen") or "") if public else ""
                return self.send_json({"ok": False, "only_here": True,
                                       "screen": partner_enter.screen_url(screen, self.connection.getsockname()[0])
                                       if _hub.partner_launch.answers(screen) else "", "error":
                                       "This opens on the PC it runs on. Use that PC's screen."})
            home = "http://127.0.0.1:%d" % _hub.PORT
            # A booth set up without its TV listener: the page must not frame it.
            screen = (entry.get("screen") or "") if public else ""
            return self.send_json({"ok": True, "home": home,
                                   "screen_up": bool(screen) and _hub.partner_launch.answers(screen),
                                   "open": "%s/api/partners/go?t=%s"
                                   % (home, partner_enter.TICKETS.make(pid, which))})

        if path == "/api/partners/go" and method == "GET":
            got = partner_enter.TICKETS.use((q.get("t") or [""])[0])
            if not got or not _hub.is_self(self.client_address[0]):
                return self.send_redirect(show_mode.ShowMode.HOME if self.visitor_here() else "/")
            entry, error = _hub.read_partner(got[0])
            try:
                if not entry:
                    raise partner_enter.EnterError(error)
                where, cookies = partner_enter.Door(entry).open(got[1], self.headers.get("Cookie"))
            except partner_enter.EnterError as e:
                page = _hub.fallback().render_html(502, detail=str(e))
                return self.send_bytes(page.encode("utf-8"), _hub.MIME[".html"], 502)
            return self.send_redirect(where, headers=[("Set-Cookie", c) for c in cookies])

        if path == "/api/fallback" and method == "GET":
            fb = _hub.fallback()
            return self.send_json({"ok": True, "fallback": fb.load(), "defaults": fb.defaults()})

        if path == "/api/fallback" and method == "POST":
            refused = self.start_refused(method)
            if refused is not None:
                return refused
            try:
                body = json.loads(self.body(32768).decode("utf-8") or "{}")
                saved = _hub.fallback().save(body)
            except ValueError as exc:
                return self.send_err(str(exc), 400)
            return self.send_json({"ok": True, "fallback": saved})

        if path == "/api/fallback/reset" and method == "POST":
            refused = self.start_refused(method)
            if refused is not None:
                return refused
            self.drain()
            return self.send_json({"ok": True, "fallback": _hub.fallback().reset()})

        if path == "/api/voice/start" and method == "POST":
            # One owner of the helper's process (main_python/voice_helper.py):
            # a second press while it starts is "starting", never a second copy.
            got = _hub.VOICE_HELPER.start(replace_stuck=True)
            if not got.get("ok"):
                return self.send_err(got.get("error") or "could not start voice service", 500)
            return self.send_json(got)

        if path == "/api/voice/helper" and method == "GET":
            # Is it running, starting (for how long), or did it stop - and its
            # last printed lines, which can hold what someone said: login only.
            got = _hub.VOICE_HELPER.state()
            if not self.logged_in():
                got.pop("tail", None)
                got.pop("log", None)
            return self.send_json(dict(got, ok=True))

        if path == "/api/voice/stop" and method == "POST":
            base, _ = _hub.voice_service_url()
            if base:
                try:
                    req = urllib.request.Request(base + "/stop", data=b"{}", method="POST")
                    with urllib.request.urlopen(req, timeout=2.0) as r:
                        pass
                except Exception:
                    pass
            if os.name == "nt":
                try:
                    cmd = (
                        "Get-CimInstance Win32_Process | "
                        "Where-Object { $_.CommandLine -like '*apps*voice*service.py*' } | "
                        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
                    )
                    subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                                   capture_output=True, timeout=5,
                                   creationflags=_hub.NO_WINDOW)
                except Exception:
                    pass
            return self.send_json({"ok": True, "message": "voice service stopped"})

        if path == "/api/all-jao/start":
            refused = self.start_refused(method, "all-jao")
            if refused is not None:
                return refused
            # The same starter as every partner: the command and the port come
            # from config/partners.json (node server.cjs, 4173 since 2026-11-05).
            # The game server inherits this hub's GACHA_WEBHOOK_TOKEN.
            entry, _error = _hub.read_partner("all-jao")
            if not entry:
                return self.send_err("config/partners.json has no all-jao entry", 404)
            got = _hub.partner_launch.start("all-jao", entry, (q.get("try") or [""])[0])
            return self.send_json(got, 200 if got.get("ok") else 404)

        if path in ("/api/reconize/start", "/api/partner/reconize/start"):
            refused = self.start_refused(method)
            if refused is not None:
                return refused
            # The same starter /api/partners/start uses, so Reconize comes up
            # HIDDEN and its folder and port are read from
            # config/partners.json. It used to run their start.bat, which opens
            # two `cmd /k` windows and a Chrome tab nobody asked for, and it
            # carried its own copy of the folder and the port - two places to
            # disagree with the one list (user 2026-09-18: *make it in background*).
            entry, error = _hub.read_partner("reconize")
            if not entry:
                return self.send_err(error, 404)
            return self.send_json(_hub.partner_launch.start("reconize", entry))

        if path == "/api/voice" or path.startswith("/api/voice/"):
            return self.voice_proxy(method, path, q)

        return NOT_MINE
