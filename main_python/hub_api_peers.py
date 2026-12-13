"""Who else is running on this PC (user 2026-11-23, every app alone AND together).

    GET /api/peers    every live program that announced itself: the full hub,
                      and each app started alone (`--alone <app>`), with what
                      it can do (caps) and where to open it
        ?cap=prize    only the ones that can do that (a program asks "who can
                      give a prize?" and does not care whether it is the hub
                      or the prize machines app by itself)
        ?app=gacha    only that app
    GET /api/lang     the language last picked in any program on this PC; POST {lang, at} records a pick
                      (every app's picker sends it, so one choice makes every app follow)
    GET /api/lang/settings   the Hub's starting language and the apps locked to one language,
                      with the languages and lockable apps to choose from; POST {default, apps}
                      saves them (login: hub_auth GATED_POST). lang_settings.py holds the rule.

Reading is open like the other lists. The records come from peers.py, which
drops the ones whose program has gone, so this is always the true list.
"""
import json
import sys

import lang_settings
import peers

NOT_MINE = object()


class PeersRoutes:
    def api_peers(self, method, path, q):
        if path == "/api/peers" and method == "GET":
            return self.send_json({"ok": True, "peers": peers.peers(
                app=(q.get("app") or [""])[0] or None,
                cap=(q.get("cap") or [""])[0] or None)})
        if path == "/api/lang/settings":
            return self.lang_settings_route(method)
        if path == "/api/lang":
            if method == "GET":
                return self.send_json(dict(peers.lang(), ok=True))
            if method == "POST":
                d = json.loads(self.body().decode() or "{}")
                rec = peers.set_lang(d.get("lang", ""), d.get("at"))
                return self.send_json(dict(rec, ok=bool(rec)))
        return NOT_MINE

    def lang_settings_route(self, method):
        hub = sys.modules[type(self).__module__]          # the main module: asset, DATA, SHARED_WEB, registry
        langs = lang_settings.languages(hub.SHARED_WEB / "lang")
        apps = lang_settings.lockable(hub.registry.apps() if hub.registry else [])
        if method == "POST":
            try:
                change = json.loads(self.body().decode() or "{}")
                chosen = lang_settings.validate(change, {x["code"] for x in langs}, {a["id"] for a in apps})
            except ValueError as e:
                return self.send_json({"ok": False, "error": str(e)}, 400)
            lang_settings.save(lang_settings.files(hub.asset, hub.DATA)[1], chosen)
        return self.send_json({"ok": True, "settings": lang_settings.current(hub),
                               "languages": langs, "apps": apps})
