"""Start the local AI (Ollama) when something needs it, not at Windows login.

Asked 2026-11-20: "why does it have to be started by hand after a reboot? open
it when it is used - like when you test". So a provider in
config/voice_providers.json may carry `"autoStart": {"command": [...],
"ready": <url that answers when it is up>, "waitSeconds": 40}`; the first call
that needs it (the Load-the-AI button, a question, a test) finds it down,
starts it hidden, waits until it answers, and carries on. Nothing is
registered with Windows and nothing stays installed: close the hub's helper
and, if you want, end the Ollama process, and it comes back next time it is used.

The command is DATA (the repo's own tools/ollama_serve.py, so KV cache and
the models folder come from config/local_ai.json, one source). One start at a
time; after a failed start it does not retry for COOLDOWN seconds so a broken
install cannot freeze every answer for 40 s.
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COOLDOWN = 60
SHORT = 0.3                                  # probe timeout when we only re-check
_lock = threading.Lock()
_failed_at = {}


def is_up(url, timeout=1.5):
    try:
        with urllib.request.urlopen(url, timeout=timeout):
            return True
    except Exception:                      # noqa: BLE001 - down, refused, slow: all "not up"
        return False


def _python():
    # The hub exe is not a Python; fall back to the one on PATH.
    return "python" if getattr(sys, "frozen", False) else sys.executable


def wake(prov):
    """(up, why). Cheap when it is already up (one tiny GET) or has no autoStart."""
    cfg = prov.get("autoStart")
    if not cfg:
        return True, ""
    url = cfg["ready"]
    cooling = time.time() - _failed_at.get(url, 0) < COOLDOWN
    # Windows does not refuse a closed local port at once: the probe waits out its
    # whole timeout (measured 2026-11-21: 1.5 s for 127.0.0.1, 3.0 s for localhost).
    # So while we are in the cooldown after a failed start, and for the re-check
    # inside the lock, probe briefly: a server that is up answers in milliseconds.
    if is_up(url, SHORT if cooling else 1.5):
        return True, ""
    if cooling:
        return False, "the local AI did not start a minute ago; press Load the AI to try again"
    with _lock:
        if is_up(url, SHORT):
            return True, ""
        cmd = [_python() if c == "{python}" else c for c in cfg["command"]]
        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NO_WINDOW  # hidden console, not detached: its children (ollama) inherit it
        try:
            subprocess.Popen(cmd, cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, creationflags=flags)
        except OSError as e:
            _failed_at[url] = time.time()
            return False, "could not start the local AI (%s)" % e
        end = time.time() + float(cfg.get("waitSeconds", 40))
        while time.time() < end:
            if is_up(url):
                return True, ""
            time.sleep(0.5)
        _failed_at[url] = time.time()
        return False, "the local AI did not answer within %d s" % int(cfg.get("waitSeconds", 40))


def warm(prov, job=None):
    """Load the model into memory now, so the first visitor does not wait for it.

    Measured on the PC 2026-11-21 (docs/experiments/experiment-records.md): the
    first question after Ollama had no model loaded took 45 s, every later one
    0.18 s. An empty /api/generate loads the model; how long it then stays is
    the server's OLLAMA_KEEP_ALIVE (config/local_ai.json keepAlive). Returns
    (loaded, why). Never starts the server: use wake() first when that is wanted.
    """
    import json
    root = prov["base"].rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3]
    try:
        model = (job or {}).get("model") or ""
        if not model:
            with urllib.request.urlopen(root + "/api/tags", timeout=3) as r:
                tags = json.loads(r.read().decode("utf-8")).get("models") or []
            model = (tags[0] if tags else {}).get("name") or ""
        if not model:
            return False, "no model is installed there yet"
        req = urllib.request.Request(root + "/api/generate", json.dumps({"model": model}).encode(),
                                    {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120):
            pass
        return True, ""
    except Exception as e:                          # noqa: BLE001 - warm-up is best effort
        return False, "%s" % e


def _slot_file():
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) / "mice" / "localai_slots.json") if base else (Path.home() / ".local" / "mice_localai_slots.json")


def free_memory_gb():
    """Return available system RAM in GB, or None if unavailable."""
    if os.name == "nt":
        class _Mem(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        stat = _Mem()
        stat.dwLength = ctypes.sizeof(stat)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return stat.ullAvailPhys / (1024 ** 3)
        return None
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / (1024 ** 2)
    except (OSError, ValueError, IndexError):
        pass
    return None


def _pid_alive(pid):
    try:
        pid = int(pid)
        if pid <= 0:
            return False
        if os.name == "nt":
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not h:
                return False
            ctypes.windll.kernel32.CloseHandle(h)
            return True
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _read_slots(path, now):
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            return []
    except (OSError, ValueError):
        return []
    return [s for s in items if isinstance(s, dict) and now - float(s.get("at", 0)) < 600 and _pid_alive(s.get("pid"))]


def _write_slots(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(items), encoding="utf-8")
    os.replace(tmp, path)


@contextmanager
def slot(caller="voice", max_parallel=2, min_free_gb=2.0, timeout=30.0, slot_path=None):
    """Coordinate concurrent local AI requests across apps when memory allows."""
    path = Path(slot_path) if slot_path else _slot_file()
    token = uuid.uuid4().hex
    deadline = time.monotonic() + float(timeout)
    acquired = False
    try:
        while True:
            now = time.time()
            with _lock:
                active = _read_slots(path, now)
                avail = free_memory_gb()
                mem_ok = avail is None or avail >= float(min_free_gb)
                can_enter = len(active) == 0 or (len(active) < int(max_parallel) and mem_ok)
                if can_enter or time.monotonic() >= deadline:
                    active.append({"id": token, "pid": os.getpid(), "caller": caller, "at": now})
                    _write_slots(path, active)
                    acquired = True
                    break
            time.sleep(0.2)
        yield
    finally:
        if acquired:
            with _lock:
                remaining = [s for s in _read_slots(path, time.time()) if s.get("id") != token]
                _write_slots(path, remaining)
