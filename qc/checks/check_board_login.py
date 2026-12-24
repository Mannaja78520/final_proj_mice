"""One tool logs an AI in to a board or the hub with the login saved on this PC, and never leaks or guesses a password.

User 2026-12-24: every AI must be able to log in for lab tests by itself. On a new PC, or when the password was
changed, it tells the person to type the password once in PowerShell or cmd.

Driven against a FAKE BOARD, a FAKE HUB and a fake password store: the real Windows store is never opened here.
"""
import contextlib
import io
import json
import sys
import tempfile
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import qc as F

AREA = "hub"
TITLE = "an AI logs in with the saved login, tries once, and tells a person what to type"

GOOD, BAD = "right-pass-77", "wrong-pass-88"


class Fake(BaseHTTPRequestHandler):
    """One server that is a board (form) or a hub (JSON), set by server.mode."""

    def log_message(self, *_a):
        pass

    def answer(self, code, text, *headers):
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(text.encode())))
        self.end_headers()
        self.wfile.write(text.encode())

    def do_POST(self):                                    # noqa: N802
        s = self.server
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if self.path != "/api/login":
            return self.answer(200 if "sid=1" in (self.headers.get("Cookie") or "") else 401, raw)
        got = json.loads(raw).get("password") if s.mode == "hub" else urllib.parse.parse_qs(raw).get("pass", [""])[0]
        s.logins.append(got)
        if s.mode == "redirect":
            return self.answer(302, "", ("Location", s.other + "/api/login"))
        if s.mode == "page":
            return self.answer(200, "<html>welcome</html>", ("Set-Cookie", "sid=1; Path=/"))
        if s.mode == "nocookie":
            return self.answer(200, '{"ok":true}')
        if s.mode == "locked":
            return self.answer(401, '{"ok":false,"locked_for":30}')
        if got != s.password:
            return self.answer(401, "wrong login")
        return self.answer(200, '{"ok":true}', ("Set-Cookie", "sid=1; Path=/"))

    def do_GET(self):                                     # noqa: N802
        s = self.server
        s.seen.append(self.path)
        inside = "sid=1" in (self.headers.get("Cookie") or "")
        if self.path == "/api/whoami" and s.mode in ("old", "other"):
            return self.answer(404 if s.mode == "old" else 200, "hello")
        if self.path == "/api/whoami":
            return self.answer(200, json.dumps({"authed": inside}))
        return self.answer(200 if inside or s.mode == "old" else 401, "inside" if inside else "outside")


class Store:
    """The password store, in memory."""

    def __init__(self, rows=None):
        self.rows = dict(rows or {})

    def read(self, name):
        return self.rows.get(name)

    def write(self, name, user, password):
        self.rows[name] = (user, password, len(self.rows) + 100)

    def delete(self, name):
        return self.rows.pop(name, None) is not None

    def names(self, prefix):
        return [n for n in self.rows if n.startswith(prefix)]


def serve(mode="board", password=GOOD):
    s = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    s.daemon_threads = True
    s.mode, s.password, s.logins, s.seen, s.other = mode, password, [], [], ""
    s.where = "127.0.0.1:%d" % s.server_address[1]
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def run(t):
    sys.path.insert(0, str(F.QC.parent / "tools"))
    import board_login as B
    from lab_tests import core
    servers = []

    def new(*a, **k):
        servers.append(serve(*a, **k))
        return servers[-1]

    def cli(box, *args, typed=(), hidden=GOOD, tty=True):
        """(exit code, all output) of the command line."""
        out, typed = io.StringIO(), iter(typed)
        keyboard = mock.Mock(isatty=lambda: tty)
        with mock.patch.object(B, "store", lambda: box), mock.patch.object(sys, "stdin", keyboard), \
                mock.patch("builtins.input", lambda *_a: next(typed, "")), \
                mock.patch.object(B.getpass, "getpass", lambda *_a: hidden), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = B.main(list(args))
        return code, out.getvalue()

    def fails(fn, kind=B.LoginProblem):
        try:
            fn()
        except kind as e:
            return str(e)
        return ""

    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(B, "REFUSED_FILE", Path(tmp) / "refused.json"):
        try:
            _saved_login(t, B, new, cli)
            _one_try(t, B, new, cli)
            _setup(t, B, new, cli)
            _wrong_places(t, B, new, fails)
            _hub(t, B, core, new, fails, cli)
        finally:
            for s in servers:
                s.shutdown()
                s.server_close()


def _saved_login(t, B, new, cli):
    s = new()
    box = Store({B.PREFIX + s.where: ("super_admin", GOOD, 1)})
    got = B.login(s.where, box=box)
    t.eq(got.get("/api/status"), (200, "inside"), "the saved login opens the board")
    code, out = cli(box, "get", s.where, "/api/status")
    t.eq((code, out.strip()), (0, "inside"), "get reads a page after the login")
    code, out = cli(box, "post", s.where, "/api/x", "a=1")
    t.eq((code, out.strip()), (0, "a=1"), "post sends name=value to a board as a form")
    code, out = cli(box, "login", s.where)
    t.eq(code, 0, "login says OK with exit code 0")
    t.ok(GOOD not in out, "the password is not in the output")
    every = Store({B.EVERY_BOARD: ("super_admin", GOOD, 1)})
    t.ok(B.login(s.where, box=every).user, "the every-board login opens a board with no login of its own")
    old = Store({B.OLD_PREFIX + "http://10.0.0.9": ("super_admin", GOOD, 1)})
    t.ok(B.login(s.where, box=old).user, "the login of the earlier lab helper still works, nobody types again")
    code, _ = cli(every, "forget", "every")
    t.eq((code, every.rows), (0, {}), "forget every removes the login of all boards")
    code, _ = cli(box, "forget", s.where)
    t.eq((code, box.rows), (0, {}), "forget removes the login of one board")


def _one_try(t, B, new, cli):
    s = new()
    box = Store({B.PREFIX + s.where: ("super_admin", BAD, 1)})
    code, out = cli(box, "login", s.where)
    t.eq(code, 1, "a refused password: exit code 1, a person is needed")
    lines = [x.strip() for x in out.splitlines() if x.strip().startswith("python ")]
    t.ok(len(lines) == 1 and lines[0].endswith(" setup " + s.where), "one line to paste is printed", out)
    t.ok("PowerShell" in out and "พิมพ์รหัส" in out, "the message says where to type, also in Thai", out)
    t.ok(BAD not in out, "the refused password is not in the output")
    cli(box, "login", s.where)
    t.eq(s.logins, [BAD], "a refused password is sent once, not again")
    t.ok(BAD not in B.REFUSED_FILE.read_text(encoding="utf-8"), "the memory of the refusal holds no password")
    code, _ = cli(box, "setup", s.where)
    t.eq((code, cli(box, "login", s.where)[0]), (0, 0), "after setup with the new password the login works")
    empty = new()
    code, out = cli(Store(), "login", empty.where)
    t.eq((code, empty.logins), (1, []), "nothing saved: nothing is sent and a person is asked")
    t.ok("setup " + empty.where in out, "nothing saved: the line to paste is printed", out)
    locked = new("locked")
    box = Store({B.PREFIX + locked.where: ("super_admin", GOOD, 1)})
    code, _ = cli(box, "login", locked.where)
    t.eq((code, B.Place(locked.where).refused_key() in B._refused()), (2, False),
         "a locked account is not taken for a wrong password")


def _setup(t, B, new, cli):
    s = new()
    box = Store()
    code, _ = cli(box, "setup", s.where, tty=False)
    t.eq((code, s.logins, box.rows), (1, [], {}), "setup refuses to run without a real keyboard")
    code, out = cli(box, "setup", s.where, hidden=BAD)
    t.eq((code, box.rows), (2, {}), "a wrong password is not saved")
    t.ok(BAD not in out, "the typed password is not in the output")
    cli(box, "setup", s.where, typed=["", "y"])
    t.eq(sorted(box.rows), sorted([B.PREFIX + s.where, B.EVERY_BOARD]), "a right password is saved, for every board if wanted")
    for mode, label in (("page", "a web page that answers 200 is not a login"),
                        ("nocookie", "a 200 without a session cookie is not a login")):
        odd, box = new(mode), Store()
        code, _ = cli(box, "setup", odd.where)
        t.eq((code, box.rows), (2, {}), label)


def _wrong_places(t, B, new, fails):
    box = Store({B.EVERY_BOARD: ("super_admin", GOOD, 1)})
    t.contains(fails(lambda: B.login("8.8.8.8", box=box)), "not on the local network", "a public address is refused")
    t.ok(fails(lambda: B.login("https://192.168.1.5", box=box)), "only plain local http is accepted")
    other = new("other")
    t.ok(fails(lambda: B.login(other.where, box=box)), "a device that is not a MICE board is refused")
    t.eq(other.logins, [], "the shared password is not sent to a device that is not a MICE board")
    old = new("old")
    t.eq(B.login(old.where, box=box).get("/")[0], 200, "older firmware without a login opens without a password")
    t.eq(old.logins, [], "older firmware is not sent the password")
    end, hop = new(), new("redirect")
    hop.other = "http://" + end.where
    own = Store({B.PREFIX + hop.where: ("super_admin", GOOD, 1)})
    t.ok(fails(lambda: B.login(hop.where, box=own)), "a redirect is not a login")
    t.eq((end.logins, end.seen), ([], []), "nothing at all is sent to where a redirect points")
    good, dull = new(), new("nocookie")
    jar = B.login(good.where, box=Store({B.PREFIX + good.where: ("super_admin", GOOD, 1)})).jar
    own = Store({B.PREFIX + dull.where: ("super_admin", GOOD, 1)})
    t.ok(len(jar) and fails(lambda: B.login(dull.where, jar=jar, box=own)), "a cookie from an earlier login does not count as a new login")


def _hub(t, B, core, new, fails, cli):
    import hub_auth
    s = new("hub", hub_auth.DEFAULT_PASSWORD)
    port = s.server_address[1]
    t.ok(B.login("http://127.0.0.1:%d" % port, hub=True, box=Store()).user,
         "a hub nobody changed opens with the shipped login, on any port")

    def none():
        raise B.LoginProblem("no store here")

    with mock.patch.object(B, "store", none):
        t.ok(B.login(s.where, hub=True).user, "without Windows the shipped hub login still works")
        t.contains(fails(lambda: B.login(new().where)), "no store here", "without Windows a board says why it cannot log in")
    hub = core.Hub("http://localhost:%d" % port)
    with mock.patch.object(B, "store", Store):
        t.eq(hub.login(), (True, ""), "the lab tests log in to the hub with the same tool")
    t.eq(hub.get("/api/x"), (200, "inside"), "the lab tests stay logged in when the hub is called localhost")
    changed = new("hub")
    with mock.patch.object(B, "store", Store):
        ok, why = core.Hub("http://" + changed.where).login()
    line = next((x.strip() for x in why.splitlines() if x.strip().startswith("python ")), "")
    t.ok(not ok and line, "a changed hub password: the lab test tells the person what to run", why)
    box = Store()
    code, out = cli(box, *line.rsplit('" ', 1)[-1].split())
    t.ok(code == 0, "the printed line works for a hub on another port", out)
    t.eq(list(box.rows), [B.PREFIX + changed.where], "the hub login is saved for that hub only")
    with mock.patch.object(B, "store", lambda: box):
        t.eq(core.Hub("http://" + changed.where).login(), (True, ""), "after the printed line the lab test logs in by itself")
    named = "localhost:%d" % changed.server_address[1]
    with mock.patch.object(B, "store", lambda: Store({B.PREFIX + named: ("super_admin", GOOD, 1)})):
        hub = core.Hub("http://" + named)
        t.eq([hub.login(), hub.login()], [(True, "")] * 2, "one hub given by name logs in again before every lab test")
    t.eq(B._shipped_hub(), (hub_auth.DEFAULT_USER, hub_auth.DEFAULT_PASSWORD), "the shipped login is read without the hub code")
    t.eq(B.Place("hub").key, "hub", "the word hub means the hub on this PC")
