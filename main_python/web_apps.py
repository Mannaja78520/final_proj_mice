"""Web apps that live on the internet, not in a folder here (user 2026-12-01).

The friend's newest game site (APOE) is deployed on GitHub Pages and updates
itself on every push of theirs: nothing to install, start or update on this PC.
User: *open it from our main app, and support this kind of app too*. So an
online app is one entry in config/web_apps.json (name, address, icon), never
code, and the next one (their Photobooth, after it moves) is one more entry.

The hub, not the browser, answers "can it open?", in plain words:
  ready        the address answers
  local        the online one does not, but the venue's own copy does
  no-internet  it needs the internet and this PC has none
  site-down    the internet works, their site does not answer
  not-running  a LAN/local address (needs no internet) that does not answer
The page adds one of its own: this screen's Chrome is older than min_chrome.
User 2026-12-01: an app that needs no internet must open as usual: an address
on this PC or the venue LAN never says "no internet" (needs_internet()).
"""
import ipaddress
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
# Answers short: the page waits on this. 3 s covers a slow venue line (GitHub
# Pages measured 0.32 s from the cloud, 2026-12-01) without a long blank page.
TIMEOUT = 3.0
CACHE_S = 10.0          # the hub list and the page ask often; the net does not change that fast
# Used only when the file names none: three owners, so one blocked host is not "no internet".
INTERNET_CHECK = ("https://www.gstatic.com/generate_204",
                  "https://cloudflare.com/cdn-cgi/trace",
                  "https://www.msftconnecttest.com/connecttest.txt")
OPEN_MODES = ("auto", "frame", "tab")
# User 2026-12-02: *check everything from Chrome 93 up*. A screen older than an
# app's min_chrome is told to update its browser instead of showing a blank page.
MIN_CHROME = 93


def is_web_address(url):
    try:
        u = urllib.parse.urlsplit(str(url or ""))
    except ValueError:
        return False
    return u.scheme in ("http", "https") and bool(u.hostname)


def needs_internet(url):
    """False for this PC, the venue LAN and one-word names (a PC on the LAN)."""
    host = (urllib.parse.urlsplit(str(url or "")).hostname or "").lower()
    if not host or host == "localhost" or "." not in host or host.endswith((".local", ".lan", ".home")):
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return True
    return not (ip.is_private or ip.is_loopback or ip.is_link_local)


def frame_allowed(headers):
    """Their page may sit inside ours unless it says no (X-Frame-Options / CSP)."""
    xfo = (headers.get("X-Frame-Options") or "").strip().lower()
    if xfo in ("deny", "sameorigin"):
        return False
    for part in (headers.get("Content-Security-Policy") or "").split(";"):
        bits = part.strip().split()
        if bits and bits[0].lower() == "frame-ancestors":
            return "*" in bits[1:]
    return True


def probe(url, timeout=TIMEOUT):
    """(answers, frame_allowed, ms, detail). A 401/403 is a login page: up."""
    t0 = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "MICE-hub/1 (web app check)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ok, frame, detail = r.status < 400, frame_allowed(r.headers), "HTTP %d" % r.status
    except urllib.error.HTTPError as e:
        ok, frame, detail = e.code in (401, 403), frame_allowed(e.headers or {}), "HTTP %d" % e.code
    except Exception as e:                                   # noqa: BLE001
        ok, frame, detail = False, True, "%s: %s" % (type(e).__name__, str(e)[:160])
    return ok, frame, int((time.monotonic() - t0) * 1000), detail


class WebApps:
    """config/web_apps.json -> hub cards + a cached "can it open?" per app."""

    def __init__(self, path, page_dir, load, probe_fn=probe, clock=time.monotonic):
        self.path = path              # () -> Path of config/web_apps.json (QC swaps it)
        self.page_dir = Path(page_dir)  # the ONE page every online app is opened through
        self.load = load              # registry.load: JSON with // comments
        self.probe = probe_fn
        self.clock = clock
        self._cache = {}              # url -> (time, result)
        self._lock = threading.Lock()

    # ---- the list ----------------------------------------------------------
    def config(self):
        try:
            got = self.load(Path(self.path()), {}) or {}
        except Exception as e:                               # noqa: BLE001
            return {"apps": {}, "error": "config/web_apps.json could not be read (%s)" % e}
        return got if isinstance(got, dict) else {"apps": {}}

    def entries(self):
        """{id: entry} for every valid entry; a broken one is left out, not fatal."""
        out = {}
        cfg = self.config()
        floor = cfg.get("min_chrome", MIN_CHROME)
        for app_id, e in (cfg.get("apps") or {}).items():
            if not (isinstance(e, dict) and ID.match(str(app_id)) and is_web_address(e.get("url"))):
                continue
            local = e.get("local") or ""
            need = e.get("needs_internet")
            out[app_id] = dict(e, id=app_id,
                               local=local if is_web_address(local) else "",
                               needs_internet=bool(needs_internet(e["url"]) if need is None else need),
                               open=e.get("open") if e.get("open") in OPEN_MODES else "auto",
                               query=e.get("query") if isinstance(e.get("query"), dict) else {},
                               min_chrome=e.get("min_chrome", floor) if isinstance(e.get("min_chrome", floor), int) else MIN_CHROME)
        return out

    def cards(self):
        """Registry-shaped apps for the hub's list; /app/<id>/ serves the one page."""
        return [{"id": i, "name": e.get("name") or i, "blurb": e.get("blurb") or "",
                 "icon": e.get("icon") or "🌐", "image": e.get("image") or "",
                 "order": e.get("order", 100), "help": e.get("help") or "web-apps",
                 "show": e.get("show", True), "path": "/app/%s/" % i, "url": "",
                 "dir": self.page_dir, "manifest_dir": self.page_dir, "entry": "index.html",
                 "web": True, "play": e.get("play", True), "needs_internet": e["needs_internet"]}
                for i, e in self.entries().items()]

    # ---- can it open? --------------------------------------------------------
    def _probe(self, url, fresh):
        now = self.clock()
        with self._lock:
            hit = self._cache.get(url)
            if hit and not fresh and now - hit[0] < CACHE_S:
                return hit[1]
        got = self.probe(url)
        with self._lock:
            self._cache[url] = (self.clock(), got)
        return got

    def internet(self, fresh=False):
        """Any one check address answering = this PC has the internet."""
        urls = list(self.config().get("internet_check") or INTERNET_CHECK)
        with ThreadPoolExecutor(max_workers=len(urls)) as pool:
            return any(r[0] for r in pool.map(lambda u: self._probe(u, fresh), urls))

    def check(self, app_id, fresh=False):
        e = self.entries().get(app_id)
        if not e:
            return {"ok": False, "error": "config/web_apps.json has no app called %r" % app_id}
        urls = [e["url"]] + ([e["local"]] if e["local"] else [])
        # online copy, venue copy and the internet asked at once: one wait, not three
        with ThreadPoolExecutor(max_workers=3) as pool:
            net = pool.submit(self.internet, fresh) if e["needs_internet"] else None
            got = list(pool.map(lambda u: self._probe(u, fresh), urls))
            online = net.result() if net else None
        up, frame, ms, detail = got[0]
        out = {"ok": True, "id": app_id, "name": e.get("name") or app_id,
               "needs_internet": e["needs_internet"], "internet": online,
               "url": e["url"], "local": e["local"], "open_url": e["url"], "using": "online",
               "query": e["query"], "min_chrome": e["min_chrome"], "ms": ms, "detail": detail, "checked": int(time.time())}
        if not up and e["local"] and got[1][0]:
            up, frame, out["ms"], out["detail"] = got[1]
            out.update(open_url=e["local"], using="local")
            state = "local"
        elif up:
            state = "ready"
        elif not e["needs_internet"]:
            state = "not-running"
        else:
            state = "site-down" if online else "no-internet"
        mode = e["open"]
        out.update(state=state, frame=(mode == "frame") or (mode == "auto" and frame))
        return out
