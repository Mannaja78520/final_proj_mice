"""Log in to a MICE board or the hub with the login saved on this PC, so an AI or a lab test never asks a person to do it.

    python tools/board_login.py login 192.168.137.75        is the saved login right? (AI use)
    python tools/board_login.py login hub                   the hub on this PC
    python tools/board_login.py get  192.168.137.75 /api/status
    python tools/board_login.py post 192.168.137.75 /api/x name=value
    python tools/board_login.py setup 192.168.137.75        a PERSON types the password once (PowerShell or cmd)
    python tools/board_login.py forget 192.168.137.75       or the word every: the login used for every board

In code:  s = board_login.login("192.168.137.75");  status, text = s.get("/api/status")

Exit code: 0 done, 1 a person must run the printed setup line, 2 no answer or another problem.

The password is kept only in Windows Credential Manager for this Windows user. It is never printed, never written to a
file or git, and sent only to the address asked for, which must be on the local network. A refused password is tried
ONCE: the refusal is remembered (no secret in it) until `setup` runs again, so nobody guesses and locks an account.
"""
import argparse
import ctypes
import getpass
import http.cookiejar
import ipaddress
import json
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HUB = "127.0.0.1:8642"
HUB_PORT = 8642
PREFIX = "mice-board-login "
EVERY_BOARD = PREFIX + "*"
OLD_PREFIX = "mice-lab-robot "          # the earlier lab helper saved its login under this name
DEFAULT_USER = "super_admin"
REFUSED_FILE = Path.home() / ".mice_board_login.json"
MAX_BODY = 4_000_000


class LoginProblem(Exception):
    """No answer, a bad address, or no safe place for a password on this PC."""


class NeedsPerson(LoginProblem):
    """Nothing saved, or the saved password was refused. Only a person can fix it."""


# ---------------------------------------------------------------- where the password lives
class WindowsStore:
    """Windows Credential Manager, entries of this Windows user only."""

    def __init__(self):
        if os.name != "nt":
            raise LoginProblem("Saved logins need Windows Credential Manager. This PC is not Windows.")
        import ctypes.wintypes as wt

        class Cred(ctypes.Structure):
            _fields_ = [("Flags", wt.DWORD), ("Type", wt.DWORD), ("TargetName", wt.LPWSTR), ("Comment", wt.LPWSTR),
                        ("LastWritten", wt.FILETIME), ("CredentialBlobSize", wt.DWORD),
                        ("CredentialBlob", ctypes.POINTER(ctypes.c_char)), ("Persist", wt.DWORD),
                        ("AttributeCount", wt.DWORD), ("Attributes", ctypes.c_void_p),
                        ("TargetAlias", wt.LPWSTR), ("UserName", wt.LPWSTR)]

        self.Cred, self.api = Cred, ctypes.WinDLL("advapi32", use_last_error=True)
        p = ctypes.POINTER(Cred)
        self.api.CredReadW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.POINTER(p)]
        self.api.CredWriteW.argtypes = [p, wt.DWORD]
        self.api.CredDeleteW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD]
        self.api.CredEnumerateW.argtypes = [wt.LPCWSTR, wt.DWORD, ctypes.POINTER(wt.DWORD),
                                            ctypes.POINTER(ctypes.POINTER(p))]
        self.api.CredFree.argtypes = [ctypes.c_void_p]
        self.api.CredFree.restype = None

    def read(self, name):
        """(user, password, when it was saved) or None."""
        out = ctypes.POINTER(self.Cred)()
        if not self.api.CredReadW(name, 1, 0, ctypes.byref(out)):
            return None
        try:
            c = out.contents
            saved = (c.LastWritten.dwHighDateTime << 32) | c.LastWritten.dwLowDateTime
            return c.UserName or "", ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize).decode("utf-16-le"), saved
        finally:
            self.api.CredFree(out)

    def write(self, name, user, password):
        blob = password.encode("utf-16-le")
        buf = ctypes.create_string_buffer(blob, len(blob))
        cred = self.Cred(Type=1, TargetName=name, UserName=user, CredentialBlobSize=len(blob),
                         CredentialBlob=ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)), Persist=2)
        if not self.api.CredWriteW(ctypes.byref(cred), 0):
            raise LoginProblem("Windows did not save the login (error %d)." % ctypes.get_last_error())

    def delete(self, name):
        return bool(self.api.CredDeleteW(name, 1, 0))

    def names(self, prefix):
        import ctypes.wintypes as wt
        n, rows = wt.DWORD(), ctypes.POINTER(ctypes.POINTER(self.Cred))()
        if not self.api.CredEnumerateW(prefix + "*", 0, ctypes.byref(n), ctypes.byref(rows)):
            return []
        try:
            return [rows[i].contents.TargetName for i in range(n.value) if rows[i].contents.Type == 1]
        finally:
            self.api.CredFree(rows)


def store():
    return WindowsStore()


# ---------------------------------------------------------------- the address
class Place:
    """One board or hub: where to connect, and the name its login is saved under."""

    def __init__(self, text, hub=None):
        word = (text or "").strip()
        if word.lower() == "hub":
            word, hub = HUB, True
        if "://" in word and not word.lower().startswith("http://"):
            raise LoginProblem("Boards and the hub are plain http on the local network: " + word)
        try:
            u = urllib.parse.urlsplit(word if "://" in word else "http://" + word)
            host, port = u.hostname, u.port or 80
        except ValueError:
            host = None
        if not host or u.username or u.password:
            raise LoginProblem("Not an address: give an IP such as 192.168.137.75, or the word hub.")
        self.ip = _local_ip(host)
        self.hub = (port == HUB_PORT) if hub is None else hub
        self.url = "http://%s:%d" % (self.ip, port)
        self.key = "%s%s" % (host.lower(), "" if port == 80 else ":%d" % port)
        if self.hub and ipaddress.ip_address(self.ip).is_loopback and port == HUB_PORT:
            self.key = "hub"

    def refused_key(self):
        return ("hub " if self.hub else "board ") + self.key


def _local_ip(host):
    """The address to connect to. Every address of a name must be on the local network, or a password could leave it."""
    try:
        found = {r[4][0] for r in socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM)}
    except (OSError, UnicodeError):
        raise LoginProblem("Cannot find %s on the network." % host) from None
    for ip in map(ipaddress.ip_address, found):
        if not (ip.is_private or ip.is_loopback) or ip.is_unspecified or ip.is_multicast or ip.is_reserved:
            raise LoginProblem("%s is not on the local network. The saved login is not sent there." % host)
    return sorted(found)[0]


# ---------------------------------------------------------------- talking
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_k):
        return None


class Session:
    """A logged-in connection to one place."""

    def __init__(self, place, jar=None):
        self.place, self.user, self.role, self.must_change = place, "", "", False
        self.jar = http.cookiejar.CookieJar() if jar is None else jar
        # No proxy and no redirect: the password goes to this address and nowhere else.
        self.op = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect(),
                                              urllib.request.HTTPCookieProcessor(self.jar))

    def ask(self, path, data=None, headers=None, timeout=20):
        """(status, text). Status 0 = no answer."""
        if not path.startswith("/"):
            raise LoginProblem("The path must start with / : " + path)
        req = urllib.request.Request(self.place.url + path, data=data, headers=headers or {})
        try:
            with self.op.open(req, timeout=timeout) as r:
                return r.status, r.read(MAX_BODY).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read(MAX_BODY).decode("utf-8", "replace")
        except OSError as e:
            return 0, str(e)

    def get(self, path, timeout=20):
        return self.ask(path, timeout=timeout)

    def post(self, path, fields=None, timeout=20):
        """A form for a board, JSON for the hub: what each of them reads."""
        if self.place.hub:
            return self.ask(path, json.dumps(fields or {}).encode(), {"Content-Type": "application/json"}, timeout)
        return self.ask(path, urllib.parse.urlencode(fields or {}).encode(), None, timeout)


def _dict(text):
    try:
        d = json.loads(text)
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def _try(session, user, password):
    """One login request. 'ok', 'open' (this firmware has no login) or 'refused'."""
    fields = {"user": user, "password" if session.place.hub else "pass": password}
    session.jar.clear()                                    # an old cookie must not look like a new login
    status, text = session.post("/api/login", {k: v for k, v in fields.items() if v or k != "user"})
    answer = _dict(text)
    if status == 200 and answer.get("ok") is True and len(session.jar):
        session.user = str(answer.get("user") or user)
        session.role = str(answer.get("role") or "")
        session.must_change = bool(answer.get("mustChange") or answer.get("must_change"))
        return "ok"
    if status == 404 and not session.place.hub:
        return "open"
    if status == 429 or answer.get("locked_for"):          # says nothing about this password
        raise LoginProblem("%s is locked for a while after wrong passwords. Wait, then try once." % session.place.key)
    if status in (401, 403):
        return "refused"
    if not status:
        raise LoginProblem("%s does not answer. Is it switched on and on this WiFi?" % session.place.key)
    raise LoginProblem("%s answered %s to the login. Nothing was changed." % (session.place.key, status))


def _is_board(session):
    """Asked before a password that was not saved for this very address is sent. True: a board with a login.
    False: no login page here (older firmware), so no password is needed. Anything else is not a board."""
    status, text = session.get("/api/whoami", timeout=10)
    if not status:
        raise LoginProblem("%s does not answer. Is it switched on and on this WiFi?" % session.place.key)
    if status != 404 and "authed" not in _dict(text):
        raise LoginProblem("%s does not answer like a MICE board. The saved login is not sent there." % session.place.key)
    return status != 404


# ---------------------------------------------------------------- one try only
def _refused():
    try:
        d = json.loads(REFUSED_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _remember(place, entry=None, saved=0):
    d = _refused()
    if entry is None:
        if d.pop(place.refused_key(), None) is None:
            return
    else:
        d[place.refused_key()] = {"entry": entry, "saved": saved}
    tmp = REFUSED_FILE.with_name("%s.%d.tmp" % (REFUSED_FILE.name, os.getpid()))
    try:
        tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
        os.replace(tmp, REFUSED_FILE)
    except OSError as e:
        raise LoginProblem("Cannot write %s (%s)." % (REFUSED_FILE, e)) from None


def setup_line(place):
    """One line a person can paste into PowerShell or cmd."""
    here = Path(__file__).resolve()
    if ".staging" in here.parts:                       # a task folder goes away; the main copy stays
        kept = Path(*here.parts[:here.parts.index(".staging")]) / "tools" / here.name
        here = kept if kept.is_file() else here
    odd_hub = place.hub and not place.url.endswith(":%d" % HUB_PORT)       # nothing in the address says it is a hub
    return 'python "%s" setup %s%s' % (here, place.key, " --hub" if odd_hub else "")


def _needs(place, why_en, why_th):
    return NeedsPerson(
        "%s\n%s\nPaste this one line in PowerShell or cmd, then type the password (it stays hidden):\n"
        "วางบรรทัดนี้ใน PowerShell หรือ cmd แล้วพิมพ์รหัส (รหัสจะไม่ขึ้นบนจอ):\n\n    %s\n"
        % (why_en, why_th, setup_line(place)))


def _shipped_hub():
    """The hub password that ships in the public repo, for a hub nobody changed yet."""
    # The file, not hub_auth.py: the packed MiceHub.exe carries only the file for lab tests.
    try:
        d = json.loads((Path(__file__).resolve().parents[1] / "main_python" / "hub_login.default.json").read_text(encoding="utf-8"))
        return next(a["name"] for a in d["accounts"] if a["role"] == "super_admin"), d["password"]
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return None


def _saved(place, box):
    """(entry name, user, password, saved time) to use for this place, or None. box None: no safe store on this PC."""
    rows = [PREFIX + place.key] if box else []
    if box and not place.hub:
        old = box.names(OLD_PREFIX)
        rows += [EVERY_BOARD, OLD_PREFIX + "http://" + place.key] + (old if len(old) == 1 else [])
    for name in rows:
        got = box.read(name)
        if got:
            return (name,) + tuple(got)
    own_pc = place.hub and ipaddress.ip_address(place.ip).is_loopback
    shipped = _shipped_hub() if own_pc else None
    return ("shipped", shipped[0], shipped[1], 0) if shipped else None


def login(where, jar=None, hub=None, box=None):
    """Log in with the saved login and return a Session. One try. NeedsPerson says what the person must run."""
    place = where if isinstance(where, Place) else Place(where, hub)
    try:
        box, no_store = box or store(), None
    except LoginProblem as e:                              # not Windows: the shipped hub login still works
        no_store = e
    got = _saved(place, box)
    if not got and no_store:
        raise no_store
    if not got:
        raise _needs(place, "No login is saved on this PC for %s." % place.key,
                     "เครื่องนี้ยังไม่มีรหัสของ %s เก็บไว้" % place.key)
    entry, user, password, saved = got
    refused = ("The saved login for %s was refused. It is not tried again." % place.key,
               "รหัสที่เก็บไว้ของ %s เข้าไม่ได้แล้ว จะไม่ลองซ้ำ" % place.key)
    if _refused().get(place.refused_key()) == {"entry": entry, "saved": saved}:
        raise _needs(place, *refused)
    session = Session(place, jar)
    own = entry == "shipped" or entry.endswith(" " + place.key) or entry.endswith("//" + place.key)
    if not own and not _is_board(session):
        return session
    if _try(session, user, password) == "refused":
        _remember(place, entry, saved)
        raise _needs(place, *refused)
    _remember(place)
    return session


# ---------------------------------------------------------------- commands
def _setup(place, box):
    if not sys.stdin.isatty():
        raise NeedsPerson("A person must type the password in a PowerShell or cmd window. An AI must not do this step.\n"
                          "ขั้นนี้คนต้องพิมพ์รหัสเองใน PowerShell หรือ cmd\n\n    " + setup_line(place))
    first = _shipped_hub()[0] if place.hub and _shipped_hub() else DEFAULT_USER
    print("Login for %s" % place.key)
    user = input("user (Enter = %s): " % first).strip() or first
    password = getpass.getpass("password (hidden / ไม่ขึ้นบนจอ): ")
    if not password:
        raise LoginProblem("No password typed. Nothing was saved.")
    session = Session(place)
    result = _try(session, user, password)
    if result == "refused":
        raise LoginProblem("Wrong user or password. Nothing was saved. Run the same line to try again.\n"
                           "ชื่อหรือรหัสไม่ถูก ยังไม่ได้เก็บอะไร รันบรรทัดเดิมอีกครั้งได้")
    if result == "open":
        print("%s has no login (older firmware). Nothing to save." % place.key)
        return
    box.write(PREFIX + place.key, user, password)
    _remember(place)
    print("Login OK (%s). Saved on this PC. / เข้าได้แล้ว เก็บไว้ในเครื่องนี้แล้ว" % (session.role or session.user))
    if not place.hub and input("Use this login for every board? / ใช้รหัสนี้กับทุกบอร์ดไหม [y/N]: ").strip().lower() in ("y", "yes"):
        box.write(EVERY_BOARD, user, password)
        print("Saved for every board.")


def _forget_every(box):
    """The login shared by all boards, also the one the earlier lab helper saved."""
    names = [EVERY_BOARD] + box.names(OLD_PREFIX)
    return sum(box.delete(n) for n in names)


def _run(args):
    if args.do == "forget" and args.where.lower() in ("every", "*"):
        print("removed" if _forget_every(store()) else "nothing was saved for every board")
        return
    place = Place(args.where, hub=args.hub or None)
    if args.do == "setup":
        _setup(place, store())
    elif args.do == "forget":
        gone = store().delete(PREFIX + place.key)
        _remember(place)
        print("removed" if gone else "nothing was saved for " + place.key)
    elif args.do == "login":
        s = login(place)
        print("login OK: %s %s" % (place.key, s.role or s.user or "(this board has no login)"))
        if s.must_change:
            print("This account still has its first password. A person should change it.")
    else:
        s = login(place)
        status, text = s.get(args.path) if args.do == "get" else s.post(
            args.path, dict(x.partition("=")[::2] for x in args.fields))
        print(text)
        if not 200 <= status < 300:
            raise LoginProblem("%s answered %s." % (place.key, status or "nothing"))


def main(argv=None):
    for out in (sys.stdout, sys.stderr):
        if hasattr(out, "reconfigure"):
            out.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="do", required=True)
    for name, text in (("login", "check the saved login"), ("setup", "a person types the password once"),
                       ("forget", "remove the saved login of one address"), ("get", "log in, then read a page"),
                       ("post", "log in, then send name=value fields")):
        p = sub.add_parser(name, help=text)
        p.add_argument("where", help="an address such as 192.168.137.75, or the word hub")
        p.add_argument("--hub", action="store_true", help="the address is a hub on another port than %d" % HUB_PORT)
        if name in ("get", "post"):
            p.add_argument("path")
        if name == "post":
            p.add_argument("fields", nargs="*")
    try:
        _run(ap.parse_args(argv))
    except NeedsPerson as e:
        print(e)
        return 1
    except LoginProblem as e:
        print(e)
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
