#!/usr/bin/env python3
"""Always-on MICE hub: starts it, brings it back, keeps the disk from filling (config/supervisor.json).

    python supervisor.py                 run the hub and keep it running (Ctrl+C or `--stop` ends both)
    python supervisor.py --open-page     ...and open the hub page once, when it first answers
    python supervisor.py --stop          ask the running supervisor (and its hub) to stop
    python supervisor.py --status        print the status file

User 2026-12-01: the venue PC is never switched off and the first real test is a
soak on an MSI Cubi NUC. A hub that dies at 3 am, hangs, grows in memory or fills the
disk with logs must not need a person. What it does, each a class below:

  * Supervisor   start, watch, restart (growing wait, reset after a stable run), one planned
                 restart a day, stop on request. One supervisor per PC (a port is the lock).
  * HealthProbe  asks the hub's version page; N misses in a row after the start grace = hung.
  * ProcessTree  memory of the hub and its helpers; over the limit for several checks = restart.
  * RotatingLog  the hub's output, capped by size, N files kept.
  * DiskGuard    free space; below the minimum it removes old logs/temp only (config "prune").

Standard library only: it runs before any package is installed. The hub is started with
--no-browser, so a restart never pops a window; --open-page opens it once.
"""
import argparse
import ctypes
import fnmatch
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONFIG = ROOT / "config" / "supervisor.json"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

DEFAULTS = {
    "hubPort": 8642, "healthUrl": "http://127.0.0.1:{port}/api/version", "healthEverySeconds": 30,
    "healthFailsToRestart": 4, "startGraceSeconds": 120, "backoffStartSeconds": 2,
    "backoffMaxSeconds": 60, "stableSeconds": 600, "maxMemoryMB": 4096, "memoryChecksToRestart": 3,
    "maxMemoryShare": 0,
    "dailyRestartAt": "04:30", "logFolder": ".local/logs", "logMaxMB": 5, "logKeep": 8,
    "minFreeGB": 3, "pruneEveryMinutes": 30, "prune": [], "statusFile": ".local/logs/supervisor_status.json",
    "lockPort": 0,
}


def load_config(path=CONFIG):
    """config/supervisor.json (// comments allowed) over the defaults; a broken file = defaults."""
    cfg = dict(DEFAULTS)
    try:
        text = re.sub(r"(?m)^\s*//.*$", "", Path(path).read_text(encoding="utf-8"))
        cfg.update(json.loads(text))
    except (OSError, ValueError):
        pass
    return cfg


def total_ram_mb():
    """This PC's memory in MB, 0 when it cannot be read."""
    try:
        if os.name == "nt":
            class STATUS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("total", "avail", "tpage", "apage", "tvirt", "avirt", "ext")]
            s = STATUS()
            s.dwLength = ctypes.sizeof(STATUS)
            return s.total / 1048576.0 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)) else 0
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1048576.0
    except (OSError, ValueError, AttributeError):
        return 0


def memory_limit_mb(cfg, ram_mb):
    """The restart limit: maxMemoryMB, raised to maxMemoryShare of this PC's RAM. The hub's tree holds the voice,
    Ollama and friend apps: 8368 MB of normal work on a 16 GB NUC was killed at 4096 (2026-12-03). 0 = off."""
    floor = float(cfg["maxMemoryMB"])
    return max(floor, ram_mb * float(cfg.get("maxMemoryShare") or 0)) if floor else 0


def winget_dirs(env):
    """Where winget leaves ffmpeg: its Links folder, or only the package's own bin (portable, NUC 2026-12-03)."""
    if not env.get("LOCALAPPDATA"):
        return []
    base = Path(env["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    found = [base / "Links"] + sorted(base.glob("Packages/Gyan.FFmpeg*/*/bin"), reverse=True)
    return [d for d in found if d.is_dir()]


def tool_path(env):
    """env with winget's ffmpeg folders on PATH, which an already logged-in Windows does not have yet."""
    for d in winget_dirs(env):
        if str(d) not in env.get("PATH", ""):
            env["PATH"] = env.get("PATH", "") + os.pathsep + str(d)
    return env


class RotatingLog:
    """Append-only text log capped by size: hub.log, hub.log.1 ... hub.log.<keep-1>."""

    def __init__(self, path, max_bytes, keep):
        self.path, self.max_bytes, self.keep = Path(path), max(1, int(max_bytes)), max(1, int(keep))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._fh = None
        self._size = self.path.stat().st_size if self.path.exists() else 0

    def _open(self):
        if self._fh is None:
            self._fh = open(self.path, "ab")

    def _rotate(self):
        if self._fh:
            self._fh.close()
            self._fh = None
        for i in range(self.keep - 1, 0, -1):
            src = self.path.with_name("%s.%d" % (self.path.name, i - 1)) if i > 1 else self.path
            dst = self.path.with_name("%s.%d" % (self.path.name, i))
            if src.exists():
                if dst.exists():
                    dst.unlink()
                src.rename(dst)
        self._size = 0

    def write(self, data):
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
        with self._lock:
            if self._size + len(data) > self.max_bytes and self._size > 0:
                self._rotate()
            self._open()
            self._fh.write(data)
            self._fh.flush()
            self._size += len(data)

    def note(self, text):
        self.write("[supervisor %s] %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text))

    def close(self):
        with self._lock:
            if self._fh:
                self._fh.close()
                self._fh = None


class HealthProbe:
    def __init__(self, url, timeout=5):
        self.url, self.timeout = url, timeout

    def ok(self):
        try:
            with urllib.request.urlopen(self.url, timeout=self.timeout) as r:
                return 200 <= r.status < 500
        except Exception:                        # noqa: BLE001 - any failure is "not answering"
            return False


class ProcessTree:
    """Memory (MB) of a process and everything it started. Windows: toolhelp; Linux: /proc."""

    @staticmethod
    def children_map():
        out = {}
        if os.name == "nt":
            class ENTRY(ctypes.Structure):
                _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
                            ("th32ProcessID", ctypes.c_ulong), ("th32DefaultHeapID", ctypes.c_void_p),
                            ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
                            ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long),
                            ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_wchar * 260)]
            k32 = ctypes.windll.kernel32
            k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
            snap = k32.CreateToolhelp32Snapshot(0x2, 0)
            e = ENTRY()
            e.dwSize = ctypes.sizeof(ENTRY)
            ok = k32.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(e))
            while ok:
                out.setdefault(e.th32ParentProcessID, []).append(e.th32ProcessID)
                ok = k32.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(e))
            k32.CloseHandle(ctypes.c_void_p(snap))
            return out
        for d in Path("/proc").glob("[0-9]*"):
            try:
                stat = (d / "stat").read_text()
                ppid = int(stat.rsplit(")", 1)[1].split()[1])
                out.setdefault(ppid, []).append(int(d.name))
            except (OSError, ValueError, IndexError):
                pass
        return out

    @classmethod
    def pids(cls, root_pid):
        kids, seen, todo = cls.children_map(), [], [root_pid]
        while todo:
            p = todo.pop()
            if p not in seen:
                seen.append(p)
                todo.extend(kids.get(p, []))
        return seen

    @staticmethod
    def rss_mb(pid):
        """Working set of one process in MB, None when unknown or gone."""
        if os.name == "nt":
            class COUNTERS(ctypes.Structure):
                _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
            k32 = ctypes.windll.kernel32
            k32.OpenProcess.restype = ctypes.c_void_p
            h = k32.OpenProcess(0x1000 | 0x0010, False, pid)      # QUERY_LIMITED | VM_READ
            if not h:
                return None
            try:
                c = COUNTERS()
                c.cb = ctypes.sizeof(COUNTERS)
                ok = ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(h), ctypes.byref(c), c.cb)
                return c.WorkingSetSize / 1048576.0 if ok else None
            finally:
                k32.CloseHandle(ctypes.c_void_p(h))
        try:
            pages = int(Path("/proc/%d/statm" % pid).read_text().split()[1])
            return pages * os.sysconf("SC_PAGE_SIZE") / 1048576.0
        except (OSError, ValueError, IndexError):
            return None

    @classmethod
    def total_mb(cls, root_pid):
        return sum(m for m in (cls.rss_mb(p) for p in cls.pids(root_pid)) if m)

    @staticmethod
    def kill(pid):
        """The process and everything under it, now."""
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True,
                           creationflags=NO_WINDOW, timeout=30)
        else:
            for p in reversed(ProcessTree.pids(pid)):
                try:
                    os.kill(p, 9)
                except OSError:
                    pass


class DiskGuard:
    """Free space on the install drive, and removal of OLD files in the folders config names."""

    def __init__(self, root, rules, min_free_gb):
        self.root, self.rules, self.min_free_gb = Path(root), rules, float(min_free_gb)

    def free_gb(self):
        return shutil.disk_usage(str(self.root)).free / 1073741824.0

    def prune(self, force=False, now=None):
        """-> list of removed paths. Age rules always; with force (disk low) every matching file
        older than one hour goes, oldest first, until the drive is above the minimum."""
        now = now if now is not None else time.time()
        removed = []
        for rule in self.rules:
            base = (self.root / rule["folder"]).resolve()
            if self.root.resolve() not in base.parents or not base.is_dir():
                continue                                   # a rule can never reach outside the install
            cutoff = now - float(rule.get("olderThanDays", 14)) * 86400
            if force:
                cutoff = now - 3600
            files = sorted((p for p in base.rglob("*") if p.is_file() and fnmatch.fnmatch(p.name, rule.get("match", "*"))),
                           key=lambda p: p.stat().st_mtime)
            for p in files:
                if p.stat().st_mtime < cutoff:
                    try:
                        p.unlink()
                        removed.append(str(p))
                    except OSError:
                        pass
                if force and self.free_gb() >= self.min_free_gb:
                    break
        return removed


class Supervisor:
    """Runs one child (the hub) and keeps it running. Every clock and process call is injectable."""

    def __init__(self, cmd, cwd, cfg, root=ROOT, env=None, now=datetime.now, open_page=None, tick=1.0):
        self.cmd, self.cwd, self.cfg, self.root = list(cmd), str(cwd), cfg, Path(root)
        self.env = env
        self.now, self.open_page, self.tick = now, open_page, tick
        log_dir = self.root / cfg["logFolder"]
        self.log = RotatingLog(log_dir / "hub.log", float(cfg["logMaxMB"]) * 1048576, cfg["logKeep"])
        self.status_path = self.root / cfg["statusFile"]
        self.disk = DiskGuard(self.root, cfg["prune"], cfg["minFreeGB"])
        self.probe = HealthProbe(cfg["healthUrl"].format(port=cfg["hubPort"]))
        self.proc = None
        self.stop_flag = threading.Event()
        self.restarts = 0
        self.last_reason = ""
        self.started_at = 0.0
        self.backoff = float(cfg["backoffStartSeconds"])
        self.misses = 0
        self.mem_hits = 0
        self.last_health = None
        self.last_mem = 0.0
        self.last_prune = 0.0
        self.last_health_check = 0.0
        self.last_daily = ""
        self.page_opened = False
        self.state = "starting"

    # ---- child -------------------------------------------------------------------------
    def _pump(self, proc):
        for chunk in iter(lambda: proc.stdout.read(4096), b""):
            self.log.write(chunk)

    def start_child(self):
        self.proc = subprocess.Popen(self.cmd, cwd=self.cwd, env=self.env, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     creationflags=NO_WINDOW)
        threading.Thread(target=self._pump, args=(self.proc,), daemon=True).start()
        self.started_at = time.time()
        self.last_health_check = time.time() - float(self.cfg["healthEverySeconds"]) + 3   # first look after 3 s
        self.misses = self.mem_hits = 0
        self.last_health = None
        self.state = "running"
        self.log.note("hub started (pid %d)" % self.proc.pid)
        self.write_status()

    def stop_child(self, why):
        p = self.proc
        if not p:
            return
        self.log.note("stopping the hub: %s" % why)
        if p.poll() is None:
            asked = False
            try:                                           # ask politely first: it stops its helpers itself
                # a person's Stop ends every app; a restart of the hub leaves them be
                body = json.dumps({"all": self.stop_flag.is_set()}).encode()
                req = urllib.request.Request("http://127.0.0.1:%d/api/quit" % self.cfg["hubPort"], data=body,
                                             method="POST", headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=self.cfg.get("stopWaitSeconds", 90)).read()
                asked = True
            except Exception:                              # noqa: BLE001 - not answering: no point waiting for it
                pass
            if asked:
                try:
                    p.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    pass
        if p.poll() is None:
            ProcessTree.kill(p.pid)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        self.proc = None

    def restart(self, reason, wait=True):
        self.restarts += 1
        self.last_reason = reason
        self.state = "restarting"
        self.log.note("restart #%d: %s" % (self.restarts, reason))
        up = time.time() - self.started_at if self.started_at else 0
        self.stop_child(reason)
        if up >= float(self.cfg["stableSeconds"]):
            self.backoff = float(self.cfg["backoffStartSeconds"])
        if wait and not self.stop_flag.is_set():
            self.stop_flag.wait(self.backoff)
            self.backoff = min(self.backoff * 2, float(self.cfg["backoffMaxSeconds"]))
        if not self.stop_flag.is_set():
            self.start_child()

    # ---- one pass of watching -------------------------------------------------------------
    def check(self):
        """One look at the hub. Returns the reason it was restarted, or ''."""
        cfg, p = self.cfg, self.proc
        if p is None:
            if self.state == "watching another hub" and time.time() - self.last_health_check >= float(cfg["healthEverySeconds"]):
                self.last_health_check = time.time()
                self.last_health = self.probe.ok()
                self.misses = 0 if self.last_health else self.misses + 1
                if self.misses >= int(cfg["healthFailsToRestart"]):
                    self.log.note("the other hub is gone: starting our own")
                    self.start_child()
                    return "taken-over"
            return ""
        code = p.poll()
        if code is not None:
            if code == 0 and self.probe.ok():
                # the hub we started found another hub already on this port and left (exit 0): do not fight it in a
                # restart loop (found 2026-12-01 on the user's PC); watch, and start our own when that one is gone
                self.log.note("another hub already answers on port %s: watching it instead" % self.cfg["hubPort"])
                self.proc = None
                self.state = "watching another hub"
                self.misses = 0
                return "adopted"
            self.restart("the hub stopped by itself (exit code %s)" % code)
            return "exited"
        age = time.time() - self.started_at
        every = float(cfg["healthEverySeconds"])
        if time.time() - self.last_health_check >= every:
            self.last_health_check = time.time()
            ok = self.probe.ok()
            self.last_health = ok
            if ok:
                self.misses = 0
                if self.open_page and not self.page_opened:
                    self.page_opened = True
                    self.open_page("http://127.0.0.1:%d%s" % (cfg["hubPort"], cfg.get("pagePath") or "/admin"))
            elif age >= float(cfg["startGraceSeconds"]):
                self.misses += 1
                if self.misses >= int(cfg["healthFailsToRestart"]):
                    self.restart("the hub stopped answering (%d checks in a row)" % self.misses)
                    return "hung"
            if cfg["maxMemoryMB"]:
                self.last_mem = ProcessTree.total_mb(p.pid)
                limit = memory_limit_mb(cfg, total_ram_mb())
                self.mem_hits = self.mem_hits + 1 if self.last_mem > limit else 0
                if self.mem_hits >= int(cfg["memoryChecksToRestart"]):
                    self.restart("memory %.0f MB is over the %.0f MB limit" % (self.last_mem, limit))
                    return "memory"
        at = cfg.get("dailyRestartAt")
        if at and age > 600:
            now = self.now()
            today = now.strftime("%Y-%m-%d")
            if self.last_daily != today and now.strftime("%H:%M") >= at:
                self.last_daily = today
                self.restart("planned daily restart (%s)" % at, wait=False)
                return "daily"
        if time.time() - self.last_prune >= float(cfg["pruneEveryMinutes"]) * 60:
            self.last_prune = time.time()
            low = self.disk.free_gb() < self.disk.min_free_gb
            gone = self.disk.prune(force=low)
            if gone:
                self.log.note("removed %d old file(s)%s" % (len(gone), " (disk was low)" if low else ""))
        return ""

    # ---- status + loop --------------------------------------------------------------------
    def write_status(self):
        try:
            self.status_path.parent.mkdir(parents=True, exist_ok=True)
            data = {"state": self.state, "pid": self.proc.pid if self.proc else 0, "restarts": self.restarts,
                    "lastRestartReason": self.last_reason, "startedAt": datetime.fromtimestamp(self.started_at).isoformat(timespec="seconds") if self.started_at else "",
                    "hubAnswering": self.last_health, "memoryMB": round(self.last_mem), "freeGB": round(self.disk.free_gb(), 1),
                    "updated": datetime.now().isoformat(timespec="seconds")}
            tmp = self.status_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
            os.replace(str(tmp), str(self.status_path))
        except OSError:
            pass

    def run(self, ai_jobs=None):
        self.start_child()
        if ai_jobs is not None:
            threading.Thread(target=ai_jobs.run, args=(self.stop_flag,), daemon=True).start()
        try:
            while not self.stop_flag.is_set():
                self.check()
                self.write_status()
                self.stop_flag.wait(self.tick)
        finally:
            self.state = "stopped"
            self.stop_child("supervisor stopped")
            self.write_status()
            self.log.close()


def console_python(exe=None):
    """python.exe even when the supervisor itself runs under pythonw.exe (no window, no stdout): the hub it starts
    needs real standard streams, and the supervisor already hides its window with CREATE_NO_WINDOW."""
    exe = Path(exe or sys.executable)
    if exe.name.lower() == "pythonw.exe" and exe.with_name("python.exe").exists():
        return str(exe.with_name("python.exe"))
    return str(exe)


def lock_socket(port):
    """One supervisor per PC: the first to bind the port owns it. None when it is taken."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):          # Windows: a second bind must fail, not share
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(("127.0.0.1", port))
        s.listen(5)
        return s
    except OSError:
        s.close()
        return None


def serve_commands(lock, sup):
    """The lock port also takes one word: STOP ends the supervisor (what --stop sends)."""
    def loop():
        while not sup.stop_flag.is_set():
            try:
                conn, _ = lock.accept()
            except OSError:
                return
            with conn:
                try:
                    if conn.recv(16).strip() == b"STOP":
                        sup.stop_flag.set()
                except OSError:
                    pass
    threading.Thread(target=loop, daemon=True).start()


def wait_for_hub(port, seconds=120):
    """Wait until the hub answers, so the page a person sees is not "cannot be reached"."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/api/version" % port, timeout=3):
                return
        except OSError:
            time.sleep(2)


def main(argv=None, open_page=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--open-page", action="store_true", help="open the hub page once it answers")
    ap.add_argument("--page-path", default="/admin", help="which hub page --open-page opens (a booth PC uses /guest/)")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--port", type=int, default=0, help="a hub on another port than config/supervisor.json says (tests)")
    ap.add_argument("--child", nargs=argparse.REMAINDER, help="run this command instead of the hub (tests)")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    cfg["pagePath"] = a.page_path
    if a.port:
        cfg["hubPort"] = a.port
        cfg["lockPort"] = 0                                   # derived from the hub port again
    root = Path(a.root)
    lock_port = int(cfg["lockPort"] or (int(cfg["hubPort"]) - 2))
    if a.status:
        try:
            print((root / cfg["statusFile"]).read_text(encoding="utf-8"))
            return 0
        except OSError:
            print("no status yet: the supervisor has not run on this PC")
            return 1
    if a.stop:
        try:
            with socket.create_connection(("127.0.0.1", lock_port), timeout=3) as c:
                c.sendall(b"STOP")
            print("asked the supervisor to stop")
            return 0
        except OSError:
            print("no supervisor is running")
            return 1
    lock = lock_socket(lock_port)
    if lock is None:
        print("the hub is already kept running by another supervisor on this PC")
        if a.open_page:
            opener = open_page
            if opener is None:
                import webbrowser
                opener = webbrowser.open
                wait_for_hub(cfg["hubPort"])             # signing in just after power-on: the hub may still be starting
            opener("http://127.0.0.1:%d%s" % (cfg["hubPort"], a.page_path))
        return 0
    env = tool_path(dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MICE_NO_BROWSER="1"))
    cmd = a.child or [console_python(), "-u", str(HERE / "main.py"), "--no-browser", "--port", str(cfg["hubPort"])]
    opener = None
    if a.open_page:
        if open_page is not None:
            opener = open_page
        else:
            import webbrowser
            opener = webbrowser.open
    sup = Supervisor(cmd, HERE, cfg, root=root, env=env, open_page=opener)
    serve_commands(lock, sup)
    from ai_jobs import AiJobs

    jobs = None if a.child else AiJobs(sup.log.note)
    if jobs is not None:
        env["MICE_AI_JOBS_MANAGED"] = "1"
    try:
        sup.run(jobs)
    except KeyboardInterrupt:
        sup.stop_flag.set()
    return 0


if __name__ == "__main__":
    sys.exit(main())
