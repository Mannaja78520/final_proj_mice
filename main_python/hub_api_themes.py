"""The hub's routes for theme packs: list, install, remove, and a pack's pictures.

User 2026-11-23: themes work like VS Code extensions. The logic is
theme_packs.py; this file checks who may change the list and answers.
Reading the list and the pictures is open (a login page needs its colours);
installing or removing needs a hub login or the hub's own page on this PC, the
same rule as hub_api_extensions.
"""
import json

import lang_packs
import theme_packs
import theme_settings

NOT_MINE = object()
_hub = None
PACK_LIMIT = theme_packs.MAX_PACK + 4096


def bind(hub):
    global _hub
    _hub = hub


def packs():
    return _hub.THEME_PACKS


def shared_css_extra():
    """The packs as CSS, appended to /mice.css (hub only, never in a board's flash)."""
    return packs().css().encode("utf-8")


def version():
    """Changes whenever a pack is installed or removed: pages refetch the CSS."""
    return str(len(packs().css()))


class ThemeRoutes:
    def api_themes(self, method, path, q):
        if not path.startswith("/api/themes"):
            return NOT_MINE
        if path == "/api/themes" and method == "GET":
            return self.send_json({"ok": True, "themes": packs().listing()})
        if path == "/api/themes/images" and method == "GET":
            return self.send_json({"ok": True, "images": packs().images((q.get("id") or [""])[0])})
        if path == "/api/themes/settings":
            return self.theme_settings_route(method, q)
        refused = self.start_refused(method)
        if refused is not None:
            return refused
        try:
            if path == "/api/themes/install":
                new_id = packs().install(self.body(PACK_LIMIT))
                return self.send_json({"ok": True, "id": new_id, "themes": packs().listing()})
            if path == "/api/themes/remove":
                d = json.loads(self.body(65536).decode() or "{}")
                packs().remove(str(d.get("id") or ""))
                return self.send_json({"ok": True, "themes": packs().listing()})
        except (ValueError, theme_packs.ThemePackError) as e:   # ThemePackError is a ValueError
            return self.send_json({"ok": False, "error": str(e)})
        return self.send_err("no such route: " + path, 404)

    def theme_settings_route(self, method, q):
        raw_apps = _hub.registry.apps() if _hub.registry else []
        apps = theme_settings.themeable_apps(raw_apps)
        chosen = theme_settings.current(_hub)
        if method == "POST":
            try:
                change = json.loads(self.body(65536).decode() or "{}")
                theme_ids = theme_settings.all_theme_ids(packs(), _hub.SHARED_WEB / "themes.css")
                chosen = theme_settings.validate(
                    change,
                    theme_ids,
                    {a["id"] for a in apps},
                    base_schedule=(chosen.get("event") or {}).get("schedule"),
                )
            except ValueError as e:
                return self.send_json({"ok": False, "error": str(e)}, code=400)
            theme_settings.save(theme_settings.files(_hub.asset, _hub.DATA)[1], chosen)
        page = (q.get("page") or [""])[0]
        app = lang_packs.app_for_page(raw_apps, page) if page else None
        return self.send_json({
            "ok": True,
            "settings": chosen,
            "resolved": theme_settings.resolve_for_page(chosen, app=app),
            "apps": apps,
        })

    def theme_file(self, path):
        """GET /themes/<id>/<file>: a picture a pack names. None when not this route."""
        if not path.startswith("/themes/"):
            return NOT_MINE
        parts = path.split("/")
        got = packs().file(parts[2], parts[3]) if len(parts) == 4 else None
        if not got:
            return self.send_err("no such picture", 404)
        data, ext = got
        return self.send_bytes(data, _hub.MIME.get(ext, "application/octet-stream"))
