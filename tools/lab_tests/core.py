"""Shared parts of the lab tests: clock, hub client, session (prompts + records), base test.

WHY (user 2026-12-02): in the lab the user presses ONE button and the test starts - no
2-3 h of setup. So a test is small: a pre-flight list (each need can fix itself or say
plainly what is missing), then Thai step prompts, then numbers saved to
docs/experiments/experiment-records.md. Every word the user sees lives in
config/lab_noncam.json (`text`), every number in `params`; nothing is typed here.
"""
import http.cookiejar
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG_PATH = ROOT / "config" / "lab_noncam.json"
ERR = "\x01ERR "          # what Hub.cmd returns when nothing answered (same mark rs485_test uses)


def load_cfg(path=CFG_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def kv(text):
    """`OTA running=app0 size=12` -> {'running': 'app0', 'size': '12'}."""
    return dict(re.findall(r"(\w+)=(\S+)", text or ""))


def pct(values, p):
    """p-th percentile (nearest rank) of a list; 0 for an empty one."""
    v = sorted(values)
    return v[min(len(v) - 1, int(len(v) * p / 100.0))] if v else 0


class Clock:
    def now(self):
        return time.monotonic()

    def sleep(self, s):
        time.sleep(s)


class VirtualClock(Clock):
    """Dry-run time: sleeping just moves the number, so a 90 s recovery test takes no time."""

    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Hub:
    """The real hub over HTTP (GET needs no login; commands need the cookie)."""

    def __init__(self, url, clock=None):
        self.url = self.where = url.rstrip("/")             # url becomes the IP after login, where keeps the saved login's name
        self.clock = clock or Clock()
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def get(self, path, timeout=40):
        try:
            with self.op.open(self.url + path, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception as e:                                     # noqa: BLE001
            return 0, str(e)

    def post(self, path, body=None, timeout=40):
        req = urllib.request.Request(self.url + path, data=json.dumps(body or {}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with self.op.open(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception as e:                                     # noqa: BLE001
            return 0, str(e)

    def json(self, path, timeout=40):
        st, body = self.get(path, timeout)
        try:
            return json.loads(body)
        except ValueError:
            return {}

    def login(self):
        """The hub login saved on this PC, else the shipped one (tools/board_login.py). (ok, what to do)."""
        sys.path.insert(0, str(ROOT / "tools"))
        import board_login
        try:
            # The same address the cookie belongs to: a cookie for 127.0.0.1 is not sent to "localhost".
            self.url = board_login.login(self.where, jar=self.jar, hub=True).place.url
        except board_login.LoginProblem as e:
            return False, str(e)
        return True, ""

    def modules(self):
        return (self.json("/api/modules", 180) or {}).get("modules", [])

    def cmd(self, dev, c, timeout=40):
        st, body = self.get("/api/dev/cmd?dev=%s&c=%s" % (urllib.parse.quote(dev), urllib.parse.quote(c)), timeout)
        return body if st == 200 else ERR + body[:100]


def wifi_route(mod):
    return next((r for r in mod.get("routes", []) if r.get("kind") == "wifi" and not r.get("stale")), None)


def any_route(mod, kinds=("usb", "wifi", "rs485")):
    for k in kinds:
        r = next((r for r in mod.get("routes", []) if r.get("kind") == k and not r.get("stale")), None)
        if r:
            return r
    return None


class Need:
    """One pre-flight line: check() -> (ok, plain words); fix() tries to repair it."""

    def __init__(self, label, check, fix=None, blocking=True):
        self.label, self.check, self.fix, self.blocking = label, check, fix, blocking


class Session:
    """Prompts, records and the hub, for one run. `responder` replaces the keyboard (dry-run)."""

    def __init__(self, hub, cfg, lang="th", responder=None, dry=False, out=print, clock=None,
                 board=None, strict=False):
        self.hub, self.cfg, self.lang, self.responder = hub, cfg, lang, responder
        self.dry, self.out, self.clock, self.strict = dry, out, clock or Clock(), strict
        self.board = board              # forced board id (--board)
        self.rows = []                  # [{label, value, verdict}]
        self.meta = {}                  # setup lines for the record
        self.fix_hub = None             # callable that starts the hub (real runs only)

    # ---- words ----
    def t(self, key, **kw):
        e = self.cfg["text"].get(key)
        if e is None:
            if self.strict:
                raise KeyError("missing text key " + key)
            return key
        return (e.get(self.lang) or e.get("en") or key).format(**kw)

    def say(self, key, **kw):
        self.out(self.t(key, **kw))

    def ask(self, key, kind="enter", **kw):
        """kind: enter -> None, yn -> bool, num -> float|None."""
        self.say(key, **kw)
        if self.responder:
            return self.responder(key, kind, kw)
        raw = input(self.t("prompt." + kind) + " ").strip().lower()
        if kind == "yn":
            return raw[:1] in ("y", "ใ", "ช", "1")
        if kind == "num":
            try:
                return float(raw)
            except ValueError:
                return None
        return None

    # ---- records ----
    def note(self, label, value):
        self.rows.append({"label": label, "value": str(value), "verdict": "-"})
        self.out("  [    ] %s: %s" % (label, value))

    def check(self, label, ok, detail=""):
        self.rows.append({"label": label, "value": str(detail), "verdict": "PASS" if ok else "FAIL"})
        self.out(("  [PASS] " if ok else "  [FAIL] ") + label + (" - " + str(detail) if detail else ""))
        return bool(ok)

    def failed(self):
        return [r for r in self.rows if r["verdict"] == "FAIL"]

    # ---- helpers tests share ----
    def wait_for(self, fn, limit, step=1.0):
        """Poll fn() until truthy or limit seconds; -> (value, seconds waited)."""
        t0 = self.clock.now()
        while True:
            v = fn()
            if v:
                return v, self.clock.now() - t0
            if self.clock.now() - t0 >= limit:
                return None, self.clock.now() - t0
            self.clock.sleep(step)

    def pick_board(self, want):
        """One module matching want(mod); --board id wins; several -> ask which."""
        mods = [m for m in self.hub.modules() if want(m)]
        if self.board is not None:
            mods = [m for m in mods if str(m.get("id")) == str(self.board)] or mods
        if len(mods) <= 1:
            return mods[0] if mods else None
        for i, m in enumerate(mods, 1):
            self.out("  %d) #%s %s" % (i, m.get("id"), m.get("name")))
        n = self.ask("pick.board", "num")
        return mods[int(n) - 1] if n and 1 <= n <= len(mods) else mods[0]


class LabTest:
    """Base class. Subclass: set `id`, write needs() and run()."""
    id = ""

    def __init__(self, s):
        self.s = s
        self.p = s.cfg["params"].get(self.id, {})

    @property
    def name(self):
        return self.s.cfg["tests"][self.id]["names"][self.s.lang]

    def needs(self):
        return []

    def run(self):
        raise NotImplementedError

    # common needs ------------------------------------------------------
    def need_hub(self):
        def check():
            st, _ = self.s.hub.get("/api/modules?force=0", 20)
            return st == 200, self.s.t("need.hub.no")
        return Need(self.s.t("need.hub"), check, fix=self.s.fix_hub)

    def need_login(self):
        def check():
            ok, why = self.s.hub.login()
            return ok, self.s.t("need.login.no") + " " + why
        return Need(self.s.t("need.login"), check)
