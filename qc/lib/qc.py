"""QC framework: what a check is, and the tools every check may use.

A check is one file in `checks/` named `check_*.py` that defines:

    AREA  = "connection"          # which part of the system it guards
    TITLE = "USB cable sharing"
    SLOW  = False                 # True if it drives a real browser (~30 s)

    def run(t):                   # t is a Case
        t.eq(actual, expected, "what this proves")

Nothing registers it — `run_qc.py` finds every `check_*.py` by itself, so
adding a new area of the project to QC is just dropping a file in. See
`qc/README.md`.
"""
# agy's background updater re-runs itself with no console, which opens a visible window (caught 2026-12-18).
__import__("os").environ.setdefault("AGY_CLI_DISABLE_AUTO_UPDATE", "true")
import contextlib
import os
import sys
import time
import traceback


class Failure(Exception):
    """A check gave up early (a precondition it needs is missing)."""


class Case:
    """Collects results for one check. Never raises on a failed assertion —
    a check keeps going so one run reports every problem, not just the first."""

    def __init__(self, name):
        self.name = name
        self.results = []          # (ok, label, detail)

    # ---- assertions -------------------------------------------------
    def ok(self, cond, label, detail=""):
        self.results.append((bool(cond), label, "" if cond else str(detail)))
        return bool(cond)

    def eq(self, got, want, label):
        return self.ok(got == want, label, "got %r, want %r" % (got, want))

    def contains(self, hay, needle, label):
        return self.ok(needle in hay, label,
                       "%r not found in %r" % (needle, str(hay)[:300]))

    def under(self, value, limit, label, unit=""):
        return self.ok(value <= limit, label,
                       "%.1f%s exceeds the %.1f%s budget" % (value, unit, limit, unit))

    def give_up(self, why):
        raise Failure(why)

    # ---- reporting --------------------------------------------------
    @property
    def failed(self):
        return [r for r in self.results if not r[0]]

    @property
    def passed(self):
        return [r for r in self.results if r[0]]


# ---------------------------------------------------------------- paths
from pathlib import Path  # noqa: E402

# No hub a check starts may open the real HTTPS port (hub_https.port_for).
os.environ.setdefault("MICE_HTTPS_PORT", "0")

QC = Path(__file__).resolve().parent.parent
CODE = QC.parent
HUB = CODE / "main_python"
STUDIO = CODE / "nong" / "main_python_set_nong"
STUDIO_WEB = STUDIO / "web"
FIRMWARE = CODE / "firmware"
GENERATED = FIRMWARE / "generated"
# PlatformIO lives in its own venv on the PC; off Windows (the cloud) it is on PATH.
PIO = Path(os.environ.get("USERPROFILE", "")) / ".platformio/penv/Scripts/pio.exe"
if not PIO.is_file():
    import shutil
    PIO = Path(shutil.which("pio") or PIO)

_generated_done = [False]


def agents_any_work():
    """config/ai_agents.json with claude first and no agent kept back: checks of the hand-over mechanics must not
    move with today's quota policy (that policy is asserted on the real file, check_ai_failover)."""
    import json
    cfg = json.loads((CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    cfg["fallback_order"] = ["claude", "codex", "gemini", "claude_agy"]
    cfg["tier_prefer"] = {
        "simple": ["gemini", "codex", "claude", "claude_agy"],
        "normal": ["codex", "claude", "gemini", "claude_agy"],
        "hard": ["claude", "codex", "gemini", "claude_agy"],
    }
    for spec in cfg["agents"].values():
        spec.pop("auto_roles", None)
    return cfg


def hub_src():
    """The hub program's source as ONE text: main.py, then every hub_*.py.

    main.py is being split into smaller files (A26-76). A check that reads
    the source for a pattern must still find it after the code moves, so it
    reads this instead of main.py alone.

    Moved code reads main.py's names late as `_hub.<name>` (A26-93). The
    prefix is dropped here, so a check looking for `flasher.running()` or
    `with _reports_lock:` finds it wherever it now lives.
    """
    parts = [HUB / "main.py"] + sorted(HUB.glob("hub_*.py"))
    text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in parts)
    return text.replace("_hub.", "")



def generated(rel=""):
    """A generated firmware header (command table, servo table, module page).

    These are built per ENV now — one binary per module type — so they live in
    the build folder, not in `src/`. `python firmware/tools/gen_tables.py` with
    no arguments writes the all-types set to `firmware/generated/`, which is
    what QC reads: it is the same generator the firmware build runs, so a check
    that passes here is checking what the board really gets.

    Generated once per QC run, on first use.
    """
    if not _generated_done[0]:
        import subprocess
        r = subprocess.run([sys.executable, str(FIRMWARE / "tools" / "gen_tables.py")],
                           capture_output=True, text=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0:
            raise Failure("gen_tables.py failed: %s"
                          % ((r.stderr or r.stdout or "").strip()[-300:]))
        _generated_done[0] = True
    return GENERATED / rel if rel else GENERATED


# The registries live in code/tools. Put them on the path HERE, once, so any
# check can `import registry` — otherwise it only works in checks that run
# after one which happened to insert the path, and the suite passes or fails
# depending on the order the files are discovered in.
sys.path.insert(0, str(CODE / "tools"))
# The REAL tree (main), seen from a working copy in .staging/<task> or from
# main itself. One rule, config/layout.json (A51-1): never CODE.parent.
from layout import RepoLayout  # noqa: E402
LAYOUT = RepoLayout(CODE)
REAL = LAYOUT.real


# ---------------------------------------------------------------- hub
# Where this run's hubs start. Two staging trees verified at once are two
# processes, and both starting at 8700 meant they fought over ports — or worse,
# one tree's hub answered the other tree's request, which does not fail loudly,
# it silently tests the wrong tree. The pid spreads them out; the range stays
# well clear of the real hub on 8642.
def _free_port():
    """A port the OS says is free, right now.

    It used to be derived from the pid: `8700 + (os.getpid() % 40) * 25`. That
    was fine for two processes and wrong for a pool - Windows hands out pids in
    multiples of 4, so `pid % 40` has only TEN possible values and workers
    collide. A collision here does not fail loudly: one worker's hub answers
    another worker's request, and the check quietly tests the wrong tree.
    Asking the OS removes the guess entirely.

    BUT NOT FROM THE OS'S OWN POOL (2026-10-10). bind(0) hands out the next
    number of the dynamic range (49152+), the same pool every QC Edge draws
    its own listening port from - and Chromium binds with exclusive use, so
    the hub then died on WinError 10013, a few times per gate on the PC. A
    random number below that pool, checked on the address the hub really
    binds (127.0.0.1, no reuse flag, so a port somebody listens on is refused),
    is never handed to anyone else by the OS.
    """
    import random
    import socket
    for _ in range(40):
        port = random.randint(20000, 45000)
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", port))
            return port
        except OSError:
            continue                 # in use, or in a reserved range: next
        finally:
            s.close()
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


# A port that STAYS dead, for the checks that need somewhere nothing answers.
#
# `_free_port()` closes the socket before handing the number back, so the
# number is only free for an instant. That is fine for something about to bind
# it and WRONG for a check that needs it to stay empty: under a parallel gate
# another worker can take that very number, the "dead" address answers, and
# the check fails for a reason that has nothing to do with the code it tests.
# Measured 2026-09-10 - check_voice_bench failed in a gate and passed alone,
# on the day two more port-binding checks were added.
#
# So hold the socket: bound, never listening. Nobody else can take the number
# while this process owns it, and connecting to it is refused, which is
# exactly what "nothing is there" has to mean.
_dead_keep = []


def dead_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    _dead_keep.append(s)            # held for the life of the process
    return s.getsockname()[1]


_hub_port = [_free_port()]


import collections  # noqa: E402
HUB_REQUESTS = collections.deque(maxlen=3000)      # see start_hub / browser.diagnose


def copy_tree_tolerant(src, dst):
    """copytree that does not die when a file vanishes between listing and copying.

    The shared studio folders are written by checks that run at the same moment (a transient _qc_move_*.yaml is created
    and deleted within a second). copytree listed the file, the other check deleted it, and copying raised
    "WinError 2" for it: check_voice_profiles crashed in the crowd while its own code was fine (2026-11-27). A file that is
    gone was never part of the data this check wanted, so it is skipped; every other error still raises.
    """
    import shutil

    def copy(s, d):
        try:
            return shutil.copy2(s, d)
        except FileNotFoundError:
            return d

    return shutil.copytree(src, dst, copy_function=copy)


def isolate_data(main):
    """Give THIS check process its own copy of the studio data folders.

    projects/, sequences/, shows/ and reports/ are shared by every hub that runs
    from the same tree, and ~35 checks save into them under fixed names
    (qc_video_page, qc_welcome, dummy_<date>.yaml ...). One copy of each check
    is fine; two overlapping runs, or two checks using the same name, overwrote
    each other: 3 copies of check_video_page at once passed 1 of 3, and nine
    checks failed the same way (2026-11-26). The auth file, gestures, app list
    and peers folder were already per-process; this is the same rule for the
    data. The copy keeps whatever the tree ships (some checks play the shipped
    sequences) and is removed when the process ends. A check that points
    main.PROJECTS / SEQUENCES somewhere itself still wins.
    """
    if getattr(main, "_qc_data_box", None):
        return main._qc_data_box
    import atexit
    import shutil
    import tempfile
    box = Path(tempfile.mkdtemp(prefix="mice_qc_data_%d_" % os.getpid()))
    root = Path(main.PROJECTS).parent
    for name in ("projects", "sequences", "shows"):
        src = root / name
        if src.is_dir():
            copy_tree_tolerant(src, box / name)
        else:
            (box / name).mkdir()
    # models/ holds 27 MB of robot meshes the checks only READ; copying that
    # into every one of ~150 hubs would cost more than it protects.
    main.PROJECTS, main.SEQUENCES = box / "projects", box / "sequences"
    (box / "reports").mkdir()
    main.REPORTS = box / "reports"      # reports a check files must not appear on other checks' pages
    main.SHOWS = main.shows_mod.Shows(box / "shows", main.SEQUENCES)
    main._qc_data_box = box
    atexit.register(shutil.rmtree, str(box), True)
    return box


def start_hub(fake=True):
    """Boot the hub in-process on a free port, with the fake module on COM99.

    Returns (base_url, main_module). Import order matters: the fake `serial`
    has to be in sys.modules BEFORE main.py imports it.
    """
    import threading
    # The hub keeps its password hash in a file. Point it at a throwaway one
    # per run: QC must never read, write or invalidate the real password on
    # this machine, and a check that changed it would lock the user out of
    # their own hub.
    import os
    import tempfile
    # Studio fits the talk gestures to its rig and the hub writes them beside
    # the saved moves (A46-1): in QC that goes to a throwaway file, never the tree.
    os.environ.setdefault("MICE_GESTURES_MINE", str(Path(tempfile.gettempdir())
                                                    / ("mice_qc_gestures_%d.json" % os.getpid())))
    os.environ["MICE_HUB_AUTH"] = str(Path(tempfile.gettempdir())
                                      / ("mice_qc_auth_%d.json" % _hub_port[0]))
    # This PC's app list (A51-2) is the machine's, like the password
    os.environ["MICE_EXTENSIONS"] = str(Path(tempfile.gettempdir())
                                        / ("mice_qc_ext_%d.json" % _hub_port[0]))
    # ...and so is its language setting (lang_settings.py): a check that saves one must not change the
    # language the real hub on this PC starts in
    os.environ["MICE_LANG_CONFIG"] = str(Path(tempfile.gettempdir())
                                         / ("mice_qc_lang_%d_%d.json" % (os.getpid(), time.time_ns())))
    os.environ["MICE_THEME_CONFIG"] = str(Path(tempfile.gettempdir())
                                          / ("mice_qc_theme_%d_%d.json" % (os.getpid(), time.time_ns())))
    # The seasonal schedule is off here: from 25 December the New Year theme replaced the theme a check
    # had saved, so the same code passed on the 24th and failed on the 25th. A check of the schedule
    # itself turns it on, or passes its own date.
    Path(os.environ["MICE_THEME_CONFIG"]).write_text('{"event": {"enabled": false}}', encoding="utf-8")
    # A hub in QC never starts a real voice helper (A55-1): a check that points
    # the helper at a dead port expects "not running", not a model loading.
    # The apps on this PC find each other through files in one temp folder. A QC hub that shared it
    # with the REAL hub on the same PC saw its Cameras and Voice apps (and read the real webcam through
    # them): the camera checks failed on a PC that had MiceHub open and passed in the cloud. A
    # throwaway folder per QC run keeps the QC hub alone. A check that sets its own folder wins.
    _peers_now = os.environ.get("MICE_PEERS_DIR", "")
    if not _peers_now or "mice_qc_peers_" in _peers_now:
        # a fresh folder per hub: a worker process runs several checks one after another, and a later
        # hub must not meet the peers an earlier one left
        os.environ["MICE_PEERS_DIR"] = str(Path(tempfile.gettempdir()) / ("mice_qc_peers_%d_%d" % (os.getpid(), time.time_ns())))
    os.environ["MICE_VOICE_AUTOSTART"] = "0"
    os.environ["MICE_STOP_SWEEP"] = "0"          # POST /api/quit must not end this PC's apps
    # QC pages are shown exactly as written ("off"): the checks look for the page's own words. The
    # Thai default (MICE-lang.js) has its own check, check_language.
    os.environ["MICE_LANG"] = "off"
    if fake:
        sys.path.insert(0, str(QC / "lib"))
        import fake_serial
        fake_serial.install()
    sys.path.insert(0, str(HUB))
    import webbrowser
    webbrowser.open = lambda *a, **k: None      # never pop a browser in QC
    import main
    isolate_data(main)
    main.HOST = "127.0.0.1"  # isolated fake Hub; never expose a test listener to the LAN
    import socketserver
    # QC output stays readable, but every request is REMEMBERED (time, method, path,
    # status): when a browser page reports nothing, browser.diagnose() reads this to
    # say whether the page was ever fetched and whether the browser logged in.
    def _remember(self, fmt, *args):
        try:
            HUB_REQUESTS.append((time.time(), self.command, self.path.split("?")[0],
                                 args[1] if len(args) > 1 else ""))
        except Exception:                             # noqa: BLE001 - logging never breaks a hub
            pass
    main.Handler.log_message = _remember
    # A browser that navigates away mid-request leaves a half-written response,
    # which the stdlib server dumps as a traceback. Expected here, and it
    # drowns the actual results.
    socketserver.BaseServer.handle_error = lambda *a, **k: None
    # A PORT THE OS OFFERED CAN STILL REFUSE TO BIND. _free_port() closes the
    # socket before the hub binds it again, and in that gap Windows can hand
    # the same number to another worker or fold it into a reserved range
    # (WinNAT/Hyper-V): the hub thread then dies on bind with WinError 10013
    # or the port is taken, and every later request answers "connection
    # refused" six seconds later - which reads as a broken check, not a busy
    # machine. That cost two full gates on 2026-09-08 alone (check_responsive,
    # check_themes), so this tries again on a fresh port and says so plainly
    # when it truly cannot listen.
    base = ""
    for attempt in range(4):
        _hub_port[0] = _free_port()
        main.HOST = "127.0.0.1"  # fake Hub never listens on physical adapters
        main.PORT = _hub_port[0]
        th = threading.Thread(target=main.main, daemon=True)
        th.start()
        base = "http://127.0.0.1:%d" % main.PORT
        for _ in range(60):                      # wait for the socket
            try:
                get(base + "/api/ports", timeout=2)
                break
            except Exception:
                if not th.is_alive():
                    break                        # it died on bind: new port
                time.sleep(0.1)
        else:
            break                                # timed out, but still alive
        if th.is_alive():
            break                                # answering: we are up
    else:
        raise Failure("the QC hub could not listen on any port after 4 tries "
                      "- something on this machine is taking them, or a "
                      "reserved range moved")
    # Set a known password and LOG IN, exactly the way the page does — the
    # cookie then rides on every later call through get/post/cmd. Checks that
    # assert the gate itself (check_hub_auth) drive it without this session.
    # POINT THE PASSWORD AT THE THROWAWAY STORE, WHATEVER HAPPENED BEFORE.
    # main.AUTH_STORE is worked out when main is imported, and a check that
    # does `import main` before calling this - several do - has already bound
    # it to the REAL one. set_password then rewrote the user's actual hub
    # password and the plain-text copy beside it, on their machine. Found on
    # 2026-08-20 when the hub refused a login at the bench and the password
    # file read `qc-test-password`.
    import tempfile as _tf
    throwaway = Path(_tf.gettempdir()) / ("mice_qc_auth_%d.json" % os.getpid())
    main.AUTH_STORE = throwaway
    main._auth[:] = []                    # noqa: SLF001 - rebuild against it
    main.auth().set_password(HUB_PASSWORD)
    assert main.auth().store == throwaway, (
        "QC is about to write the real password file: %s" % main.auth().store)
    login(base)
    return base, main


def hub_serial(main, port="COM99"):
    """The live Serial object the hub holds for `port`, or None.

    Lets a check push bytes at the hub the way a real board does — including
    the awkward ones, like a log line that has not finished printing yet.
    """
    ent = main._usb_open.get(port)          # noqa: SLF001 - QC looks inside
    return ent["ser"] if ent else None


# The password QC sets on the throwaway store, and the cookie it gets back.
HUB_PASSWORD = "qc-test-password"
_cookie = [""]


def login(base, password=None):
    """Log in for real and keep the cookie. Returns the Set-Cookie value."""
    import json as _json
    import urllib.request
    req = urllib.request.Request(
        base + "/api/login",
        data=_json.dumps({"password": password or HUB_PASSWORD}).encode(),
        method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        _cookie[0] = (r.headers.get("Set-Cookie") or "").split(";")[0]
    return _cookie[0]


def logout_qc():
    """Forget the session — for checks that need to be logged OUT."""
    _cookie[0] = ""


def _with_cookie(req):
    if _cookie[0]:
        req.add_header("Cookie", _cookie[0])
    return req


def get(url, timeout=30):
    """GET -> (status, body). An HTTP error is a result, not an exception:
    checks assert on the status themselves."""
    import urllib.request
    import urllib.error
    try:
        with urllib.request.urlopen(_with_cookie(urllib.request.Request(url)),
                                    timeout=timeout) as r:
            return r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def raw_get(url, timeout=30):
    """GET without following redirects -> (status, Location or body).

    `get()` uses urlopen, which follows a 302 silently — so a check written
    with it cannot tell "the page is served here" from "the browser was sent
    somewhere else", which is exactly the difference a redirect check is about.
    """
    import urllib.request
    import urllib.error

    class _NoFollow(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None

    opener = urllib.request.build_opener(_NoFollow)
    try:
        with opener.open(_with_cookie(urllib.request.Request(url)),
                         timeout=timeout) as r:
            return r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return e.code, e.headers.get("Location", "")
        return e.code, e.read().decode(errors="replace")


def post(url, data=b"", timeout=30):
    """POST -> (status, body), same contract as get(): an HTTP error is a
    result the check asserts on, not an exception it has to catch."""
    import urllib.request
    import urllib.error
    req = _with_cookie(urllib.request.Request(url, data=data, method="POST"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def cmd(base, c, port="COM99", bus=0, timeout=30):
    """Send one module command the way Nong Studio does."""
    import urllib.parse
    return get("%s/api/usb/cmd?port=%s&id=%d&c=%s"
               % (base, port, bus, urllib.parse.quote(c)), timeout)


# ---------------------------------------------------------------- runner
def run_check(mod):
    """Run one check module, return (Case, seconds, crash-or-None)."""
    import threading
    t = Case(getattr(mod, "TITLE", mod.__name__))
    t0 = time.time()
    crash = None
    thread_errors = []
    err_lock = threading.Lock()
    prev_hook = threading.excepthook

    def _on_thread_error(args):
        if args.exc_type is SystemExit:
            return
        name = getattr(args.thread, "name", "") or "unknown"
        tb = "".join(traceback.format_exception(
            args.exc_type, args.exc_value, args.exc_traceback))
        with err_lock:
            thread_errors.append((name, tb.strip()))

    threading.excepthook = _on_thread_error
    try:
        mod.run(t)
    except Failure as e:
        crash = "gave up: %s" % e
    except Exception:
        crash = traceback.format_exc(limit=6)
    finally:
        threading.excepthook = prev_hook
        with err_lock:
            caught = list(thread_errors)
        for name, detail in caught:
            t.ok(False, "unhandled exception in background thread %s" % name, detail)
    return t, time.time() - t0, crash


@contextlib.contextmanager
def firmware_image(main, module_type="nong"):
    """A flashable image for a check, whether or not this PC has built the firmware.

    A fresh worktree has no firmware/.pio, and a check about what the hub DOES with an image
    must not fail because nobody ran `pio run` there. If the real image is complete it is used
    as is; otherwise the hub is pointed at a temporary firmware folder holding placeholder
    parts, and pointed back afterwards.
    """
    import shutil
    import tempfile

    import hub_flash

    if main.flash_image(module_type).get("ready"):
        yield
        return
    tmp = Path(tempfile.mkdtemp(prefix="qc_fwimage_"))
    was_dir, was_app0 = main.FIRMWARE_DIR, hub_flash.BOOT_APP0
    try:
        shutil.copytree(was_dir / "config", tmp / "config")
        d = tmp / ".pio" / "build" / hub_flash.flash_env(module_type)
        d.mkdir(parents=True)
        for name in ("bootloader.bin", "partitions.bin", "firmware.bin"):
            (d / name).write_bytes(b"qc placeholder")
        if not was_app0.is_file():
            (tmp / "boot_app0.bin").write_bytes(b"qc placeholder")
            hub_flash.BOOT_APP0 = tmp / "boot_app0.bin"
        main.FIRMWARE_DIR = tmp
        yield
    finally:
        main.FIRMWARE_DIR, hub_flash.BOOT_APP0 = was_dir, was_app0
        shutil.rmtree(tmp, ignore_errors=True)
