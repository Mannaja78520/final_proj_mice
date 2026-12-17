"""Every program the hub starts, and the one place that stops them all.

User 2026-11-22: start and stop must also work on another PC. Before this the
voice helper (detached on purpose), the face watcher and the friends' parts
kept running after the hub window was closed: the next start on that PC hit a
busy port, or two copies fought for the GPU, and the only cure was Task
Manager. Now each start is recorded here and one call ends them all, with
their own children (a Windows `cmd /c` or a `sh -c` hides the real server one
level down, so killing only the handle left it running).

* Windows: each child gets its own job object, so a server its start script
  left running after exiting (Photobooth, 2026-12-10) is still ours to end;
  `taskkill /T /F` is the fallback. POSIX: the child is started in its own
  session (`session_flags()`), so the whole group gets the signal.
* `config/children.json` `stopWithHub` (default true) keeps them alive on
  purpose for a hub that is only being restarted.
"""
import os
import signal
import subprocess
import threading
import time

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def session_flags():
    """Popen kwargs that put a child in its own process group, per platform."""
    if os.name == "nt":
        return {}                       # callers pass their own creationflags
    return {"start_new_session": True}


def _kernel32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                            wintypes.DWORD, ctypes.c_void_p]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    return k


def job_for(proc):
    """A Windows job holding proc and all it starts from now on; None elsewhere."""
    if os.name != "nt":
        return None
    try:
        k = _kernel32()
        job = k.CreateJobObjectW(None, None)
        if job and not k.AssignProcessToJobObject(job, int(proc._handle)):
            k.CloseHandle(job)
            job = None
        return job or None
    except (OSError, AttributeError, ValueError):
        return None


def close_job(job):
    """Release a Windows job handle if present."""
    if job and os.name == "nt":
        try:
            _kernel32().CloseHandle(job)
        except (OSError, AttributeError, ValueError):
            pass


def alive(proc, job=None):
    """Is proc, or anything it started, still running?"""
    if proc.poll() is None:
        return True
    if job:
        import ctypes
        from ctypes import wintypes

        class Accounting(ctypes.Structure):
            _fields_ = [("times", ctypes.c_int64 * 4), ("faults", wintypes.DWORD),
                        ("total", wintypes.DWORD), ("active", wintypes.DWORD),
                        ("terminated", wintypes.DWORD)]
        got = Accounting()
        return bool(_kernel32().QueryInformationJobObject(
            job, 1, ctypes.byref(got), ctypes.sizeof(got), None) and got.active)
    if os.name != "nt":
        try:
            os.killpg(proc.pid, 0)
            return True
        except (OSError, AttributeError):
            return False
    return False


def kill_tree(proc, grace=3.0, job=None):
    """Stop proc and everything it started. True when it is gone."""
    if proc is None or not alive(proc, job):
        return True
    if job:
        _kernel32().TerminateJobObject(job, 1)
    pid = getattr(proc, "pid", None)
    if os.name == "nt":
        if pid is not None:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, check=False, creationflags=NO_WINDOW)
        elif hasattr(proc, "kill"):
            try:
                proc.kill()
            except OSError:
                pass
    else:
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                if pid is not None:
                    os.killpg(pid, sig)
                elif hasattr(proc, "send_signal"):
                    proc.send_signal(sig)
            except (ProcessLookupError, PermissionError, OSError, AttributeError):
                try:
                    proc.send_signal(sig)
                except (OSError, AttributeError):
                    pass
            end = time.time() + (grace if sig == signal.SIGTERM else 1.0)
            while time.time() < end and alive(proc):
                proc.poll()
                time.sleep(0.05)
            if not alive(proc):
                break
    try:
        proc.wait(timeout=1.0)
    except Exception:                                        # noqa: BLE001
        pass
    end = time.time() + 1.0
    while job and alive(proc, job) and time.time() < end:
        time.sleep(0.05)
    return not alive(proc, job)


class Children:
    """(name, Popen, job) of what this hub started."""

    def __init__(self):
        self._lock = threading.Lock()
        self._items = []

    def adopt(self, name, proc):
        job = job_for(proc)
        dead = []
        with self._lock:
            # A part started again keeps the earlier entry while that still runs.
            kept = []
            for i in self._items:
                (kept if alive(i[1], i[2]) else dead).append(i)
            self._items = kept
            self._items.append((name, proc, job))
        for _, _, j in dead:
            close_job(j)
        return proc

    def names(self):
        with self._lock:
            return sorted({n for n, p, j in self._items if alive(p, j)})

    def stop_all(self, grace=3.0, wanted=lambda name: True):
        """Stop every live child (or those `wanted`) in parallel. -> names that were stopped."""
        with self._lock:
            items = [i for i in self._items if wanted(i[0])]
            self._items = [i for i in self._items if not wanted(i[0])]
        live, dead = [], []
        for i in items:
            (live if alive(i[1], i[2]) else dead).append(i)
        for _, _, j in dead:
            close_job(j)
        done, threads = [], []

        def one(n, p, job):
            try:
                if kill_tree(p, grace, job):
                    done.append(n)
            finally:
                close_job(job)

        for item in live:
            th = threading.Thread(target=one, args=item, daemon=True)
            th.start()
            threads.append(th)
        for th in threads:
            th.join(grace + 4.0)
        return sorted(set(done))


CHILDREN = Children()
