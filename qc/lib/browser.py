"""Drive the real web app in headless Edge, for checks that must prove what
the BROWSER does (not what a python copy of the logic would do).

Everything here is a lesson that cost time to learn — read before changing:

* Edge's launcher hands the URL to a child process and exits. A bare Popen
  returns with nothing loaded, and subprocess pipes never close. Start-Process
  is the only reliable launcher.
* A user-data-dir is used by ONE Edge at a time. Reuse a profile that a
  leftover instance still holds and the new URL is silently swallowed — the
  page never loads and nothing says why. Always a fresh profile per run, and
  always kill the tree afterwards (they are tagged so QC only kills its own).
* `--virtual-time-budget` advances time in huge jumps, so an animation loop
  steps straight over whole segments. Anything that measures playback timing
  must run in REAL time.
* `--dump-dom` never completes while the page keeps issuing fetches, so a page
  in live/monitor mode cannot be read that way. Such checks report through the
  fake module instead (see marker()).
* `alert()` blocks a headless browser forever. The driver stubs it.
"""
import os
import subprocess
import time
from pathlib import Path

import tempfile

QC = Path(__file__).resolve().parent.parent
CODE = QC.parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
# Off Windows (a cloud session with no PC): Chromium, launched directly.
WINDOWS = os.name == "nt"
if not WINDOWS:
    EDGE = os.environ.get("MICE_QC_CHROME", "/opt/pw-browsers/chromium")
# Marks our processes so we never kill the user's own browser — and carries
# this RUN's process id, so two QC runs (two staging trees, verified at the
# same time) cannot kill each other's browsers. kill() matches on the whole
# tag, so a second run is invisible to the first.
# IT ENDS IN "END" ON PURPOSE. kill() matches the tag with `-like '*TAG*'`, and
# without a terminator the tag of pid 123 is a substring of the tag of pid 1234:
# one worker's kill() then killed ANOTHER worker's Edge mid-page. The page never
# said "done", the check waited out its whole grace (~200 s) and failed with
# nothing reported - the flake that hit a different browser check every full
# gate (A26-94, found by Codex 2026-09-23). A pool spawns a fresh process per
# check, so a gate holds hundreds of pids and a prefix pair is near certain.
def tag_for(pid):
    """This run's mark on its own browsers. One per process, and never a
    substring of another process's mark."""
    return "MICEQCBROWSER%dEND" % pid


TAG = tag_for(os.getpid())
# Browser profiles live in the system temp dir, NOT the repo: Edge keeps file
# locks for a while after it is killed, so a profile written into qc/ survives
# the cleanup and litters the project. Scratch belongs outside the source tree.
SCRATCH = Path(tempfile.gettempdir()) / "mice_qc"


def available():
    return Path(EDGE).is_file()


def _launch(url, prof, flags=()):
    """Start one tagged headless browser on url; Start-Process on Windows.

    `flags` are extra switches for one check only - e.g. a sound check needs
    --autoplay-policy=no-user-gesture-required, because a browser under test
    has no user to tap, and without a tap an AudioContext never runs.
    """
    if not WINDOWS:
        # software WebGL: with --disable-gpu Studio's 3D view throws on load
        subprocess.Popen([EDGE, "--headless=new", "--use-angle=swiftshader",
                          "--enable-unsafe-swiftshader", "--no-sandbox",
                          "--no-first-run", "--disable-extensions", "--" + TAG,
                          "--enable-logging", "--log-file=" + prof + ".edge.log", "--v=0"]
                         + list(flags) + ["--user-data-dir=" + prof, url],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Start-Process -FilePath '%s' -ArgumentList "
                    "'--headless=new','--disable-gpu','--no-sandbox',"
                    "'--no-first-run','--disable-extensions','--%s',%s"
                    "'--enable-logging','--log-file=%s.edge.log','--v=0',"
                    "'--user-data-dir=%s','%s' -NoNewWindow"
                    % (EDGE, TAG, "".join("'%s'," % f for f in flags), prof, prof, url)],
                   timeout=60)


def dump_dom(url, prof, out, budget_ms, timeout=200, err=True):
    """Load url headless, run `budget_ms` of virtual time, write the DOM to out.

    For a page that goes idle; one that keeps fetching never finishes (see
    the module docstring). Returns the finished process, output captured, so a
    caller can say why nothing was written.
    """
    SCRATCH.mkdir(parents=True, exist_ok=True)   # the redirect needs its folder
    if not WINDOWS:
        with open(out, "wb") as so, open(out + ".err" if err else os.devnull, "wb") as se:
            return subprocess.run(
                [EDGE, "--headless=new", "--use-angle=swiftshader",
                 "--enable-unsafe-swiftshader", "--no-sandbox", "--no-first-run",
                 "--disable-extensions", "--" + TAG, "--user-data-dir=" + prof,
                 "--virtual-time-budget=%d" % budget_ms, "--dump-dom", url],
                stdout=so, stderr=se, timeout=timeout, start_new_session=True)
    ps = ("$a=@('--headless=new','--disable-gpu','--no-sandbox','--no-first-run',"
          "'--disable-extensions','--%s','--user-data-dir=%s',"
          "'--virtual-time-budget=%d','--dump-dom','%s'); "
          "Start-Process -FilePath '%s' -ArgumentList $a -NoNewWindow -Wait "
          "-RedirectStandardOutput '%s'" % (TAG, prof, budget_ms, url, EDGE, out))
    if err:
        ps += " -RedirectStandardError '%s.err'" % out
    return subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                          capture_output=True, text=True, errors="replace",
                          timeout=timeout)


def _ours_linux():
    """Pids of our tagged browsers, or None when ps could not answer."""
    r = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True,
                       timeout=60)
    if r.returncode != 0 or not (r.stdout or "").strip():
        return None
    pids = []
    for ln in r.stdout.splitlines():
        pid, _, args = ln.strip().partition(" ")
        if not pid.isdigit():
            return None                      # not ps output at all
        if "--" + TAG in args:
            pids.append(int(pid))
    return pids


# The driver stub every page gets: silence modal dialogs, and give the check a
# way to report back over the module wire (which the fake records).
PRELUDE = """
<script>
window.alert=function(){}; window.confirm=function(){return true;};
// Reporting a mark, for BOTH preludes. One copy: A0-11 hardened the raw page's
// version and left this one bare, and the check that kept failing under load
// was the one using the bare copy.
//
// A mark can genuinely fail: fake_serial refuses two writers at once by design
// (two commands on the wire at once), and under load that happens. A dropped
// mark fails the check for a reason that has nothing to do with the code under
// test, so it retries. A mark that never lands after all the tries still fails
// the check, which is what should happen.
window.qcMark=function(m, tries){
  tries = tries || 0;
  return fetch("/api/usb/cmd?port=COM99&id=0&c=" +
               encodeURIComponent("MOVE QCMARK " + m))
    .then(function(r){ if (!r || !r.ok) throw new Error("mark refused"); })
    .catch(function(){
      // THE CABLE IS SHARED, AND THE HUB USES IT TOO. Its own port probe holds
      // the fake port for up to 5.4 s (an RS485 census), and while it does,
      // every mark is refused with "Access is denied". Four tries over 600 ms
      // gave up inside that window, so the page reported NOTHING and the check
      // said "[]" - which reads as a dead page (A26-94, 2026-09-23: identity,
      // loop_return and modsite_back, all green alone).
      // 40 tries x 250 ms outlasts the census; a page that truly cannot talk
      // still fails the check, just later.
      // KEEP TRYING UNTIL THE PAGE'S OWN WINDOW ENDS. 10 s was still not
      // enough on 2026-09-23: check_loop_return reported nothing at all
      // while the hub held the cable for a longer stretch. 400 x 250 ms
      // is 100 s, inside the page window + grace, so a mark lands as soon
      // as the cable frees and a page that truly cannot talk still fails.
      if (tries >= 400) return;
      return new Promise(function(go){ setTimeout(go, 250); })
        .then(function(){ return window.qcMark(m, tries + 1); });
    });
};
window.qcFail=function(e){ qcMark("ERROR-" + String(e && e.message || e)
  .replace(/[^A-Za-z0-9]/g,"_").slice(0,60)); };
// Wait for something to BE TRUE, not for a number of milliseconds. A fixed
// sleep is a bet on how fast the machine is today: under load the page has not
// finished, the driver measures an empty list, and the check reports a bug
// that does not exist. Returns true if the condition came good, false if the
// deadline passed, so the caller can say what it was waiting for and a real
// failure still fails.
window.qcWaitFor = function(cond, ms, step){
  ms = ms || 8000; step = step || 100;
  return new Promise(function(done){
    var until = Date.now() + ms;
    (function poll(){
      var ok = false;
      try{ ok = !!cond(); }catch(e){ ok = false; }
      if (ok) return done(true);
      if (Date.now() > until) return done(false);
      setTimeout(poll, step);
    })();
  });
};
// THE APP AND THE CABLE, before a driver touches either. Studio logs in, loads
// app.js and then opens the link, and none of that happens in a fixed number
// of milliseconds on a machine running sixteen checks. Drivers that slept
// instead threw on a missing element, or sent a mark the link dropped, and the
// check failed in the gate while passing alone (A26-94, 2026-09-22/23).
// It resolves either way: a page that is never ready still gets measured, and
// the check says what was missing instead of waiting out its whole grace.
window.qcStudioReady = function(ms){
  return qcWaitFor(function(){
    return typeof rawCmd === "function" && typeof addKey === "function"
        && typeof haveUsb === "function" && haveUsb();
  }, ms || 8000);   // budget: check_browser_budget
};
</script>
"""


def _quiet_start():
    """Begin a browser run from a known-silent state.

    Every check shares ONE list of marks (fake_serial.qc_marks) and every hub a
    check starts stays alive for the rest of the process — start_hub runs it on
    a daemon thread and nothing ever stops it. So a page from the PREVIOUS
    check, killed a moment ago but with a request already in flight, can still
    be recorded into THIS check's marks. Its stray "done" then ends this
    check's wait before the real page has said anything, and the check fails
    with "nothing reported" while the code it tests is fine.

    That is not hypothetical: it is exactly what a stray measurement script did
    to check_responsive on 2026-08-18, and it explains why a different browser
    check failed on each full run and every one of them passed alone.

    So: kill anything left over, let the last request land, and only then clear
    the marks. Cheap, and it makes each browser check independent of the one
    before it.
    """
    import fake_serial
    kill()
    _wait_until_gone()
    del fake_serial.qc_marks[:]


def _running():
    """How many of OUR browsers are still alive (never the user's own).

    -1 means the question could not be answered. It used to answer 0 for that,
    which reads as "all gone" and let the next page start into a machine still
    full of browsers - a query that fails under load certifying the opposite of
    what it saw (A26-94).
    """
    if not WINDOWS:
        try:
            pids = _ours_linux()
        except (subprocess.SubprocessError, OSError):
            return -1
        return -1 if pids is None else len(pids)
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "@(Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | "
                            "Where-Object { $_.CommandLine -like '*%s*' }).Count" % TAG],
                           capture_output=True, text=True, timeout=60)
    except subprocess.SubprocessError:
        return -1
    if r.returncode != 0:
        return -1
    try:
        return int((r.stdout or "").strip())
    except ValueError:
        return -1


def _wait_until_gone(timeout=20):
    """Wait for the last browser to actually die before starting another.

    kill() sends taskkill and returns; the processes take a moment. Starting
    the next check while several are still shutting down is how a page ends up
    launching slowly, missing its window and reporting nothing — the failure
    that has hit five different browser checks, each of which passed when run
    on its own.
    """
    end = time.time() + timeout
    unknown = 0
    while time.time() < end:
        n = _running()
        if n == 0:
            return True
        if n < 0:
            unknown += 1
        time.sleep(0.3)
    print("QC SLOW: browsers still alive after %ds (%d unanswered queries)"
          % (timeout, unknown), flush=True)
    return False


def _login_js():
    """A script that logs the browser in before anything else runs.

    Synchronous on purpose. An async login is a race: the driver script runs on
    load and fires its first fetch immediately, and if the cookie has not landed
    yet that call comes back 401 and the check fails for a reason that is not
    the code under test. This is a test harness talking to a hub on loopback, so
    the one blocking request costs nothing and removes the race entirely.
    """
    import qc as _F
    return ("""
<script>
(function(){
  try{
    var x = new XMLHttpRequest();
    x.open("POST", "/api/login", false);          // false = synchronous
    x.setRequestHeader("Content-Type", "application/json");
    x.send(JSON.stringify({password: "%s"}));
  }catch(e){ /* the gate check drives a logged-OUT page on purpose */ }
})();
</script>
""" % _F.HUB_PASSWORD)


def _tag():
    """A suffix nothing else can be using.

    Every temporary file and browser profile carries it. Before the checks ran
    in parallel they did not have to: one process, one driver page, one profile
    at a time. With a pool, two workers wrote `_qcdriver.html` into the SAME
    studio folder and each loaded the other's test - which does not fail, it
    passes the wrong test. The millisecond timestamp the profiles used was not
    enough either: workers start together, and two of them landed in the same
    millisecond. The pid is what actually differs.
    """
    return "%d_%d" % (os.getpid(), int(time.time() * 1000) % 100000)


def _studio_login_js():
    """Use Studio's real login once after its blocking app script has loaded."""
    import qc as _F
    return '''<script>
if (typeof appLogin === "function") {
  document.getElementById("loginUser").value = "super_admin";
  document.getElementById("loginPass").value = "%s";
  appLogin();
}
</script>''' % _F.HUB_PASSWORD


def page(driver_js, query="", seconds=20, studio_web=None, studio_login=True,
         hub_login=True, flags=()):
    """Serve the real Studio index.html + a driver script, load it, wait, kill.

    The temp page lives in the studio web folder so every relative asset
    resolves, and is always removed again.
    """
    _quiet_start()
    web = studio_web or (QC.parent / "nong" / "main_python_set_nong" / "web")
    src = (web / "index.html").read_text(encoding="utf-8")
    drv = web / ("_qcdriver_%s.html" % _tag())
    # Callers name the driver page in their URL as `_qcdriver.html`, because
    # that is what it is CALLED, not where it happens to live this run. The
    # real file carries a per-process suffix so two workers cannot load each
    # other's test, and the URL is corrected here rather than in ten checks.
    query = query.replace("_qcdriver.html", drv.name)
    login = _studio_login_js() if studio_login else ""
    drv.write_text((_login_js() if hub_login else "") + src + PRELUDE + login + "<script>\n" + driver_js + "\n</script>",
                   encoding="utf-8")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    # parenthesised: "/" and "%" share precedence, so without them python
    # tries Path % int
    prof = str(SCRATCH / ("profile_%s" % _tag()))
    import fake_serial
    _before = len(fake_serial.qc_marks)      # before the browser can say anything
    _LAST.update(prof=prof, page=drv.name, t0=time.time())
    try:
        _launch(query, prof, flags)
        _wait_for_done(seconds, start=_before)
    finally:
        drv.unlink(missing_ok=True)
        kill()
        _rmtree(prof)


# What the last launched page was, so a silent page can be explained (diagnose).
_LAST = {"prof": None, "page": None, "t0": 0.0}


def _tail(path, n=400):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except OSError:
        return []


def diagnose(last=None, requests=None, running=None):
    """One line on WHY a page reported nothing (the QC SILENT flake).

    It says, from what this process can see: did the browser fetch the driver
    page from the hub, did it log in, did it load scripts, how long ago was its
    last request, did Edge write errors to its own log or leave a crash dump,
    how many of our browser processes are alive. Asked 2026-11-26: the silent
    pages pass alone, load alone does not reproduce them, a relaunch does not
    cure them - so the next one has to explain itself.
    """
    last = last or _LAST
    if requests is None:
        import qc as _F
        requests = list(getattr(_F, "HUB_REQUESTS", []))
    since = last.get("t0") or 0.0
    mine = [r for r in requests if r[0] >= since]
    page = last.get("page") or ""
    got = [r for r in mine if page and page in r[2]]
    login = [r for r in mine if r[2] == "/api/login"]
    assets = [r for r in mine if r[2].split("?")[0].endswith((".js", ".css"))]
    marks = [r for r in mine if "/api/" in r[2] and r[2] != "/api/login"]
    prof = last.get("prof") or ""
    errs = [l.strip()[:140] for l in _tail(prof + ".edge.log")
            if any(k in l.lower() for k in ("error", "fatal", "crash", "net::"))
            and "fallback_task_provider" not in l][-3:]
    dumps = len(list(Path(prof).glob("**/*.dmp"))) if prof and Path(prof).exists() else 0
    age = ("%.0fs ago" % (time.time() - mine[-1][0])) if mine else "never"
    procs = _running() if running is None else running
    return ("QC DIAG: page GET %s (%s); login POST %s; %d script/style requests; "
            "%d other hub calls; last hub request %s; browser processes %s; crash dumps %d; "
            "browser log errors: %s"
            % ("yes" if got else "NO", ",".join(str(r[3]) for r in got[:2]) or "-",
               "yes" if login else "NO", len(assets), len(marks), age, procs, dumps,
               " || ".join(errs) or "none"))


def _wait_for_done(seconds, grace=150, start=None):
    """Wait for the driver to say "done" — do not just sleep a fixed time.

    A fixed sleep is a race: when Edge starts slowly (several browser checks in
    one run, a loaded machine) the page is killed mid-way and the check fails
    with "nothing reported", even though the code under test is fine. An
    intermittently failing suite is one people learn to ignore, which is worse
    than no suite.

    So: return the moment the driver reports "done", and be patient beyond the
    nominal time if it has not. Healthy runs get FASTER, slow ones stop
    flaking.

    The grace is deliberately LARGE. It costs nothing when things are well —
    the wait ends the instant "done" arrives — and it is the whole defence
    when they are not. It was 25s, which was still a bet on machine speed: with
    every page now logging in first, three separate full runs failed on three
    different browser checks, each passing alone. A check that genuinely hangs
    still fails, just later.
    """
    import fake_serial
    # The caller captures this BEFORE launching the browser. Capturing it here
    # meant a page that reported before this line ran was invisible: its marks
    # were already in the list, so the wait sat until the deadline and the
    # check reported nothing.
    if start is None:
        start = len(fake_serial.qc_marks)
    deadline = time.time() + seconds + grace
    while time.time() < deadline:
        # A tagged "GATE~done" is done too: check_crash_gate sent one and every
        # gate sat out the whole grace for it - 170 s wasted (2026-09-16).
        if any(is_done(m) for m in fake_serial.qc_marks[start:]):
            time.sleep(0.4)          # let the last report land
            return True
        time.sleep(0.2)
    if len(fake_serial.qc_marks) > start:
        # The page talked but never said done: the grace was wasted, not needed.
        print("QC SLOW: a page reported but never sent done - waited %.0fs "
              "for nothing" % (seconds + grace), flush=True)
    else:
        # NOTHING AT ALL. Two very different faults look the same from here -
        # a browser that never ran the driver, and a driver whose marks were
        # all refused while the hub held the cable - so say which is which
        # instead of leaving "[]" for the next person to guess at (A26-94).
        print(diagnose(), flush=True)
        print("QC SILENT: the page reported nothing in %.0fs (%d browser(s) of "
              "ours alive, %d bytes on the wire) - it either never ran or could "
              "not reach the cable"
              % (seconds + grace, max(0, _running()), len(fake_serial.wire)),
              flush=True)
    return False


def is_done(mark):
    return mark == "done" or mark.endswith("~done")


def raw_page(html, base, seconds=20, name=None, flags=()):
    """Serve an arbitrary page from the studio web folder and load it.

    Used by checks that drive OTHER pages (in iframes) rather than the studio
    app itself. Media queries inside an iframe respond to the IFRAME's width,
    so this is a real way to test phone layouts without resizing the browser.
    """
    _quiet_start()
    web = QC.parent / "nong" / "main_python_set_nong" / "web"
    name = name or ("_qcraw_%s.html" % _tag())
    f = web / name
    # NOT the studio PRELUDE: that reports via rawCmd(), which lives in app.js
    # and a raw page never loads it. Talk to the fake module directly instead.
    raw_prelude = """
<script>
window.alert=function(){}; window.confirm=function(){return true;};
// A report that does not arrive fails the check for a reason that has nothing
// to do with the code under test. This used to be a bare .catch(){} — one
// dropped fetch and a measurement simply vanished, so the suite failed at
// random under load and passed when run alone. A suite that fails randomly is
// one people learn to ignore.
//
// So a mark RETRIES. The port behind it is a single fake serial line shared by
// every mark, and under load a request can be refused; four attempts spaced
// 150 ms apart cover that without hiding a real failure, because a mark that
// never lands after all four still fails the check.
window.qcMark=function(m, tries){
  tries = tries || 0;
  return fetch("/api/usb/cmd?port=COM99&id=0&c=" +
               encodeURIComponent("MOVE QCMARK " + m))
    .then(function(r){ if (!r || !r.ok) throw new Error("mark refused"); })
    .catch(function(){
      // THE CABLE IS SHARED, AND THE HUB USES IT TOO. Its own port probe holds
      // the fake port for up to 5.4 s (an RS485 census), and while it does,
      // every mark is refused with "Access is denied". Four tries over 600 ms
      // gave up inside that window, so the page reported NOTHING and the check
      // said "[]" - which reads as a dead page (A26-94, 2026-09-23: identity,
      // loop_return and modsite_back, all green alone).
      // 40 tries x 250 ms outlasts the census; a page that truly cannot talk
      // still fails the check, just later.
      // KEEP TRYING UNTIL THE PAGE'S OWN WINDOW ENDS. 10 s was still not
      // enough on 2026-09-23: check_loop_return reported nothing at all
      // while the hub held the cable for a longer stretch. 400 x 250 ms
      // is 100 s, inside the page window + grace, so a mark lands as soon
      // as the cable frees and a page that truly cannot talk still fails.
      if (tries >= 400) return;
      return new Promise(function(go){ setTimeout(go, 250); })
        .then(function(){ return window.qcMark(m, tries + 1); });
    });
};
window.qcFail=function(e){ qcMark("ERROR-" + String(e && e.message || e)
  .replace(/[^A-Za-z0-9]/g,"_").slice(0,60)); };
// Wait for something to BE TRUE, not for a number of milliseconds. A fixed
// sleep is a bet on how fast the machine is today: under load the page has not
// finished, the driver measures an empty list, and the check reports a bug
// that does not exist. Returns true if the condition came good, false if the
// deadline passed, so the caller can say what it was waiting for and a real
// failure still fails.
window.qcWaitFor = function(cond, ms, step){
  ms = ms || 8000; step = step || 100;
  return new Promise(function(done){
    var until = Date.now() + ms;
    (function poll(){
      var ok = false;
      try{ ok = !!cond(); }catch(e){ ok = false; }
      if (ok) return done(true);
      if (Date.now() > until) return done(false);
      setTimeout(poll, step);
    })();
  });
};
</script>
"""
    f.write_text(_login_js() + raw_prelude + html, encoding="utf-8")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    prof = str(SCRATCH / ("profile_%s" % _tag()))
    import fake_serial
    _before = len(fake_serial.qc_marks)      # before the browser can say anything
    _LAST.update(prof=prof, page=name, t0=time.time())
    try:
        _launch("%s/studio/%s" % (base, name), prof, flags)
        # Wait for the page to SAY it is finished, exactly like page() does.
        # A fixed sleep is a race: with several browser checks in one run the
        # machine is loaded, Edge starts slowly, and the page gets killed
        # mid-measurement — the suite then fails on checks that pass fine on
        # their own. An intermittently failing suite is one people learn to
        # ignore, which is worse than no suite. A driver that never marks
        # "done" simply waits the full time as before.
        _wait_for_done(seconds, start=_before)
    finally:
        f.unlink(missing_ok=True)
        kill()
        _rmtree(prof)


def kill(tag=None):
    """Kill only the Edge processes QC started (matched by our tag, or by
    another QC process's tag when `tag` is given: the hard-limit kill)."""
    tag = tag or TAG
    if not WINDOWS:
        import signal
        try:
            for pid in _ours_linux() or []:
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        except (subprocess.SubprocessError, OSError):
            pass
        return
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | "
                    "Where-Object { $_.CommandLine -like '*%s*' } | "
                    "ForEach-Object { taskkill /F /T /PID $_.ProcessId }" % tag],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)


def _rmtree(p):
    """Edge still holds file locks for a moment after taskkill, so a single
    rmtree leaves a profile dir behind. Retry briefly, then give up quietly —
    sweep() clears any stragglers on the next run."""
    import shutil
    try:
        Path(str(p) + ".edge.log").unlink(missing_ok=True)
    except OSError:
        pass                  # Edge still holds its log: sweep() takes it next run
    for _ in range(6):
        shutil.rmtree(p, ignore_errors=True)
        if not Path(p).exists():
            return
        time.sleep(0.4)


_OWNER = None


def _owner_alive(path):
    """True if the file/dir's name carries the pid of a process that is still running.

    Profiles and driver pages are named `<kind>_<pid>_<ms>`. A nested QC run (check_dev_tools
    -> tools/sabotage.py -> run_qc.py) called sweep() at its start and deleted EVERY driver
    page and browser profile in the shared folders, including those of the outer run's
    browser checks that were running at that moment: the page then got a 404 for its own
    driver ("QC DIAG: page GET yes (404) ... login POST NO"), reported nothing, sat out
    seconds+grace and failed, and passed alone. Seen in 7 of 8 full runs, 2026-11-26.
    """
    global _OWNER
    import re
    if _OWNER is None:
        _OWNER = re.compile(r"^(?:profile|_qc[a-z]+)_(\d+)_\d+")
    m = _OWNER.match(Path(path).name)
    if not m:
        return False
    import runlock
    return runlock.pid_alive(int(m.group(1)))


def sweep(scratch=None, webs=None):
    """Delete scratch left by earlier runs (including any from older versions
    that still wrote into the repo) - never what a RUNNING process owns."""
    scratch = SCRATCH if scratch is None else Path(scratch)
    for p in list(scratch.glob("profile_*")) + list(QC.glob("_profile_*")):
        if _owner_alive(p):
            continue
        if p.is_file():                       # a browser log: not a directory
            try:
                p.unlink()
            except OSError:
                pass
        else:
            _rmtree(str(p))
    left = list(QC.glob("_boot_dom.html*")) + [p for p in scratch.glob("*.html*")
                                                if not _owner_alive(p)]
    # Driver pages are written INTO the web folders, because a page can only be
    # opened from the server that serves it. Each caller deletes its own, but a
    # run that is killed or crashes does not - and the leftovers then sit in a
    # source directory looking like source. Found 2026-08-20: five of them in
    # nong/main_python_set_nong/web, and nothing in promote.py's skip rules
    # would have stopped them travelling into the real tree.
    for web in (webs if webs is not None else
                (CODE / "main_python" / "web",
                 CODE / "nong" / "main_python_set_nong" / "web")):
        for pat in ("_qcdriver_*.html", "_qcraw_*.html", "_qcmod_*.html", "_qctalk_*.html"):
            left += [p for p in Path(web).glob(pat) if not _owner_alive(p)]
    for p in left:
        try:
            p.unlink()
        except OSError:
            pass


def marks(fake_serial):
    """The markers the page sent, in order (see qcMark in PRELUDE)."""
    return [m for m in fake_serial.qc_marks]


def mark_value(marks, tag):
    """The text after `tag=` in the first such mark, or None (A60-1: was 8 copies)."""
    for m in marks:
        if m.startswith(tag + "="):
            return m[len(tag) + 1:]
    return None


def mark_kv(marks, head):
    """The last `head k=v k=v` mark, as a dict."""
    got = [m for m in marks if m.startswith(head + " ")]
    if not got:
        return {}
    return dict(kv.split("=", 1)
                for kv in got[-1][len(head) + 1:].split(" ") if "=" in kv)
