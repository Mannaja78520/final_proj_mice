"""Walk this PC's browser into a partner that only lets PAIRED browsers in.

Photobooth answers "Kiosk not paired" on every screen (booth and admin) until
the browser has used a one-time code its own start script opened. Coming in by
any other way - the hub's card, the guest screen, a second browser, a booth
that was already running, or after the OTHER booth (both use one cookie name on
127.0.0.1) - met that wall (user 2026-12-03). So the hub does what their start
script does, at the moment somebody opens the booth, by any route:

  1. is this browser paired? Ask them, with their own cookie (cookies on
     127.0.0.1 are shared by every port, so the hub is sent it too);
  2. if not: ask for a new one-time code with the launcher token from their
     runtime folder (`pair.runtime` in config/partners.json) and use it;
  3. send the browser on to the page it wanted, with their cookie and key.

Their files are only read. The booth listens on this PC alone, so only a
browser on this PC can be let in; the code is used inside the hub and never
leaves it. A page opened as localhost or by this PC's network name cannot keep
a cookie for 127.0.0.1, so the last step is a one-time hub address there.
"""
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookies import SimpleCookie
from pathlib import Path

TICKET_SECONDS = 60
TIMEOUT = 5
LAUNCHER_HEADER = "X-Photobooth-Launcher"


def screen_url(url, hub_address):
    """The LAN booth listener accepts an IP address even when the Hub uses mDNS."""
    target = urllib.parse.urlsplit(url)
    if target.hostname == "127.0.0.1" and ":" not in hub_address:
        return target._replace(netloc=f"{hub_address}:{target.port}").geturl()
    return url


class EnterError(Exception):
    """Words for the person; `detail` for the technical switch."""

    def __init__(self, words, detail=""):
        super().__init__(words)
        self.detail = detail


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kw):
        return None             # the redirect itself carries the key


class Door:
    """One partner's pairing, from its config/partners.json entry."""

    def __init__(self, entry):
        self.entry = entry
        self.pair = entry.get("pair") or {}
        self.api = str(entry.get("api") or "").rstrip("/")
        self.cookie = str(self.pair.get("cookie") or "")
        self.runtime = Path(entry.get("folder") or "") / str(self.pair.get("runtime") or "")
        self._opener = urllib.request.build_opener(_Stay)

    def target(self, which):
        url = self.entry.get("open" if which == "guest" else which) if which in ("open", "guest", "admin") else ""
        guest_path = self.entry.get("guestPath") if which == "guest" else None
        if url and guest_path:
            url = urllib.parse.urljoin(url, guest_path)
        if not url:
            raise EnterError("This app has no such page.", str(which))
        return url

    def _ask(self, path, headers=None, method="GET"):
        req = urllib.request.Request(self.api + path, method=method, headers=headers or {},
                                     data=b"" if method == "POST" else None)
        try:
            with self._opener.open(req, timeout=TIMEOUT) as r:
                return r.status, r.headers, r.read(65536)
        except urllib.error.HTTPError as e:
            return e.code, e.headers, b""
        except OSError as e:
            raise EnterError("The app is not running yet.", "%s: %s" % (self.api, e)) from None

    def mine(self, cookie_header):
        """Their cookie out of everything the browser sent us, and nothing else."""
        jar = SimpleCookie()
        try:
            jar.load(cookie_header or "")
        except Exception:                                    # noqa: BLE001
            return ""
        return jar[self.cookie].value if self.cookie in jar else ""

    def paired(self, cookie_header):
        token = self.mine(cookie_header)
        if not token:
            return False
        code, _h, body = self._ask("/api/kiosk/status", {"Cookie": "%s=%s" % (self.cookie, token)})
        try:
            return code == 200 and json.loads(body.decode()).get("paired") is True
        except (ValueError, AttributeError):
            return False

    def _secret(self, name):
        try:
            return (self.runtime / name).read_text(encoding="utf-8").strip()
        except OSError as e:
            raise EnterError("The booth did not let this screen in. Close it and open it again.",
                             str(e)) from None

    def open(self, which, cookie_header):
        """(address, cookies to set). Pairs this browser when it is not."""
        url = self.target(which)
        if self.paired(cookie_header):
            return url, []
        for wait in (0, 1.1, 1.1):              # they allow one new code a second
            time.sleep(wait)
            code, _h, _b = self._ask("/kiosk/pairing-code/rotate",
                                     {LAUNCHER_HEADER: self._secret("launcher.token")}, "POST")
            if code != 429:
                break
        if code not in (200, 204):
            raise EnterError("The booth did not let this screen in. Close it and open it again.",
                             "pairing-code/rotate answered %s" % code)
        code, headers, _b = self._ask("/kiosk/pair?code=" +
                                      urllib.parse.quote(self._secret("pairing.code"), safe=""))
        key = urllib.parse.urlsplit(headers.get("Location") or "").fragment
        if code not in (302, 303) or not key:
            raise EnterError("The booth did not let this screen in. Press the button to try again.",
                             "kiosk/pair answered %s" % code)
        # Their page takes the key from the address on any of its screens.
        return url.split("#")[0] + "#" + key, headers.get_all("Set-Cookie") or []


class Tickets:
    """One-time addresses: who may enter is decided when one is made."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._lock = threading.Lock()
        self._open = {}

    def make(self, pid, which):
        now = self.clock()
        with self._lock:
            self._open = {k: v for k, v in self._open.items() if v[2] > now}
            t = secrets.token_urlsafe(24)
            self._open[t] = (pid, which, now + TICKET_SECONDS)
        return t

    def use(self, ticket):
        with self._lock:
            got = self._open.pop(ticket, None)
        return got[:2] if got and got[2] > self.clock() else None


TICKETS = Tickets()
