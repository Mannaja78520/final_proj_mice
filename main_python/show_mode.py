"""Customer "show mode": a visitor sees only the play pages an admin ticked.

The admin signs in at /admin. This hides SCREENS; what may be changed is still
decided by hub_auth. Friend apps on their own ports are outside the hub.
"""
from urllib.parse import quote, unquote


class ShowMode:
    HOME = "/guest/"
    ADMIN = "/admin"
    # pages every visitor may open besides the ticked apps
    OPEN = ("guest", "admin", "help")

    def __init__(self, ext):
        self.ext = ext

    def on(self):
        return bool(self.ext.state().get("showMode"))

    def refused_to(self, path, query=""):
        """Where a refused visitor goes. The front page is the play page. Any
        other screen was asked for by name (a Hub card, a typed address), so it
        goes to the sign-in, which opens it afterwards: a silent jump to the
        play page looked like a broken button (2026-12-31)."""
        if path in ("/", "/hub"):
            return self.HOME
        want = path + ("?" + query if query else "")
        return self.ADMIN + "?next=" + quote(want, safe="/")

    def allows(self, path, apps):
        """May a visitor GET this address? apps = the visible app cards, or a
        function that lists them: only a screen needs the list, and a page asks
        for twenty scripts and pictures that do not.

        Scripts and pictures stay readable; only screens are held back."""
        parts = [p for p in unquote(path).split("/") if p]
        if ".." in parts:
            return False
        last = parts[-1] if parts else ""
        if "." in last and not last.lower().endswith((".html", ".htm")):
            return True
        if not parts:
            return False
        if parts[0] in self.OPEN:
            return True
        apps = apps() if callable(apps) else apps
        ids = {a.get("id") for a in self.ext.guest_apps(apps)}
        if parts[0] in ("app", "play"):
            return len(parts) > 1 and parts[1] in ids
        return any(str(a.get("path") or "").strip("/").split("/")[0] == parts[0]
                   for a in apps if a.get("id") in ids)
