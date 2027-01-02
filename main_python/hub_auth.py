"""Who is allowed to make the hub DO something.

The hub binds 0.0.0.0 so a phone on the venue WiFi can reach it, and until now
that meant anyone on the venue WiFi could drive the servos or reflash a board.
This is the gate.

WHAT IS GATED, AND WHY IT IS NOT SIMPLY "POST"
----------------------------------------------
The obvious rule — GET is safe, POST needs a login — is WRONG here, and
dangerously so. Three of the routes that move the robot are GETs:

    /api/usb/cmd?port=..&c=POSE ...     sends a command down the cable
    /api/robot/cmd?ip=..&c=..           sends a command over WiFi
    /api/robot/delete?path=..           deletes a file off the SD card

So the gate is a LIST of what changes something, not a rule about verbs. A
route that is not on the list stays open, because reading has to keep working
without a login: the module list, the help page, the pages themselves and every
status endpoint. Someone glancing at the hub to see whether a board is alive
should not have to type anything.

HOW THE SECRET IS KEPT
----------------------
No accounts, no usernames: there is one hub and the people using it are in the
same room. The password is stored as a PBKDF2 hash with a random salt, never in
the clear — a stolen file must not hand over the password itself, because
people reuse passwords.

On first run there is no password. One is GENERATED and printed on the PC's own
console, which is the one place already trusted: it is the machine the hub runs
on. It is never shown on a page and never sent over the network, so seeing it
means standing at the PC.

Sessions live in memory only. Restarting the hub logs everyone out, which at a
venue is the behaviour you want.
"""
import hashlib
import hmac
import json
import os
import secrets
import sys
import threading
import time
from pathlib import Path

import hub_questions
import hub_recovery

# Every route that CHANGES something: the robot moves, a file is written or
# deleted, firmware is replaced, a port is taken. Anything not here is readable
# without logging in.
GATED = {
    # A voice made from a sound file of a real person: signed-in people only, looking included.
    "/api/voice/import", "/api/voice/import/preview", "/api/voice/google",
    # the robot moves
    "/api/usb/cmd", "/api/robot/cmd", "/api/dev/cmd",
    # firmware is replaced — not undoable, and the board may be in someone's hand
    "/api/ota", "/api/dev/ota",
    # ...including an image sent from another PC. /api/flash/remote overwrites
    # a board on THIS machine's cable on someone else's say-so, so it is the
    # last route that should ever be open; /api/flash/send gives this PC's
    # firmware away and needs a login for the same reason.
    "/api/flash/remote", "/api/flash/send",
    # ...and the same overwrite by command channel - it reaches a cable, the
    # bus, WiFi or another PC's module, so leaving it open was wider than any
    # single transport (found by the A22-1 sweep, 2026-08-25).
    "/api/flash/bus",
    # RS485 bus topology check and duplicate-ID reassignment (hub_busmap.py)
    "/api/busmap/check", "/api/busmap/fix",
    # files are written or destroyed ON A BOARD
    "/api/robot/upload", "/api/robot/delete",
    "/api/dev/upload", "/api/dev/delete",
    # a saved show on this PC is removed (moved aside, but gone from the list)
    "/api/seqdelete", "/api/show/delete",
    # a show of several sequences starts moving the robot
    "/api/show/play",
    "/api/settings/peer",
    # Which OTHER hubs this one talks to. Not a reading route: an
    # address added here is probed, trusted enough to list, and offered
    # as a link. Left open, anyone on the network could point this hub
    # at a machine of their choosing.
    "/api/hubs/add", "/api/hubs/forget",
    # a cable is taken away from whoever is using it
    "/api/usb/close",
    # who may use this hub at all
    "/api/users/add", "/api/users/remove", "/api/users/rename", "/api/users/password",
    # Pairing, from BOTH ends. /api/pair/status is a GET and still gated:
    # it hands back the code on the screen, which is the one secret in the
    # whole exchange. /api/pair/link makes this hub take another hub's
    # accounts, which decides who can drive the robots here.
    "/api/pair/start", "/api/pair/stop", "/api/pair/status", "/api/pair/link",
    # The rig SPEAKS (A4-4), and reading the queue shows what it is about to
    # say - greetings carry people's names. A program on this PC may still
    # ask it to speak without a login: see LOCAL_OK.
    "/api/speak",
    # Moves from a video (A44-8): a video kept on this PC, and its sound made
    # with ffmpeg - files written here on someone's say-so.
    "/api/video/put", "/api/video/sound",
    # Prize machines (A47-2): a prize comes out, every machine is told to open
    # or close, a board command; rules, log and counts carry people's names.
    # A program on this PC may still ask for a prize: see LOCAL_OK.
    "/api/gacha/dispense", "/api/gacha/can", "/api/gacha/event", "/api/gacha/machine",
    "/api/gacha/rules/pull", "/api/gacha/rules/push", "/api/gacha/log", "/api/gacha/stats",
    "/api/gacha/rules", "/api/gacha/game", "/api/gacha/keys",
    # stock put in, and the random box (gacha_stock.py)
    "/api/gacha/load", "/api/gacha/random", "/api/gacha/trial",
    # The pasted Google Sheet (A47-15): reading it shows names, writing edits
    # the user's sheet, and the script text carries the hub's sheet secret.
    "/api/gacha/sheet", "/api/gacha/sheet/read", "/api/gacha/sheet/write",
    "/api/gacha/sheet/script",
    # what visitors asked Voice, with their names (A47-3)
    "/api/questions", "/api/questions/topics",
}

# Proved by something OTHER than a session. There is exactly one, and it is
# the point of pairing: the far hub has no account here yet, so a login is
# impossible by definition. The pairing code is the credential — five minutes,
# one use, five wrong tries and it dies (hub_pair.Pairing).
CODE_GATED = {"/api/pair/claim"}

# Paths that READ on GET and CHANGE on POST. Gating the whole path would take
# away the status the pages poll for, so only the writing half is gated.
GATED_POST = {
    # importing a table from CSV / Excel, and undoing it (hub_api_tables.py)
    "/api/tables/preview", "/api/tables/apply", "/api/tables/undo",
    "/api/resources",
    # A problem report sent to an AI (hub_api_support.py): signed in only.
    "/api/report/fix",
    # The Hub's starting language and the apps locked to one language (2026-12-13): anyone may
    # read them (every page asks), only a logged-in person may change them for the whole PC.
    "/api/lang/settings",
    # Hub default theme, event themes, and per-app follow-Hub overrides (2026-12-14): same rule.
    "/api/themes/settings",
    # adding, removing and choosing cameras (cam_sources): a camera link can
    # carry a password, and what the face watcher reads is a privacy choice
    "/api/cameras/add", "/api/cameras/remove", "/api/cameras/face",
    "/api/cameras/virtual", "/api/cameras/live", "/api/cameras/use-old",
    "/api/cameras/push", "/api/cameras/turn", "/api/cameras/mirror",
    "/api/settings",      # GET reads the shared settings, POST writes them
    "/api/play",          # GET reports the show, POST starts it
    "/api/play/home",     # epoch-fenced selected-robot HOME
    # Live audio out of a robot standing in a room full of people: starting it
    # is as much "make the rig do something" as starting a show. Reading where
    # it is up to stays open, like every other status.
    "/api/stream/start", "/api/stream/feed",
    # Speech through a robot, the same thing by another door. It was in no
    # set at all, so any web page could make a robot say anything (2026-09-29).
    "/api/stream/voice",
    # Which speaker is the default, and which voice each uses (A4-3).
    "/api/speakers",
    # What the rig says to people the face app sees (A8-1): reading is open,
    # saving changes what a robot says aloud to a guest - admin only.
    "/api/faces/rules",
    # Where guests' face photos are copied to (Sheet/Drive backup): admin only.
    "/api/faces/backup",
    # Whether the face app may keep pictures from a camera: privacy, admin only.
    "/api/faces/keep",
    # Where the sighting log (and its pictures) is copied to: admin only.
    "/api/faces/log-store",
    "/api/flash",         # GET reports progress, POST starts a reflash
    # Voice endpoints: asked 2026-09-14 to require login first before doing anything
    "/api/voice/start",
    "/api/voice/stop",
    "/api/voice/ask",
    "/api/voice/first",   # the first sentence of an answer being asked (round 3)
    "/api/voice/transcribe",
    "/api/voice/say",
    # A20-12 settings: reading the voice stores is open, saving them rewrites
    # what the rig answers and how it listens - gated like /api/settings.
    "/api/voice/config",
    "/api/voice/profiles",
    "/api/voice/faq",
    # A45-1: the keys to outside services, written only (never read back),
    # and dropping the loaded models out from under whoever is talking.
    "/api/voice/keys",
    "/api/voice/unload",
    "/api/voice/preload",
    "/api/voice/identify",
    # Reading which build is available is as harmless as reading the module
    # list; replacing the hub is the most destructive thing it can be asked to
    # do, and it is on a network several people share.
    "/api/selfupdate",   # GET says what version is offered; POST replaces the program itself.
    # A video fetched from a link onto this PC (A44-8): POST reaches the
    # internet and writes here, GET only says how far it has got.
    "/api/video/fetch",
    # Which devices on the network a link may point at: it opens the hub to them.
    "/api/video/lan",
    # A46-1: talk gestures played on a robot. Reading, planning and saving
    # the library are Studio tools (NEVER_GATED below); playing moves an arm.
    "/api/gestures/play",
    # A46-4: asks an AI service (its allowance) for a new gesture
    "/api/gestures/think",
    "/api/gacha/config",
    "/api/gacha/voice",
}

# NEVER gated, deliberately, however much they change:
#
#   /api/play/stop  stops a moving robot. Someone watching an arm about to hit
#                   a person or a set piece has to be able to stop it, and a
#                   password prompt in that moment is a safety failure, not
#                   security. Starting a show needs a login; ending one never
#                   does. The worst an unauthenticated caller can do here is
#                   stop the show, which is the same thing the physical power
#                   switch does and is always recoverable.
#
#   /api/stopall    the same argument, for every board at once. Added with the
#                   stop control that reaches every screen (A11-3). If anything,
#                   the case is stronger: this is the one somebody presses while
#                   an arm is moving towards a person, and it is the only
#                   control in the product where a login prompt could cause an
#                   injury rather than prevent one. It stops things; it starts
#                   nothing.
#
#   THE TOOLS. Asked for directly, 2026-08-21: *make the tool can use everytime
#                   like the nong studio... but when need to command the robot
#                   need to use the login*. Studio is not only a way to drive a
#                   robot - most of the work in it happens before there is one:
#                   posing, timing a sequence, saving it, exporting the YAML.
#                   None of that reaches a board, and a password in front of it
#                   made the editor unusable until a robot existed. So a project
#                   saved, a sequence exported, an STL uploaded and a rig kept as
#                   the default are all open, and the routes that reach a BOARD
#                   are exactly as gated as they were.
#
#                   What this costs: anyone on the venue WiFi can write a
#                   project or a sequence file into this PC's own folders. They
#                   could already read them, and they still cannot send one to a
#                   robot, replace firmware, or delete anything off an SD card.
#
# Listed rather than merely absent, so nobody "tidies" it into GATED later.
NEVER_GATED = {"/api/play/stop", "/api/stopall", "/api/play/beat",
               # and silence: a robot talking over a room must be
               # stoppable by whoever is standing next to it, for the
               # same reason a moving one must be.
               "/api/stream/stop", "/api/speak/stop",
               "/api/save", "/api/export", "/api/model/upload", "/api/rigdefault",
               # A46-1: the talk-gesture library, Studio's fit of it to the
               # rig, and a plan (computed, nothing moves) - Studio tools too
               "/api/gestures", "/api/gestures/fit", "/api/gestures/plan",
               # A46-4: made gestures by rules, computed only
               "/api/gestures/make"}

# Gated from the network, but open to a PROGRAM ON THIS PC with no login
# (A6-3, user: *a foreign Python program needs one address and one verb*).
# POST only, and main.Handler.from_program_here decides what counts: this PC,
# JSON, and none of the headers every browser sends - so a web page open on
# this PC is refused like any stranger, a DNS-rebinding one included.
LOCAL_OK = {"/api/speak", "/api/gacha/dispense", "/api/gacha/can", "/api/gacha/game",
            "/api/gacha/random"}


def local_ok(path: str, method: str) -> bool:
    return method == "POST" and path in LOCAL_OK


# Open to another PC or a form that holds an APP KEY made on the Prize machines
# page (A47-7, header X-Mice-Key or ?key=): it can only ask for a prize, which
# the per-person and per-event rules still limit; never force, never settings.
KEY_OK = {"/api/gacha/dispense", "/api/gacha/can", "/api/gacha/game", "/api/gacha/random"}


def key_ok(path: str, method: str) -> bool:
    return method == "POST" and path in KEY_OK


# Open to a hub page in this PC's own browser (main.Handler.page_here): the
# friend's games, served by the hub at /play/<partner>/, report a win from the
# player's screen, which has no hub login (A47-6).
PAGE_HERE_OK = {"/api/gacha/game"}


def page_here_ok(path: str, method: str) -> bool:
    return method == "POST" and path in PAGE_HERE_OK


# A READ on a command route is free, as it is on the board itself
# (WebPortal::allowedCommand): commands.json marks it `"query": true`. Gated,
# the module page opened through the hub asked LIMIT? logged out, got a 401 and
# left the start pose blank with no reason (web audit 2026-10-14, A41-5).
# `safety` (STOP) stays gated here: through the hub it also stops a show.
CMD_ROUTES = {"/api/usb/cmd", "/api/robot/cmd", "/api/dev/cmd"}


def free_read(path: str, cmd: str, commands) -> bool:
    """Is this one command line a read that commands.json calls a query?"""
    c = (cmd or "").strip()
    # One line, one verb: a newline would smuggle a second command past this.
    if path not in CMD_ROUTES or not c or any(ch in c for ch in "\r\n\0"):
        return False
    verb = c.split(None, 1)[0].upper()
    return any(str(x.get("name", "")).upper() == verb and x.get("query") is True
               for x in commands or [])


# Read-only siblings that must NOT be gated, listed so the intent is explicit
# rather than implied by absence. The QC check asserts against this.
OPEN = {
    "/api/status", "/api/scan", "/api/ports", "/api/mine", "/api/allmods",
    "/api/scanusb", "/api/hubs", "/api/servos", "/api/apps", "/api/list",
    # The list of BODIES Studio can be set to: a catalogue, same as the servo
    # table beside it. Reading it moves nothing and changes nothing (A26-72).
    "/api/rigpresets",
    "/api/modules", "/api/modules/all",
    "/api/load", "/api/loadseq", "/api/flash/images",
    # Watching a write on another PC reads that PC; it changes nothing
    # here, and the page needs it precisely while it is not able to ask
    # the other hub itself.
    "/api/flash/at",
    # The QR is how a phone GETS to the login screen. Gating it would
    # be a lock on the outside of the front door.
    "/api/qr",
    # Which pages work with no login, and which cards ask first. A page has
    # to draw itself BEFORE anybody has signed in, so gating this would put
    # the sign-in box behind a sign-in box. It says nothing secret either:
    # the same list is written on the help page in plain words.
    "/api/access",
    # Where the outside programs live, and what each of their event sources can
    # report. Addresses only - the logins are not in that file and never will
    # be - and the tile has to draw itself before anybody has signed in.
    "/api/partners",
    # Which version of theirs is installed: read from files, changes nothing.
    "/api/partners/version",
    # Opening an outside app from this PC needs no hub login (they have their
    # own). AppRoutes.start_refused still asks a caller on the network, or a
    # website open on this PC, to log in - and takes POST only.
    "/api/all-jao/start", "/api/reconize/start",
    "/api/partners/start", "/api/partners/enter", "/api/partners/go",
    # This PC's apps (A51-2): the list is open like /api/apps; changing it
    # goes through the same start_refused (login, or this PC's own page or
    # program - an app's installer calls /api/extensions/add itself).
    "/api/extensions", "/api/extensions/add", "/api/extensions/remove",
    "/api/extensions/restore", "/api/extensions/update", "/api/extensions/pick",
    "/api/extensions/guest", "/api/extensions/show",
    # Theme packs (2026-11-23): the list is open; install/remove go through start_refused.
    "/api/themes", "/api/themes/install", "/api/themes/remove",
    # The language pick (2026-12-10): any visitor may choose; the last pick is kept for every app.
    "/api/lang",
    # Reconize and our face watcher together, by the same rule (A11-1).
    "/api/faces/start",
    # A report is a complaint, not a command: it changes nothing on any
    # board, and complaining must never need a password (A21-6).
    "/api/report", "/api/report/image",
    "/api/robot/status", "/api/robot/files", "/api/robot/download",
    "/api/dev/status", "/api/dev/files", "/api/dev/download", "/api/dev/peers",
}

# The same rules the module enforces (firmware/src/core/UserStore.h), so the
# two cannot disagree about what a valid account is.
NAME_MAX = 20
PASS_MIN = 8
PASS_MAX = 32
MAX_USERS = 16
ROLE_SUPER, ROLE_USER = "super_admin", "user"


def _factory():
    """-> (password, [(name, role), ...]) the hub ships with.

    THE SHIPPED LOGIN (user 2026-09-17: super_admin/admin123 and admin/admin123
    everywhere, shown as default until changed; user 2026-11-27: kept in a
    tracked default file like the face app's). It is public on purpose: it is
    what a first login types, and the hub asks to change it. A customer's own
    password lives only in the git-ignored hub_auth.json, as a salted hash.
    The values below are used only when the file cannot be found (a frozen exe
    built without it), and check_hub_login proves they match the file.
    """
    password, accounts = "admin123", [("super_admin", ROLE_SUPER), ("admin", ROLE_USER)]
    places = [Path(__file__).resolve().parent / "hub_login.default.json"]
    if getattr(sys, "_MEIPASS", None):
        places.append(Path(sys._MEIPASS) / "main_python" / "hub_login.default.json")  # noqa: SLF001
    for place in places:
        try:
            data = json.loads(place.read_text(encoding="utf-8"))
            got = [(str(a["name"]), a.get("role") if a.get("role") in (ROLE_SUPER, ROLE_USER)
                    else ROLE_USER) for a in data["accounts"]]
            if str(data["password"]) and got and any(r == ROLE_SUPER for _, r in got):
                return str(data["password"]), got
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return password, accounts


DEFAULT_PASSWORD, FACTORY_ACCOUNTS = _factory()
# What the single password becomes when an older hub is opened for the first
# time by this version. Also the account a bare password logs into.
DEFAULT_USER = next(n for n, r in FACTORY_ACCOUNTS if r == ROLE_SUPER)
# The real hub's store. Any OTHER name is somebody's throwaway (a QC run
# makes one per process), and its password file is named after it.
DEFAULT_STORE_NAME = "hub_auth.json"

COOKIE = "mice_session"
_ITERATIONS = 240_000
_MAX_TRIES = 5
_LOCK_SECONDS = 60
_IDLE_SECONDS = 12 * 3600      # a show is long; a working day is not


def _is_hex(s: str, length: int) -> bool:
    """Exactly `length` hex characters — the shape _hash() writes."""
    if len(s) != length:
        return False
    try:
        bytes.fromhex(s)
    except ValueError:
        return False
    return True


def gated(path: str, method: str = "GET") -> bool:
    """Does this call change something the caller must be logged in to change?

    Method-aware on purpose. The obvious rule — GET is safe — is WRONG here:
    /api/usb/cmd is a GET that moves servos. And the reverse also holds: a few
    paths read on GET and write on POST, so gating the path would take away a
    status the pages poll for.
    """
    if path in NEVER_GATED:
        return False
    if path in GATED:
        return True
    return path in GATED_POST and method == "POST"


class Auth:
    def __init__(self, store: Path, out=print):
        self.store = Path(store)
        self._sessions = {}          # token -> last seen (monotonic)
        self._fails = {}
        self._count_lock = threading.Lock()             # who -> [count, locked until]
        self._out = out
        self.first_run_password = None
        self._recovery_throttle = hub_recovery.Throttle()
        self._answered = {}          # token -> until: may set a password without the old one
        self._load()

    # ---------------------------------------------------------- the secret
    def _load(self):
        if self.store.is_file():
            try:
                self._data = json.loads(self.store.read_text(encoding="utf-8"))
                # An older hub stored ONE password as salt/hash at the top
                # level. Read it as an account rather than demanding a new
                # one: a hub that locks its owner out on upgrade is worse than
                # a hub with one account.
                if "users" not in self._data and "hash" in self._data:
                    self._data = {"users": {DEFAULT_USER: {
                        "salt": self._data["salt"], "hash": self._data["hash"]}},
                        "set_at": self._data.get("set_at", "")}
                    self._save()
                    self._out("[auth] the hub password is now the account "
                              + DEFAULT_USER + " — add more on the Settings screen")
                users = self._data.setdefault("users", {})
                if DEFAULT_USER not in users:
                    pw = DEFAULT_PASSWORD
                    users[DEFAULT_USER] = self._hash(pw)
                    if "admin" not in users:
                        users["admin"] = self._hash(pw)
                    self._save()
                self._normalise()
                self._drop_old_plain_file()
                return
            except (OSError, ValueError):
                self._out("[auth] password file unreadable — generating a new one")
        self._claim_or_adopt()

    def _claim_or_adopt(self):
        """First run — possibly SHARED by two hub processes at once.

        Two starts racing on one store both used to see no file, both
        generated, and the console printed two different passwords while the
        files described only the second (seen 2026-08-26). An exclusive
        create decides who generates; everyone else adopts the winner's file.
        """
        try:
            os.close(os.open(self.store, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            if self._await_adopt():
                return
            # Nobody produced a readable store in time: the placeholder is
            # ours to fill. Same as before, last writer wins.
        self._generate()

    def _await_adopt(self, seconds=5.0) -> bool:
        """Another process claimed this first run; wait for its store."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            time.sleep(0.05)
            try:
                data = json.loads(self.store.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and data.get("users"):
                self._data = data
                self._out("[auth] another hub process set the password "
                          "first — adopting %s" % self.store.name)
                return True
        return False

    def _generate(self):
        pw = DEFAULT_PASSWORD
        self._data = {"users": {
            name: dict(self._hash(pw), role=role, must_change=True)
            for name, role in FACTORY_ACCOUNTS}}
        self._normalise()
        self._save()
        self.first_run_password = pw
        self._out("")
        self._out("  This hub now needs a login before anything can be moved,")
        self._out("  flashed or deleted. Reading stays open.")
        self._out("")
        self._out("      first login:  %s  /  %s" % (
            " or ".join(n for n, _ in FACTORY_ACCOUNTS), pw))
        self._out("")
        self._out("  The hub asks to change it at the first login. Only a salted")
        self._out("  hash of the new password is kept, in %s on this PC." % self.store.name)
        self._out("  Forgot it? Open \"Reset Hub Password\" on this PC, or use the")
        self._out("  recovery code shown when the password was set.")
        self._out("")

    def _drop_old_plain_file(self):
        """Delete the plain-text password file an older hub wrote beside the store.

        It held the password in clear text (and one copy was committed to a
        public repo by mistake). Nothing reads it for logging in: the store
        holds the hash. Only a file that still carries the old header is
        removed, never a file that merely has that name.
        """
        if self.store.name != DEFAULT_STORE_NAME:
            return
        old = self.store.with_name("hub_password.txt")
        try:
            if old.is_file() and old.read_text(encoding="utf-8", errors="replace")                     .lstrip().startswith("This PC's"):
                old.unlink()
                self._out("[auth] removed the old plain-text password file %s" % old.name)
        except OSError:
            pass

    # ------------------------------------------------------------ accounts
    @staticmethod
    def valid_name(name: str) -> bool:
        return bool(name) and len(name) <= NAME_MAX and \
            all(c.isalnum() or c in "_-" for c in name)

    @staticmethod
    def valid_password(password: str) -> bool:
        return PASS_MIN <= len(password or "") <= PASS_MAX and " " not in password

    @staticmethod
    def _hash(password: str, salt: bytes = None) -> dict:
        salt = salt or secrets.token_bytes(16)
        return {"salt": salt.hex(),
                "hash": hashlib.pbkdf2_hmac("sha256", password.encode(),
                                            salt, _ITERATIONS).hex()}

    def users(self):
        """Who can log in. Names only — a hash never leaves this object."""
        return sorted(self._data.get("users", {}))

    # ------------------------------------------------------------ roles
    # user 2026-09-17: *each user can change it own pass and user but
    # super_admin is can change everyone user and pass also can delete or add
    # new user*. Authority is the ROLE on the record, never the account name:
    # renaming super_admin must not take its power away (Codex review).
    def _normalise(self):
        """Give every record a role and a must_change flag; keep >=1 super."""
        users = self._data.setdefault("users", {})
        changed = False
        for name, rec in users.items():
            if rec.get("role") not in (ROLE_SUPER, ROLE_USER):
                rec["role"] = ROLE_SUPER if name == DEFAULT_USER else ROLE_USER
                changed = True
            if "must_change" not in rec:
                rec["must_change"] = self._rec_matches(rec, DEFAULT_PASSWORD)
                changed = True
        if users and not any(r.get("role") == ROLE_SUPER for r in users.values()):
            first = DEFAULT_USER if DEFAULT_USER in users else sorted(users)[0]
            users[first]["role"] = ROLE_SUPER
            changed = True
        if changed:
            self._save()

    @staticmethod
    def _rec_matches(rec, password):
        try:
            want = bytes.fromhex(rec["hash"])
            got = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                      bytes.fromhex(rec["salt"]), _ITERATIONS)
        except (KeyError, ValueError):
            return False
        return hmac.compare_digest(want, got)

    def role_of(self, name: str) -> str:
        return (self._data.get("users", {}).get(name) or {}).get("role", "")

    def is_super(self, name: str) -> bool:
        return self.role_of(name) == ROLE_SUPER

    def must_change(self, name: str) -> bool:
        return bool((self._data.get("users", {}).get(name) or {}).get("must_change"))

    def any_shipped(self) -> bool:
        """Does any account still use the shipped password?"""
        return any(r.get("must_change") for r in self._data.get("users", {}).values())

    def accounts(self):
        """name, role and whether it still has the shipped password. Never a hash."""
        return [{"name": n, "role": r.get("role", ROLE_USER),
                 "mustChange": bool(r.get("must_change"))}
                for n, r in sorted(self._data.get("users", {}).items())]

    def _supers(self):
        return [n for n, r in self._data.get("users", {}).items()
                if r.get("role") == ROLE_SUPER]

    def rename_user(self, old: str, new: str):
        """-> (ok, why). Sessions follow the account, so nobody is logged out."""
        users = self._data.setdefault("users", {})
        if old not in users:
            return False, "there is no account called %s" % old
        if not self.valid_name(new):
            return False, "a name is 1 to %d letters, digits, _ or -" % NAME_MAX
        if new == old:
            return True, None
        if new in users:
            return False, "there is already an account called %s" % new
        users[new] = users.pop(old)
        for token, (seen, who) in list(self._sessions.items()):
            if who == old:
                self._sessions[token] = (seen, new)
        self._save()
        return True, None

    def change_password(self, name: str, password: str, keep_token: str = ""):
        """-> (ok, why). Ends that account's OTHER sessions, keeps the caller's."""
        users = self._data.setdefault("users", {})
        if name not in users:
            return False, "there is no account called %s" % name
        if not self.valid_password(password):
            return False, ("a password is %d to %d characters, no spaces"
                           % (PASS_MIN, PASS_MAX))
        rec = users[name]
        rec.update(self._hash(password))
        rec["must_change"] = password == DEFAULT_PASSWORD
        self._save()
        for token, (_seen, who) in list(self._sessions.items()):
            if who == name and token != keep_token:
                self._sessions.pop(token, None)
        return True, None

    def check_password(self, name: str, password: str) -> bool:
        rec = self._data.get("users", {}).get(name)
        return bool(rec) and self._rec_matches(rec, password or "")

    def add_user(self, name: str, password: str, role: str = ROLE_USER):
        """-> (ok, why). `why` is shown to a person, so it says what to fix."""
        if not self.valid_name(name):
            return False, "a name is 1 to %d letters, digits, _ or -" % NAME_MAX
        if not self.valid_password(password):
            return False, ("a password is %d to %d characters, no spaces"
                           % (PASS_MIN, PASS_MAX))
        users = self._data.setdefault("users", {})
        if name in users:
            return False, "there is already an account called %s" % name
        if len(users) >= MAX_USERS:
            return False, "this hub already has %d accounts" % MAX_USERS
        users[name] = dict(self._hash(password),
                           role=role if role in (ROLE_SUPER, ROLE_USER) else ROLE_USER,
                           must_change=password == DEFAULT_PASSWORD)
        self._save()
        return True, None

    def remove_user(self, name: str):
        users = self._data.setdefault("users", {})
        if name not in users:
            return False, "there is no account called %s" % name
        # The module refuses this too. A hub with no accounts can only be fixed
        # by deleting its password file by hand, which at a venue is a dead hub.
        if len(users) <= 1:
            return False, "this is the only account — everyone would be locked out"
        if users[name].get("role") == ROLE_SUPER and len(self._supers()) <= 1:
            return False, ("%s is the last super_admin — nobody could manage the "
                           "accounts" % name)
        del users[name]
        self._save()
        # a removed person must not stay logged in - but whoever removed them does
        for token, (_seen, who) in list(self._sessions.items()):
            if who == name:
                self._sessions.pop(token, None)
        return True, None

    # ------------------------------------------------------------ recovery
    # See hub_recovery.py for the two ways back in and the lockout numbers.
    def has_recovery(self, name: str) -> bool:
        return bool(((self._data.get("users", {}).get(name) or {}).get("recovery")))

    def issue_recovery_code(self, name: str):
        """-> the code, ONCE (only its hash is kept), or None if no such account.

        Replaces any earlier code: a person who loses the paper asks for a new
        one and the old one stops working at the same moment.
        """
        rec = self._data.get("users", {}).get(name)
        if rec is None:
            return None
        code = hub_recovery.new_code()
        rec["recovery"] = hub_recovery.hash_code(code)
        self._save()
        return code

    def recovery_wait(self, who: str) -> int:
        return self._recovery_throttle.wait_for(who)

    def recover(self, name: str, code: str, password: str, who: str):
        """Forgot password -> (ok, why, new_code, wait_seconds).

        The refusal sentence is the same for an unknown name, an account with
        no code and a wrong code, and each costs one slow hash, so the answer
        tells a stranger nothing about which names exist.
        """
        wait = self._recovery_throttle.wait_for(who)
        if wait:
            return False, "too many tries - wait before trying again", None, wait
        self._resync()
        rec = self._data.get("users", {}).get(name or "")
        good = hub_recovery.check_code((rec or {}).get("recovery"), code or "")
        if not (rec and good):
            self._recovery_throttle.wrong(who)
            return (False, "that name and code did not work", None,
                    self._recovery_throttle.wait_for(who))
        # the code was right: a bad new password must not burn it
        if not self.valid_password(password):
            return (False, "a password is %d to %d characters, no spaces"
                    % (PASS_MIN, PASS_MAX), None, 0)
        if password == DEFAULT_PASSWORD:
            return False, "choose a password other than the one the hub ships with", None, 0
        rec.update(self._hash(password))
        rec["must_change"] = False
        fresh = hub_recovery.new_code()
        rec["recovery"] = hub_recovery.hash_code(fresh)         # single use: replaced
        self._save()
        for token, (_seen, who_) in list(self._sessions.items()):
            if who_ == name:
                self._sessions.pop(token, None)
        self._fails.clear()
        self._recovery_throttle.right(who)
        return True, None, fresh, 0

    # ------------------------------------------------- security questions
    # Optional (hub_questions.py). Shares the lockout of the recovery code.
    ANSWERED_SECONDS = 600

    def has_questions(self, name: str) -> bool:
        return bool((self._data.get("users", {}).get(name) or {}).get("questions"))

    def set_questions(self, name: str, items):
        rec = self._data.get("users", {}).get(name)
        if rec is None:
            return False, "there is no account called %s" % name
        made, why = hub_questions.make(items)
        if made is None:
            return False, why
        rec["questions"] = made
        self._save()
        return True, None

    def questions_for(self, name: str):
        self._resync()
        rec = self._data.get("users", {}).get(name or "") or {}
        return hub_questions.asked(rec.get("questions"), name or "")

    def answer_questions(self, name: str, answers, who: str):
        """-> (token, why, wait). Right answers log in; the password is NOT touched."""
        wait = self._recovery_throttle.wait_for(who)
        if wait:
            return None, "too many tries - wait before trying again", wait
        self._resync()
        rec = self._data.get("users", {}).get(name or "")
        if not hub_questions.check((rec or {}).get("questions"), answers):
            self._recovery_throttle.wrong(who)
            return (None, "those answers did not work",
                    self._recovery_throttle.wait_for(who))
        self._recovery_throttle.right(who)
        self._fails.clear()
        token = secrets.token_urlsafe(24)
        self._sessions[token] = (time.monotonic(), name)
        self._answered[token] = time.monotonic() + self.ANSWERED_SECONDS
        return token, None, 0

    def just_answered(self, token: str) -> bool:
        return token in self._sessions and self._answered.get(token, 0) > time.monotonic()

    def used_answer(self, token: str):
        self._answered.pop(token, None)

    def reset_to_factory(self):
        """Put the shipped accounts back on the shipped password -> their names.

        Used only by tools/hub_reset_password.py, which runs ON the hub PC and
        edits the local file. Accounts people added keep their own passwords.
        A reset account has no recovery code (it would belong to a password
        that no longer exists) and is asked to change its password again.
        """
        users = self._data.setdefault("users", {})
        done = []
        for name, role in FACTORY_ACCOUNTS:
            users[name] = dict(self._hash(DEFAULT_PASSWORD), role=role, must_change=True)
            done.append(name)
        self._save()
        self._sessions.clear()
        self._fails.clear()
        return done

    # ------------------------------------------------------------- pairing
    # One login on every PC (A14-1). The accounts are COPIED once, after a
    # person proved a pairing code on both machines — see hub_pair.py.
    def export_accounts(self) -> dict:
        """Every account as name -> {salt, hash}. Never a password.

        These bytes leave the PC, which is the whole point — the same password
        then works on the other hub with no internet and no link between them
        afterwards. It is also why nothing may call this without a live
        pairing code.
        """
        return {n: {"salt": r["salt"], "hash": r["hash"],
                    "role": r.get("role", ROLE_USER),
                    "must_change": bool(r.get("must_change"))}
                for n, r in self._data.get("users", {}).items()
                if r.get("salt") and r.get("hash")}

    def import_accounts(self, accounts, replace: bool = False):
        """Take another hub's accounts. -> dict(added, clashed, replaced,
        skipped, why).

        NEVER DELETES, and never overwrites unless a person asked twice.

        A clash is not the rare case, it is the normal one: every hub
        generates the DEFAULT_USER account on first run, so two fresh PCs both
        have that name with different passwords. Skipping it silently would
        make pairing useless exactly when both are new — and the local one
        often cannot be removed first, because remove_user refuses the last
        account. So the first attempt REPORTS the clash and changes nothing,
        and the page offers replacing it as a second, deliberate press.
        """
        users = self._data.setdefault("users", {})
        out = {"added": [], "clashed": [], "replaced": [], "skipped": [],
               "why": None}
        for name, rec in sorted((accounts or {}).items()):
            if not self.valid_name(name) or not isinstance(rec, dict):
                out["skipped"].append(str(name)[:NAME_MAX])
                continue
            salt, digest = str(rec.get("salt") or ""), str(rec.get("hash") or "")
            # A record that is not hex would raise inside _matches and take
            # the login route down with it, so it is refused here instead.
            if not _is_hex(salt, 32) or not _is_hex(digest, 64):
                out["skipped"].append(name)
                continue
            here = name in users
            if here and users[name].get("salt") == salt \
                    and users[name].get("hash") == digest:
                # Already the same account — pairing twice is not a change,
                # and calling it one would end every session for nothing.
                continue
            if here and not replace:
                out["clashed"].append(name)
                continue
            if not here and len(users) >= MAX_USERS:
                out["why"] = ("this hub is full at %d accounts — remove one "
                              "and pair again" % MAX_USERS)
                out["skipped"].append(name)
                continue
            users[name] = {"salt": salt, "hash": digest,
                           # a pairing never promotes anyone the far hub did not
                           "role": rec.get("role") if rec.get("role") in (ROLE_SUPER, ROLE_USER) else ROLE_USER,
                           "must_change": bool(rec.get("must_change"))}
            out["replaced" if here else "added"].append(name)
        if out["added"] or out["replaced"]:
            self._save()
        if out["replaced"]:
            # A replaced account has a different password now. Whoever is
            # logged in under the old one must not stay logged in, for the
            # same reason set_password ends every session.
            self._sessions.clear()
        return out

    def note_paired(self, host: str, names):
        """Kept so callers stay valid. There is no readable password file to
        keep honest any more (the hub stores only hashes), so nothing is written."""
        return None

    def _save(self):
        self._data["set_at"] = time.strftime("%Y-%m-%d %H:%M")
        self.store.parent.mkdir(parents=True, exist_ok=True)
        self.store.write_text(json.dumps(self._data, indent=1), encoding="utf-8")
        try:                                   # best effort; Windows ignores it
            os.chmod(self.store, 0o600)
        except OSError:
            pass

    def set_password(self, password: str, user: str = DEFAULT_USER):
        """Set (or create) one account's password."""
        users = self._data.setdefault("users", {}) if hasattr(self, "_data") else {}
        if not hasattr(self, "_data"):
            self._data = {"users": users}
        users[user] = dict(users.get(user) or {}, **self._hash(password))
        users[user]["must_change"] = password == DEFAULT_PASSWORD
        self._normalise()                 # a new record still gets its role
        self._save()
        # Changing a password ends every session: if it changed because one
        # leaked, leaving the leaked sessions alive defeats the change.
        self._sessions.clear()

    def _matches(self, password: str, user: str = None) -> bool:
        """Constant time, and against ONE named account."""
        users = self._data.get("users", {})
        rec = users.get(user or DEFAULT_USER)
        if not rec:
            return False
        want = bytes.fromhex(rec["hash"])
        got = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                  bytes.fromhex(rec["salt"]), _ITERATIONS)
        return hmac.compare_digest(want, got)   # constant time, not ==

    def _resync(self) -> bool:
        """Adopt the store from disk if it changed under us -> did it change?

        A file read costs nothing next to the PBKDF2 that always follows a
        mismatch, so re-reading on every wrong password is free.
        """
        try:
            data = json.loads(self.store.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if not isinstance(data, dict) or not data.get("users") \
                or data == self._data:
            return False
        self._data = data
        # The sessions in memory belonged to accounts this file no longer
        # describes — the same reason set_password clears them.
        self._sessions.clear()
        return True

    # ---------------------------------------------------------- logging in
    def locked_for(self, who: str) -> int:
        """Seconds this caller must wait, 0 if they may try now."""
        n, until = self._fails.get(who, (0, 0.0))
        left = until - time.monotonic()
        return int(left) + 1 if left > 0 else 0

    def login(self, password: str, who: str, user: str = None):
        """-> (token, None) on success, (None, reason) on failure.

        `user` may be omitted, and then means the account an older hub's single
        password became — so a page that only asks for a password keeps working
        exactly as it did.
        """
        wait = self.locked_for(who)
        if wait:
            return None, "too many tries — wait %d seconds" % wait
        if not self._matches(password or "", user):
            # THE FILE IS THE TRUTH, NOT THIS PROCESS'S MEMORY. Seen
            # 2026-08-26: a second hub process regenerated the password while
            # this one served; the files described the new one and this one
            # went on refusing it — the operator locked out of their own hub.
            # Re-read once before counting a failed try.
            self._resync()
        if not self._matches(password or "", user):
            # COUNTED UNDER A LOCK. Read-modify-write from two request threads
            # interleaves and loses a try, so five wrong passwords could take
            # more than five attempts to lock out - a brute-force gate quietly
            # weaker than the number it advertises. Found 2026-08-21.
            with self._count_lock:
                n, _ = self._fails.get(who, (0, 0.0))
                n += 1
                until = time.monotonic() + _LOCK_SECONDS if n >= _MAX_TRIES else 0.0
                self._fails[who] = (n, until)
            left = _MAX_TRIES - n
            if left > 0:
                # Deliberately the same wording whether the NAME or the
                # password was wrong: saying which is how a stranger learns a
                # valid account name.
                return None, "wrong login — %d %s left" % (
                    left, "try" if left == 1 else "tries")
            return None, "too many tries — wait %d seconds" % _LOCK_SECONDS
        self._fails.pop(who, None)
        token = secrets.token_urlsafe(24)
        self._sessions[token] = (time.monotonic(), user or DEFAULT_USER)
        return token, None

    def logout(self, token: str):
        self._sessions.pop(token or "", None)

    def valid(self, token: str) -> bool:
        seen = self._sessions.get(token or "")
        if seen is None:
            return False
        last_time, user = seen
        if time.monotonic() - last_time > _IDLE_SECONDS:
            self._sessions.pop(token, None)
            return False
        self._sessions[token] = (time.monotonic(), user)    # still being used
        return True

    def user_of(self, token: str) -> str:
        seen = self._sessions.get(token or "")
        if seen is None:
            return ""
        last_time, user = seen
        if time.monotonic() - last_time > _IDLE_SECONDS:
            self._sessions.pop(token, None)
            return ""
        self._sessions[token] = (time.monotonic(), user)
        return user

    def token_of(self, cookie_header: str) -> str:
        for part in (cookie_header or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE:
                return v
        return ""
