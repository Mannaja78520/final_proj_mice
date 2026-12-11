"""The hub's routes for this PC's apps: list, add, remove, restore, update (A51-2).

User 2026-10-27: the hub is the centre; an app is added by pointing at its
folder (or by its own installer calling the same route), removed by taking it
off this PC's list, and updated from the hub. The logic is extensions.py;
this file only checks who may ask and answers.

Changing the list needs a hub login, or the hub's own page on this PC - the
same rule as starting a partner program (hub_api_apps.start_refused). Reading
it is open like /api/apps: there is nothing secret in a folder name.
"""
import json

NOT_MINE = object()   # no route here matched: api() carries on
_hub = None           # the main module, set by bind()


def bind(hub):
    global _hub
    _hub = hub


def listing(include_found=False):
    """Every app the hub knows, with whether this PC shows it, plus the
    partners and (when requested) the folders that hold an app not added yet."""
    ext = _hub.EXT
    partners = ext.partners_here(_hub._partner_templates())
    visible = _hub.hub_apps(partners=partners)
    shown = {a.get("id") for a in visible}
    st = ext.state()
    guest = st.get("guest")
    guest_set = {a.get("id") for a in ext.guest_apps(visible)}
    apps = [{"id": a.get("id"), "name": a.get("name"), "icon": a.get("icon"), "image": a.get("image"),
             "blurb": a.get("blurb"), "needs": a.get("needs") or "",
             "shown": a.get("id") in shown, "guest": a.get("id") in guest_set,
             "web": bool(a.get("web")), "tech": bool(a.get("tech")), "added": bool(a.get("added"))}
            for a in _hub.hub_apps(everything=True)]
    outside = [{"id": k, "name": v.get("name") or k, "folder": v.get("folder") or "",
                "installed": bool(v.get("installed")),
                "update": bool(ext.update_command(k, v)[1])}
               for k, v in partners.items() if isinstance(v, dict)]
    return {"ok": True, "apps": apps, "partners": outside, "hidden": st["hidden"],
            "guest": guest, "guestTheme": st["guestTheme"], "showMode": st["showMode"], "added": st["added"],
            "found": ext.candidates() if include_found else []}


def check_all():
    """Ask every app that can be updated whether a newer version is waiting.
    Keyed by the id the page uses for its Update button (partner id, or the
    added app's id)."""
    ext = _hub.EXT
    partners = _hub.read_partners().get("partners") or {}
    out = {}
    for pid, v in partners.items():
        if isinstance(v, dict) and v.get("installed"):
            out[pid] = ext.check(pid, v)
    for aid in ext.state()["added"]:
        if aid not in out:
            out[aid] = ext.check(aid)
    return {"ok": True, "results": out}


class ExtensionRoutes:
    def _ext_body(self):
        try:
            return json.loads(self.body(65536).decode() or "{}")
        except ValueError:
            return {}

    def api_extensions(self, method, path, q):
        if not path.startswith("/api/extensions"):
            return NOT_MINE
        if path == "/api/extensions" and method == "GET":
            want_found = (q.get("found") or [""])[0] == "1"
            return self.send_json(listing(include_found=want_found))
        refused = self.start_refused(method)       # POST, logged in or this PC
        if refused is not None:
            return refused
        ext = _hub.EXT
        # In show mode the visitor's screen is often this PC itself, so "this
        # PC" is no proof: changing the list (or the mode) needs a real login.
        if (path in ("/api/extensions/show", "/api/extensions/guest-theme") or ext.state()["showMode"]) and not self.logged_in():
            self.drain()
            return self.send_bytes(json.dumps(
                {"ok": False, "need_login": True, "error": "log in first"}).encode(),
                _hub.MIME[".json"], 401)
        d = self._ext_body()
        try:
            if path == "/api/extensions/add":
                got = ext.add(d.get("folder") or "")
                return self.send_json({"ok": True, "app": got, "list": listing()})
            if path == "/api/extensions/remove":
                ext.remove(d.get("id") or "")
                return self.send_json({"ok": True, "list": listing()})
            if path == "/api/extensions/restore":
                ext.restore(d.get("id") or "")
                return self.send_json({"ok": True, "list": listing()})
            if path == "/api/extensions/show":
                ext.set_show_mode(d.get("on") is True)
                return self.send_json({"ok": True, "list": listing()})
            if path == "/api/extensions/guest-theme":
                ext.set_guest_theme(d.get("theme"))
                return self.send_json({"ok": True, "list": listing()})
            if path == "/api/extensions/guest":
                ext.set_guest(d.get("ids"))
                return self.send_json({"ok": True, "list": listing()})
            if path == "/api/extensions/update":
                pid = d.get("id") or ""
                entry = (_hub.read_partners().get("partners") or {}).get(pid)
                return self.send_json(ext.update(pid, entry))
            if path == "/api/extensions/check":
                return self.send_json(check_all())
            if path == "/api/extensions/pick":
                return self.send_json(self._pick_folder())
        except ValueError as e:
            return self.send_json({"ok": False, "error": str(e)})
        return self.send_err("no such route: " + path, 404)

    def _pick_folder(self):
        """The PC's own folder dialog, for a person sitting at this PC. A
        phone cannot open a dialog on the PC, so it types the folder."""
        if not _hub.is_self(self.client_address[0]):
            return {"ok": False, "error": "the folder dialog opens only on the PC itself"}
        try:
            import tkinter
            from tkinter import filedialog
            root = tkinter.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="Choose the app's folder")
            root.destroy()
        except Exception as e:                              # noqa: BLE001
            return {"ok": False, "error": "no folder dialog here (%s): type the folder" % e}
        return {"ok": bool(folder), "folder": folder or ""}
