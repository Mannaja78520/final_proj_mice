"""Everything that touches the PC or the internet, so a test can swap each one for a fake."""
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from .context import CODE

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def child_env(env=None):
    """The environment for a program we start. Without PSModulePath: when the installer was started from PowerShell 7, Windows
    PowerShell 5.1 would look in the folders of 7 and lose its own commands (Get-FileHash in a friend's setup, 2026-12-24)."""
    env = os.environ if env is None else env
    return {k: v for k, v in env.items() if k.upper() != "PSMODULEPATH"}


class Result:
    def __init__(self, code, out):
        self.code, self.out = code, out

    @property
    def ok(self):
        return self.code == 0


class Runner:
    """Runs a program, forwards its lines (a progress line ends in \\r, not \\n) and keeps them all."""

    def __init__(self, log=None):
        self.log = log                                      # callable(str)

    def run(self, cmd, cwd=None, env=None, on_line=None, timeout=None, hidden=True, hide=(), stdin_text=None):
        """hide: words (a passphrase) that never reach the log."""
        self._hide = [h for h in hide if h]
        self._note("$ " + " ".join(str(c) for c in cmd))
        try:
            p = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=child_env(env),
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
                                 creationflags=NO_WINDOW if hidden else 0)
        except OSError as e:
            self._note("  could not start: %s" % e)
            return Result(127, str(e))
        if stdin_text is not None:
            try:
                p.stdin.write(stdin_text.encode("utf-8"))
                p.stdin.close()
            except OSError:
                pass
        lines, buf, timed_out = [], b"", [False]
        timer = None
        if timeout:
            def _abort():
                timed_out[0] = True
                try:
                    self.kill(p)
                except Exception:                              # noqa: BLE001
                    p.kill()
            timer = threading.Timer(timeout, _abort)
            timer.daemon = True
            timer.start()
        try:
            while True:
                ch = p.stdout.read(1)
                if not ch:
                    break
                if ch in (b"\n", b"\r"):
                    if buf:
                        line = buf.decode("utf-8", "replace").rstrip()
                        buf = b""
                        lines.append(line)
                        self._note("  " + line)
                        if on_line:
                            on_line(line)
                else:
                    buf += ch
        finally:
            if timer is not None:
                timer.cancel()
        if buf:
            lines.append(buf.decode("utf-8", "replace").rstrip())
        if timed_out[0]:
            lines.append("(stopped: took longer than %d s)" % timeout)
        p.wait()
        return Result(124 if timed_out[0] else p.returncode, "\n".join(lines))

    def _note(self, line):
        for h in getattr(self, "_hide", []):
            line = line.replace(h, "****")
        if self.log:
            self.log(line)

    def spawn(self, cmd, cwd=None, env=None):
        """Start a helper the installer will stop itself (a temporary Ollama server)."""
        self._note("$ (background) " + " ".join(str(c) for c in cmd))
        return subprocess.Popen([str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=child_env(env),
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=NO_WINDOW)

    def kill(self, proc):
        """That helper and everything it started."""
        sys.path.insert(0, str(CODE / "main_python"))
        import supervisor
        supervisor.ProcessTree.kill(proc.pid)

    def start_detached(self, cmd, cwd=None, env=None):
        """Start a program that keeps running after the installer ends (the hub)."""
        flags = 0
        if os.name == "nt":
            flags = 0x00000200 | NO_WINDOW        # NEW_PROCESS_GROUP, hidden console (DETACHED would let its children open windows)
        subprocess.Popen([str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=child_env(env),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=flags, close_fds=True)


class Downloader:
    """A file from the internet, resumable, kept in a cache folder so a re-run never downloads twice."""

    def __init__(self, cache, progress=None, retries=3):
        self.cache, self.progress, self.retries = Path(cache), progress, retries

    def fetch(self, url, name=None, label=""):
        self.cache.mkdir(parents=True, exist_ok=True)
        name = name or url.rstrip("/").rsplit("/", 1)[-1]
        dest, part = self.cache / name, self.cache / (name + ".part")
        etag_file = self.cache / (name + ".etag")
        if dest.exists() and dest.stat().st_size > 0:
            return dest
        last = None
        for attempt in range(self.retries):
            try:
                have = part.stat().st_size if part.exists() else 0
                headers = {"User-Agent": "mice-installer"}
                if have:
                    headers["Range"] = "bytes=%d-" % have
                    if etag_file.exists():
                        tag = etag_file.read_text(encoding="utf-8").strip()
                        if tag:
                            headers["If-Range"] = tag
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=30) as r:
                    resumed = r.status == 206
                    tag = (r.headers or {}).get("ETag") or (r.headers or {}).get("Last-Modified")
                    if tag:
                        etag_file.write_text(tag, encoding="utf-8")
                    length = int(r.headers.get("Content-Length") or 0) + (have if resumed else 0)
                    done = have if resumed else 0
                    with open(part, "ab" if resumed else "wb") as f:
                        while True:
                            chunk = r.read(1 << 20)
                            if not chunk:
                                break
                            f.write(chunk)
                            done += len(chunk)
                            if self.progress:
                                self.progress(label or name, done, length)
                if length and part.stat().st_size < length:
                    raise OSError("the download stopped early")
                part.replace(dest)
                etag_file.unlink(missing_ok=True)
                return dest
            except urllib.error.HTTPError as e:
                last = e
                if e.code == 416 and part.exists():
                    part.unlink(missing_ok=True)
                    etag_file.unlink(missing_ok=True)
                    continue
                time.sleep(2 * (attempt + 1))
            except (OSError, ValueError) as e:
                last = e
                time.sleep(2 * (attempt + 1))
        raise OSError("could not download %s: %s" % (url, last))

    @staticmethod
    def unzip(archive, dest, strip_top=False):
        """Extract; strip_top moves the single top folder's contents up (node-v24-win-x64/...)."""
        dest = Path(dest)
        tmp = dest.with_name(dest.name + ".extracting")
        if tmp.exists():
            shutil.rmtree(tmp)
        with zipfile.ZipFile(str(archive)) as z:
            z.extractall(str(tmp))
        src = tmp
        if strip_top:
            kids = list(tmp.iterdir())
            if len(kids) == 1 and kids[0].is_dir():
                src = kids[0]
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(src), str(dest))
        shutil.rmtree(tmp, ignore_errors=True)
        return dest


class Net:
    """Is the internet there? Which of the sites we need can this PC reach?"""

    def __init__(self, timeout=8):
        self.timeout = timeout

    def unreachable(self, urls):
        bad = []
        for u in urls:
            if not self._reach(u):
                # Brand-new Windows 11 lazy-loads Root CAs only on Schannel requests; warm once and retry.
                if os.name == "nt" and self._warm_win_tls(u) and self._reach(u):
                    continue
                bad.append(u)
        return bad

    def _reach(self, u):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "mice-installer"}, method="GET")
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                r.read(256)
            return True
        except urllib.error.HTTPError:
            return True                                    # the site answered (403 etc.): it is reachable
        except Exception:                                  # noqa: BLE001 - DNS, timeout, proxy, TLS
            return False

    @staticmethod
    def _warm_win_tls(u):
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command",
                            "try { Invoke-WebRequest -Uri '%s' -Method Head -UseBasicParsing -TimeoutSec 10 | Out-Null } catch { }"
                            % u.replace("'", "''")],
                           capture_output=True, timeout=15, creationflags=NO_WINDOW, env=child_env())
            return True
        except (OSError, subprocess.SubprocessError):
            return False

    @staticmethod
    def get_json(url, timeout=5):
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))


class Hardware:
    """What this PC has: CPU, memory, GPU makers. Pure reading; the choice lives in steps.Hardware."""

    def probe(self):
        gpus = self._gpus()
        return {"cpu": self._cpu(), "threads": os.cpu_count() or 1, "ramGB": round(self._ram_gb(), 1),
                "gpus": gpus, "npu": self._has_npu(), "nvidiaSmi": bool(self._nvidia_vram())}

    @staticmethod
    def _powershell(expr):
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command", expr], capture_output=True, text=True,
                                 timeout=20, creationflags=NO_WINDOW, env=child_env()).stdout
        except (OSError, subprocess.SubprocessError):
            return []
        return [l.strip() for l in out.splitlines() if l.strip()]

    def cameras(self):
        """Names of the cameras plugged in or built in (Windows only); [] when it cannot say."""
        if os.name != "nt":
            return []
        return self._powershell("Get-PnpDevice -Class Camera,Image -PresentOnly -ErrorAction SilentlyContinue | ForEach-Object { $_.FriendlyName }")

    def _cpu(self):
        if os.name == "nt":
            got = self._powershell("(Get-CimInstance Win32_Processor).Name")
            if got:
                return re.sub(r"\s+", " ", got[0])
        import platform
        return platform.processor() or platform.machine()

    @staticmethod
    def _ram_gb():
        if os.name == "nt":
            class MEM(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEM()
            m.dwLength = ctypes.sizeof(MEM)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 1073741824.0
        try:
            return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1073741824.0
        except (ValueError, OSError, AttributeError):
            return 0.0

    @staticmethod
    def _nvidia_vram():
        exe = shutil.which("nvidia-smi")
        if not exe:
            return 0.0
        try:
            out = subprocess.run([exe, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW).stdout
            return max(float(x) for x in out.split()) / 1024.0
        except (OSError, ValueError, subprocess.SubprocessError):
            return 0.0

    def _gpus(self):
        """[{name, vendor}] from the hub's own table (config/gpu_vendors.json): one source of truth."""
        sys.path.insert(0, str(CODE / "main_python"))
        import resource_hardware as hw
        found = hw.classify_adapters(hw.adapter_names(), hw.load_vendors())
        return [{"name": g["name"], "vendor": g["vendor"], "cudaRuntime": g.get("cudaRuntime", False),
                 "integrated": g.get("integrated", False)} for g in found]

    @staticmethod
    def _has_npu():
        """An Intel NPU (AI Boost) shown by Windows; False when it cannot say. Best effort, never stops the install."""
        sys.path.insert(0, str(CODE / "main_python"))
        import resource_hardware as hw
        try:
            return any(a.get("kind") == "npu" for a in hw.inventory())
        except Exception:                                     # a read that fails is the same as no NPU
            return False

    def vram_nvidia(self):
        return self._nvidia_vram()


class Chooser:
    """Asks the person at the keyboard to pick one of N; no answer in `seconds` means the default.

    interactive() is False for a pipe, a scheduled task or a test, and then nobody is asked."""

    def interactive(self):
        try:
            return bool(sys.stdin and sys.stdin.isatty() and sys.stdout.isatty())
        except (OSError, ValueError):
            return False

    def secret(self, prompt):
        """A typed secret that is not shown on screen; "" when nobody can type."""
        if not self.interactive():
            return ""
        import getpass
        try:
            return getpass.getpass(prompt)
        except (EOFError, KeyboardInterrupt):
            return ""

    def checklist(self, count, default, seconds):
        """A set of 0-based indexes. Enter takes `default`; numbers toggle (1 3), a = all, n = none; no answer in `seconds` = default."""
        end = time.time() + seconds
        buf, chosen = "", set(default)
        while time.time() < end:
            ch = self._key(min(0.5, max(0.0, end - time.time())))
            if ch is None:
                continue
            if ch in ("\r", "\n"):
                for tok in re.split(r"[,\s]+", buf.strip().lower()):
                    if tok == "a":
                        chosen = set(range(count))
                    elif tok == "n":
                        chosen = set()
                    elif tok.isdigit() and 1 <= int(tok) <= count:
                        chosen ^= {int(tok) - 1}
                return chosen
            elif ch in ("\b", "\x7f"):
                buf = buf[:-1]
            else:
                buf += ch
        return set(default)

    def confirm(self, question, seconds):
        """Yes or no to one question. True only for a typed y; Enter, any other key or no answer in `seconds` is no."""
        if not self.interactive():
            return False
        print("%s [y/N] (%d s): " % (question, seconds), end="", flush=True)
        end, buf = time.time() + seconds, ""
        while time.time() < end:
            ch = self._key(min(0.5, max(0.0, end - time.time())))
            if ch is None:
                continue
            if "\n" in ch or "\r" in ch:
                return (buf + ch).strip().lower() in ("y", "yes")
            buf = buf[:-1] if ch in ("\b", "\x7f") else buf + ch
        print(flush=True)
        return False

    def pick(self, count, default, seconds):
        """Returns a 0-based index. Enter takes the default; a bad answer asks again."""
        end = time.time() + seconds
        buf = ""
        while time.time() < end:
            ch = self._key(min(0.5, max(0.0, end - time.time())))
            if ch is None:
                continue
            if ch in ("\r", "\n"):
                if not buf.strip():
                    return default
                if buf.strip().isdigit() and 1 <= int(buf.strip()) <= count:
                    return int(buf.strip()) - 1
                print("  ?  1-%d" % count, flush=True)
                buf = ""
            elif ch in ("\b", "\x7f"):
                buf = buf[:-1]
            else:
                buf += ch
        return default

    @staticmethod
    def _key(wait):
        """One typed character within `wait` seconds, else None (echoed, so the person sees it)."""
        if os.name == "nt":
            import msvcrt
            end = time.time() + wait
            while time.time() < end:
                if msvcrt.kbhit():
                    ch = msvcrt.getwche()
                    return "\n" if ch == "\r" else ch
                time.sleep(0.05)
            return None
        import select
        if select.select([sys.stdin], [], [], wait)[0]:
            line = sys.stdin.readline()
            return line if line else None
        return None
