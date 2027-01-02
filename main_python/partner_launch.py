"""Start an outside program (a partner) on this PC, hidden, and find where it is.

Asked 2026-09-16: *make Reconize open the app when click Open Reconize ...
run only main not dummy*, and: *reconize can change everytime because it the
outsource app ... we need to check and auto route everytime*. So:

* HOW to start it is read from THEIR start file (`start` in partners.json)
  on every press. Our `launch` list is only the fallback when that file
  cannot be read, so a new port or command on their side needs no edit here;
* WHERE it answers is read from what each part prints (uvicorn and vite both
  print their URL) and remembered in the temp folder. `live()` hands those
  addresses to the hub and the watcher, over the ones written in our config;
* a folder whose path holds a `refuseFolders` word (Dummy) is refused;
* a part still loading is never started twice (a face model takes ~15 s);
* logs go to the temp folder, never their folder - they update with
  `git checkout --detach` and a stray file there blocks it.
Measured 2026-09-16: vite answers on localhost (::1) only, so checks use the
URL exactly as printed - 127.0.0.1:5173 never answers.
"""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import children

_lock = threading.Lock()
_procs = {}          # (partner id, command) -> Popen
_attempts = {}       # partner id -> {Open attempt: expiry}, in expiry order (active tries)
_halted = {}         # partner id -> {Open attempt: expiry}, in expiry order (stopped tries)
_stops = {}          # partner id -> (Stop generation, active sweeps)
ATTEMPT_TTL = 180    # the browser polls for up to 120 s, plus time for requests already sent
ATTEMPT_LIMIT = 1024
# This hub's own address, for `env` values written as "{hub}". main.py sets
# the real port once it knows it (the hub may not be on 8642).
_hub_url = ["http://127.0.0.1:8642"]
TMP = Path(tempfile.gettempdir())
# The installer's own Node (.local/node) is on no PATH after a restart, so a
# friend's `npm` / `node` was "not recognized" (NUC 2026-12-03).
_LOCAL = Path(__file__).resolve().parents[1] / ".local"
TOOL_DIRS = [_LOCAL / "node", _LOCAL / "node" / "bin"]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
URL = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?::\d+)?")
# start "title" cmd /k "cd backend && python -m uvicorn ..."
BAT_LINE = re.compile(r'^\s*start\s+"[^"]*"\s+cmd\s+/[kc]\s+"(.+)"\s*$', re.I)


LOOPBACK_WAIT = 0.15
SILENT_S = 1.0             # one page asks about the same silent port several times over
_silent = {}               # (host, port) -> when it was last found silent
_asking = {}               # (host, port) -> its lock: ten screens asking at once cost one probe


def listening(url):
    """Is anything listening there? Only ever says no for an address on THIS PC.

    Windows does not refuse a closed port on this PC, it stays silent, so every
    partner that was not running cost the whole HTTP timeout, several times
    over: /api/partners took 4 s and the status on every friend app's page 5 s
    (measured 2026-12-03). An open port here answers the kernel in under 1 ms
    however busy the program is, so a short connect is enough to say no."""
    try:
        u = urlsplit(url)
        host, port = (u.hostname or "").lower(), u.port or (443 if u.scheme == "https" else 80)
    except ValueError:
        return True
    if host not in ("localhost", "127.0.0.1", "::1"):
        return True
    with _asking.setdefault((host, port), threading.Lock()):
        if time.monotonic() - _silent.get((host, port), -1e9) < SILENT_S:
            return False
        for ip in ("::1", "127.0.0.1") if host == "localhost" else (host,):
            try:
                with socket.create_connection((ip, port), timeout=LOOPBACK_WAIT):
                    return True
            except OSError:
                continue
        _silent[(host, port)] = time.monotonic()
        return False


def answers(url, timeout=1.0, below=500, json_only=False):
    """Somebody is listening: any status under `below` (300 = really healthy)."""
    if not url or not listening(url):
        return False
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            if json_only and "json" not in (r.headers.get("Content-Type") or ""):
                return False
            return r.status < below
    except urllib.error.HTTPError as e:
        return e.code < below
    except Exception:                                        # noqa: BLE001
        return False


def set_hub_port(port):
    _hub_url[0] = "http://127.0.0.1:%d" % int(port)


def child_env(entry):
    """The environment a partner is started with, or None for "unchanged".

    Our installer's Node goes first on PATH when this install has one.

    `env` in partners.json (2026-12-01): switches the partner has but keeps off
    until told, so the hub turns on its side of the link (Reconize: hub
    cameras, GPU queue) without anyone editing THEIR files or .env. "{hub}" is
    this hub's address. A variable already set in the real environment wins, so
    one switch in Windows still turns a feature off."""
    want = entry.get("env") or {}
    want = want if isinstance(want, dict) else {}
    node = "node.exe" if sys.platform == "win32" else "node"
    tools = [str(d) for d in TOOL_DIRS if (d / node).is_file()]
    if not want and not tools:
        return None
    env = dict(os.environ)
    if tools:
        env["PATH"] = os.pathsep.join(tools + [env.get("PATH", "")])
    for key, value in want.items():
        if not key.startswith("_") and key not in os.environ:
            env[key] = str(value).replace("{hub}", _hub_url[0])
    # Auto-enable Face OpenVINO (Intel NPU / iGPU) when this PC has a passing verdict saved by face_ov_autotest / face_ov_bench.
    if "MICE_FACE_OV" not in os.environ and "MICE_HUB_URL" in want:
        state = Path(__file__).resolve().parents[1] / ".local" / "face" / "face_openvino.json"
        if state.is_file():
            try:
                if json.loads(state.read_text(encoding="utf-8")).get("use"):
                    env["MICE_FACE_OV"] = str(Path(__file__).resolve().parents[1] / "apps" / "faces")
            except (OSError, ValueError):
                pass
    return env


def refused(folder, words):
    low = str(folder).replace("\\", "/").lower()
    return next((w for w in words or [] if str(w).lower() in low), "")


def parts_of(entry):
    """[(cwd, command-line)] read from their start file, else our launch list."""
    folder = Path(entry.get("folder") or "")
    bat = folder / (entry.get("start") or "")
    out = []
    if entry.get("start") and bat.is_file():
        for line in bat.read_text(encoding="utf-8", errors="replace").splitlines():
            m = BAT_LINE.match(line)
            if not m:
                continue                     # echo, timeout, start chrome ...
            steps = [s.strip() for s in m.group(1).split("&&")]
            cwd = ""
            if steps and steps[0].lower().startswith("cd "):
                cwd = steps.pop(0)[3:].strip().strip('"')
            if steps:
                out.append((cwd, " && ".join(steps)))
    source = "their " + bat.name
    if not out:
        out = [(p.get("cwd") or "", " ".join(p.get("run") or []))
               for p in entry.get("launch") or []]
        source = "config/partners.json"
    # PHONES TOO (user 2026-09-17: the QR links on a phone did not open).
    # `addArgs` maps a piece of a command to flags added after it, so their
    # dev server listens on the network without editing their files.
    extra = entry.get("addArgs") or {}
    out = [(cwd, cmd + "".join(" " + flags for piece, flags in extra.items()
                               if piece in cmd and flags not in cmd))
           for cwd, cmd in out]
    return out, source


def _memo_path(pid):
    return TMP / ("mice_partner_%s.json" % pid)


def _memo(pid):
    try:
        return json.loads(_memo_path(pid).read_text(encoding="utf-8"))
    except Exception:                                        # noqa: BLE001
        return {}


def _printed_url(log):
    try:
        text = ANSI.sub("", log.read_text(encoding="utf-8", errors="replace"))
    except Exception:                                        # noqa: BLE001
        return ""
    m = URL.search(text)
    return m.group(0).replace("0.0.0.0", "127.0.0.1") if m else ""


def live(pid, entry):
    """The entry with `open`/`api` replaced by where it really answered last.

    The configured api wins while it answers. Their page (Vite) PROXIES
    /api to the backend, so it answers health with JSON too, and being started
    last it became the api: /api/look 2.2 s instead of 0.1 s, empty bodies and
    no live feed through the proxy (PC, 2026-10-19). So a printed address on
    the page's own port is the page, and another one is the api only when the
    configured one is silent (their port moved)."""
    got = dict(entry)
    urls = _memo(pid).get("urls") or {}
    if not urls:
        return got
    health = entry.get("health") or "/api/health"
    api = str(entry.get("api") or "").rstrip("/")
    api_ok = bool(api) and answers(api + health, 0.5, 300, True)
    page_port = urlsplit(str(entry.get("open") or "")).port
    if page_port == urlsplit(api).port:
        page_port = -1                       # one server for both (All-Jao)
    for url in urls.values():
        url = url.rstrip("/")
        # Vite answers ANY path with its page (200, html), so only JSON on the
        # health path means API - measured 2026-09-16.
        if urlsplit(url).port != page_port and answers(url + health, 0.5, 300, True):
            if not api_ok:
                got["api"] = url
        elif answers(url, 0.5):             # a part that stopped is nobody's page
            got["open"] = url
    return got


def resume(pid, entry):
    """Start again a part a hub started and that died with that hub.

    Their page is the hub's child, so a hub restart took it down while their
    backend (started by their own .bat) kept running: the app half up, no
    page (PC, 2026-10-19). Only when some part still answers - a closed app
    stays closed - and only parts a hub started. -> start()'s answer or None."""
    observed_stop = _stops.get(pid, (0, 0))
    memo = _memo(pid)
    ours = set(memo.get("started") or [])
    parts, _source = parts_of(entry)
    if not ours or not parts:
        return None
    urls = memo.get("urls") or {}
    hints = [p.get("check") or "" for p in entry.get("launch") or []]
    alive = {cmd: answers(urls.get(cmd) or (hints[i] if i < len(hints) else ""))
             for i, (_cwd, cmd) in enumerate(parts)}
    if not any(alive.values()) or all(alive.get(c, True) for c in ours):
        return None
    return start(pid, entry, observed_stop=observed_stop)


PRIORITY = {"belowNormal": (0x00004000, 10), "idle": (0x00000040, 19), "normal": (0, 0)}   # Windows class, nice


def with_priority(name, flags, cmd):
    """(creationflags, command line) for the partner's `priority` (config/partners.json).
    Windows children (cmd /c, uvicorn, node) inherit the class; elsewhere `nice`."""
    win, nice = PRIORITY.get(name or "normal", (0, 0))
    if sys.platform == "win32":
        return flags | win, cmd
    return flags, ("nice -n %d %s" % (nice, cmd)) if nice else cmd


def _prune_attempts(bucket, now):
    """Drop expired attempt IDs from one app's expiry-ordered dict. Call with _lock held."""
    while bucket and next(iter(bucket.values())) <= now:
        del bucket[next(iter(bucket))]


def _record_attempt(store, pid, attempt, expiry):
    """Keep up to ATTEMPT_LIMIT IDs per app, dropping the oldest on overflow. Call with _lock held."""
    bucket = store.setdefault(pid, {})
    if attempt not in bucket:
        while len(bucket) >= ATTEMPT_LIMIT:
            del bucket[next(iter(bucket))]
        bucket[attempt] = expiry


@contextmanager
def stopping(pids):
    """Keep launches out from the first sweep until stopped records are cleaned up."""
    with _lock:
        now = time.monotonic()
        for pid in pids:
            generation, active = _stops.get(pid, (0, 0))
            _stops[pid] = generation + 1, active + 1
            pending = _attempts.pop(pid, None)
            if pending:
                _prune_attempts(pending, now)
                halted = _halted.get(pid) or {}
                _prune_attempts(halted, now)
                merged = sorted(list(halted.items()) + list(pending.items()), key=lambda item: item[1])
                if len(merged) > ATTEMPT_LIMIT:
                    merged = merged[-ATTEMPT_LIMIT:]
                if merged:
                    _halted[pid] = dict(merged)
                else:
                    _halted.pop(pid, None)
    try:
        yield
    finally:
        try:
            _forget_stopped(pids)
        finally:
            with _lock:
                for pid in pids:
                    generation, active = _stops[pid]
                    _stops[pid] = generation, active - 1


def _forget_stopped(pids):
    """Drop the record of parts a person stopped on purpose (Stop MICE list).

    A killed part left here made the next Open fail at once with "stopped on
    its own" (user 2026-12-28, measured 2026-12-29: Photobooth APOE).
    A part that is still alive (the stop failed or is slow) keeps its record,
    so the next Open waits for it instead of starting a second copy.
    """
    with _lock:
        mine = [(k, p) for k, p in _procs.items() if k[0] in pids]
    for key, proc in mine:
        if proc.poll() is None:
            try:
                proc.wait(timeout=2)        # a killed tree takes a moment to end
            except subprocess.TimeoutExpired:
                continue
        with _lock:
            if _procs.get(key) is proc:
                _procs.pop(key, None)


def start(pid, entry, attempt="", *, observed_stop=None):
    """Start whatever part is silent. Returns {ok, up, starting, ready, open, ...}.

    attempt: the page's Open attempt (`try`); one the Stop list ended starts nothing.
    """
    name = entry.get("name") or pid
    halted = {"ok": False, "up": [], "error": "%s was stopped from the Stop list." % name}
    stop = _stops.get(pid, (0, 0)) if observed_stop is None else observed_stop
    with _lock:
        stopped = bool(stop[1] or _stops.get(pid, (0, 0)) != stop)
        if attempt:
            if len(attempt) > 128:
                return {"ok": False, "error": "Invalid app launch attempt."}
            now = time.monotonic()
            for store in (_attempts, _halted):
                bucket = store.get(pid)
                if bucket:
                    _prune_attempts(bucket, now)
                    if not bucket:
                        del store[pid]
            if attempt in _halted.get(pid, ()):
                stopped = True
            elif stopped:
                _record_attempt(_halted, pid, attempt, now + ATTEMPT_TTL)
            else:
                _record_attempt(_attempts, pid, attempt, now + ATTEMPT_TTL)
        if stopped:
            return halted
    folder = Path(entry.get("folder") or "")
    bad = refused(folder, entry.get("refuseFolders"))
    if bad:
        return {"ok": False, "error": "%s points at a %s copy - only the main "
                "one may be started. Fix folder in config/partners.json." % (name, bad)}
    if not folder.is_dir():
        # Words on the surface, the path behind the technical switch (A41-2).
        return {"ok": False, "error": "%s is not installed on this PC." % name,
                "detail": "folder %s not found (config/partners.json)" % folder}
    parts, source = parts_of(entry)
    if not parts:
        return {"ok": False, "error": "no way to start %s: %s has no start "
                "lines and config/partners.json has no launch list" % (name, entry.get("start"))}

    hints = [p.get("check") or "" for p in entry.get("launch") or []]
    up, starting, logs = [], [], []
    with _lock:
        if _stops.get(pid, (0, 0)) != stop:
            return halted
        memo = _memo(pid)
        urls = memo.get("urls") or {}
        for i, (cwd, cmd) in enumerate(parts):
            label = cwd or "part %d" % (i + 1)
            log = TMP / ("mice_%s_%d.log" % (pid, i))
            key = (pid, cmd)
            proc = _procs.get(key)
            if proc is not None:
                found = _printed_url(log)
                if found:
                    urls[cmd] = found
            check = urls.get(cmd) or (hints[i] if i < len(hints) else "")
            if answers(check):
                up.append(label)
                continue
            if proc is not None and proc.poll() is None:
                starting.append(label)       # still loading - do not start twice
                continue
            if proc is not None:
                _procs.pop(key, None)
                return {"ok": False, "up": up, "log": str(log),
                        "error": "the %s part of %s stopped on its own (exit %s) "
                                 "- see the log" % (label, name, proc.returncode)}
            flags = 0
            if sys.platform == "win32":
                flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
            flags, line = with_priority(entry.get("priority"), flags, cmd)
            try:
                with open(log, "wb") as out:
                    _procs[key] = subprocess.Popen(
                        "cmd /c " + line if sys.platform == "win32" else line,
                        shell=sys.platform != "win32", cwd=str(folder / cwd),
                        stdout=out, stderr=subprocess.STDOUT,
                        stdin=subprocess.DEVNULL, creationflags=flags,
                        env=child_env(entry), **children.session_flags())
                children.CHILDREN.adopt("%s %s" % (pid, label), _procs[key])
            except Exception as e:                           # noqa: BLE001
                return {"ok": False, "up": up,
                        "error": "could not start the %s part of %s (%s)" % (label, name, e)}
            starting.append(label)
            logs.append(str(log))
            # What THIS hub started, so a later hub can bring it back (resume).
            memo["started"] = sorted(set(memo.get("started") or []) | {cmd})
        memo["urls"] = urls
        try:
            _memo_path(pid).write_text(json.dumps(memo), encoding="utf-8")
        except Exception:                                    # noqa: BLE001
            pass
    ready = not starting
    return {"ok": True, "up": up, "starting": starting, "log": logs,
            "ready": ready, "from": source,
            "open": live(pid, entry).get("open") if ready else ""}
