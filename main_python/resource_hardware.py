"""Shared hardware inventory and optional runtime capability discovery."""
import json
import platform
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from functools import lru_cache
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "config"
VENDORS = CONFIG / "gpu_vendors.json"
PROFILES = CONFIG / "hardware_profiles.json"


def load_vendors(path=None):
    """The vendor table (config/gpu_vendors.json, // comments allowed). {} rows when unreadable."""
    try:
        text = Path(path or VENDORS).read_text(encoding="utf-8")
        text = re.sub(r"^\s*//.*$", "", text, flags=re.M)
        return json.loads(text)
    except (OSError, ValueError):
        return {"vendors": [], "ignore": []}


def classify_adapters(names, table=None):
    """Adapter names -> [{name, vendor, ...vendor row}] for real GPUs only. Pure, no probing."""
    table = table or load_vendors()
    out = []
    for name in names:
        low = name.lower()
        if any(w in low for w in table.get("ignore", [])):
            continue
        row = next((v for v in table.get("vendors", []) if any(m in low for m in v["match"])), None)
        out.append({"name": name[:100], "vendor": row["id"] if row else "unknown",
                    "cudaRuntime": bool(row and row.get("cudaRuntime")),
                    "ollamaEnv": dict(row.get("ollamaEnv", {})) if row else {},
                    "sttBackend": row.get("sttBackend", "cpu") if row else "cpu",
                    "integrated": bool(row and any(m in low for m in row.get("integrated", [])))})
    return out


class DeviceCache:
    """Windows device rows, kept in memory and on disk so no request waits for PowerShell.

    The PnP + signed-driver query takes ~7 s on the PC (2026-12-02) and ran inside
    Brain.health() via Capabilities, so health took 7.34 s and the hub dropped the
    socket (WinError 10053). Drivers rarely change: one read per `inventoryCacheSeconds`.
    wait=False (status paths) returns the last rows at once and refreshes in the background.
    """

    def __init__(self, read, path, ttl, clock=time.time):
        self.read, self.path, self.ttl, self.clock = read, Path(path), float(ttl), clock
        self._lock = threading.Lock()
        self._rows, self._at, self._busy = None, float("-inf"), False

    def _load_disk(self):
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            self._rows, self._at = list(saved["rows"]), float(saved["at"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def _refresh(self):
        # _busy clears only after the disk copy is written: a caller that waits for the
        # refresh, or a new process right after it, must find the file (Full QC linux 3,
        # 2026-12-13). Written to a temp file and renamed so no reader sees half a file.
        try:
            rows = self.read()
            with self._lock:
                self._rows, self._at = rows, self.clock()
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.path.with_name(self.path.name + ".tmp")
                tmp.write_text(json.dumps({"at": self._at, "rows": rows}), encoding="utf-8")
                os.replace(tmp, self.path)
            except OSError:
                pass
            return rows
        finally:
            with self._lock:
                self._busy = False

    def rows(self, wait=True):
        with self._lock:
            if self._rows is None:
                self._load_disk()
            if self._rows is not None and self.clock() - self._at < self.ttl:
                return self._rows
            if not wait:
                if not self._busy:
                    self._busy = True
                    threading.Thread(target=self._refresh, daemon=True, name="device-cache").start()
                return self._rows or []
        return self._refresh()


def _read_windows_devices():
    """Read present Windows display and accelerator PnP records, with their drivers (slow)."""
    if os.name != "nt":
        return []
    # Started from PowerShell 7, Windows PowerShell would look in the module folders of 7 and find no devices at all.
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false);"
             "$ids = (Get-PnpDevice -PresentOnly -ErrorAction Stop).InstanceId;"
             "Get-CimInstance Win32_PnPSignedDriver | Where-Object {"
             " $_.DeviceID -in $ids -and ($_.DeviceClass -eq 'DISPLAY' -or"
             " $_.DeviceName -match 'Intel.*(?:AI Boost|Neural Processing Unit|NPU)')"
             "} | Select-Object DeviceName,DeviceClass,DriverVersion | ConvertTo-Json -Compress"],
            capture_output=True, encoding="utf-8", errors="replace", timeout=15, env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=True,
        )
        rows = json.loads(result.stdout) if result.stdout.strip() else []
        return [rows] if isinstance(rows, dict) else rows or []
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


DEVICES = DeviceCache(_read_windows_devices, CONFIG.parent / ".local" / "hardware" / "devices.json",
                      load_vendors().get("inventoryCacheSeconds", 3600))


def windows_devices(wait=True):
    """Cached Windows device rows; wait=False never blocks (status and health paths)."""
    return DEVICES.rows(wait=wait)


def inventory(rows=None, cuda_visible=None, table=None, wait=True):
    """Shared hardware labels used by install, benchmarking and status."""
    table = table or load_vendors()
    rows = windows_devices(wait=wait) if rows is None else rows
    adapters = []
    for row in rows:
        name = row.get("DeviceName") or ""
        driver = row.get("DriverVersion") or ""
        if not name:
            continue
        if (row.get("DeviceClass") or "").lower() != "display":
            if re.search(r"Intel.*(?:AI Boost|Neural Processing Unit|NPU)", name, re.I):
                adapters.append({"name": name, "vendor": "intel", "kind": "npu", "driver": driver})
            continue
        for gpu in classify_adapters([name], table):
            adapters.append(dict(gpu, kind="gpu", driver=driver))
    visible = os.environ.get("CUDA_VISIBLE_DEVICES") if cuda_visible is None else cuda_visible
    if visible is not None and visible.strip() in ("", "-1"):
        adapters = [gpu for gpu in adapters if not gpu.get("cudaRuntime")]
    return adapters


def load_profiles(path=PROFILES):
    """Return selectable hardware profiles, keyed by installer profile ID."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _gpu_fits(row, adapter):
    """True when this adapter is the kind a kindOrder row asks for (discrete / integrated / any)."""
    if adapter.get("vendor") != row["vendor"]:
        return False
    if adapter.get("kind") == "npu":
        return row["gpu"] == "any"
    wanted = row.get("gpu", "any")
    return wanted == "any" or (wanted == "integrated") == bool(adapter.get("integrated"))


def split_hardware(adapters=None, cpu_name="", nvidia_vram_gb=0.0, table=None):
    """The processor and the graphics, apart: {cpuVendor, cpuAiChip, dgpu, igpu, npu, vendor, tier}.

    cpuVendor: intel | amd | other. dgpu / igpu: the vendor of the separate card / the built-in graphics, or "none".
    npu: an Intel NPU adapter is present. vendor+tier: the kind of PC, as the first matching row of
    config/gpu_vendors.json kindOrder says (none, cpu when no row fits). Pure: nothing is probed here."""
    adapters = inventory() if adapters is None else adapters
    table = table or load_vendors()
    low = re.sub(r"\((?:tm|r)\)", "", (cpu_name or "").lower())      # "Intel(R) Core(TM) Ultra" -> "intel core ultra"
    cpu = next((c for c in table.get("cpus", []) if any(w in low for w in c["match"])), None)
    gpus = [a for a in adapters if a.get("kind", "gpu") == "gpu"]
    dgpu = next((a["vendor"] for a in gpus if not a.get("integrated")), "none")
    igpu = next((a["vendor"] for a in gpus if a.get("integrated")), "none")
    npu = any(a.get("kind") == "npu" for a in adapters)
    vendor, tier = "none", "cpu"
    for row in table.get("kindOrder", []):
        if row.get("minVramGB") and 0 < nvidia_vram_gb < row["minVramGB"]:
            continue                                              # a card too small for the model: skip this row
        if any(_gpu_fits(row, a) for a in adapters):
            vendor, tier = row["vendor"], row["tier"]
            break
    return {"cpuVendor": cpu["id"] if cpu else "other",
            "cpuAiChip": bool(cpu and any(w in low for w in cpu.get("aiChip", []))),
            "dgpu": dgpu, "igpu": igpu, "npu": npu, "vendor": vendor, "tier": tier}


def hardware_tier(adapters=None):
    """Map detected adapters to installer tier names: gpu, gpu-other, igpu, apu, cpu."""
    kinds = split_hardware(adapters)
    return kinds["vendor"], kinds["tier"]


def suggest_profile(adapters=None, profiles=None):
    """Choose the first matching profile using installer tier names (gpu, gpu-other, igpu, apu, cpu)."""
    adapters = inventory() if adapters is None else adapters
    profiles = load_profiles() if profiles is None else profiles
    vendor, tier = hardware_tier(adapters)
    for profile_id, profile in profiles.items():
        match = profile["match"]
        if match.get("vendor") == vendor and match.get("tier") == tier:
            return profile_id
    return "cpu"


def adapter_names(wait=True):
    return [gpu["name"] for gpu in inventory(wait=wait) if gpu["kind"] == "gpu"]


@lru_cache(maxsize=4)
def driver_identity(window):
    """Refresh machine and driver identity once per minute in an active process."""
    del window
    return [platform.processor() or platform.machine(),
            sorted((a["kind"], a["name"], a["driver"]) for a in inventory())]


def openvino_devices():
    """OpenVINO version and device names. Optional runtime imports stay lazy."""
    try:
        import openvino as ov
        core = ov.Core()
        devices = []
        for device in core.available_devices:
            try:
                name = str(core.get_property(device, "FULL_DEVICE_NAME"))
            except Exception:
                name = device
            devices.append((device, name))
        return str(getattr(ov, "__version__", "") or ov.get_version()), devices
    except Exception:
        return None, []


def visible_gpus(gpus, visible):
    if visible is None:
        return [{**g, "physicalIndex": g["index"]} for g in gpus]
    if not visible.strip() or visible.strip() == "-1":
        return []
    result = []
    for logical, token in enumerate(visible.split(",")):
        token = token.strip()
        found = [g for g in gpus if str(g["index"]) == token or (token.startswith("GPU-") and g.get("uuid", "").startswith(token))]
        if len(found) != 1 or any(g["physicalIndex"] == found[0]["index"] for g in result):
            return []  # Unsupported/ambiguous mapping must never target another GPU.
        result.append({**found[0], "physicalIndex": found[0]["index"], "index": logical})
    return result


class Capabilities:
    def __init__(self, ttl=30, probe=None, clock=time.monotonic):
        self.ttl, self.probe, self.clock = ttl, probe or self.detect, clock
        self._lock = threading.Lock()
        self._value, self._at = None, float("-inf")

    def snapshot(self, force=False):
        with self._lock:
            if force or self._value is None or self.clock() - self._at >= self.ttl:
                try:
                    self._value = self.probe()
                except Exception:
                    self._value = {"logicalCpus": os.cpu_count() or 1, "memoryMiB": None,
                                   "availableMemoryMiB": None, "gpus": [], "unknown": ["memory", "gpu"]}
                self._at = self.clock()
            return self._value

    @staticmethod
    def detect():
        result = {"logicalCpus": os.cpu_count() or 1, "memoryMiB": None,
                  "availableMemoryMiB": None, "gpus": [], "unknown": [],
                  "visibleDevices": os.environ.get("CUDA_VISIBLE_DEVICES")}
        try:
            import psutil
            try:
                result["logicalCpus"] = len(psutil.Process().cpu_affinity()) or result["logicalCpus"]
            except (AttributeError, OSError, psutil.Error):
                pass
            memory = psutil.virtual_memory()
            result.update(memoryMiB=memory.total // 1048576, availableMemoryMiB=memory.available // 1048576)
        except (ImportError, OSError, AttributeError):
            try:
                if os.name == "nt":
                    import ctypes
                    class Memory(ctypes.Structure):
                        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(key, ctypes.c_ulonglong) for key in
                                    ("total", "available", "pageTotal", "pageAvailable", "virtualTotal", "virtualAvailable", "extended")]
                    value = Memory(); value.length = ctypes.sizeof(value)
                    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
                        raise OSError("Memory discovery unavailable")
                    total, available = value.total, value.available
                else:
                    total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
                    available = os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
                result.update(memoryMiB=total // 1048576, availableMemoryMiB=available // 1048576)
            except (AttributeError, OSError, ValueError):
                result["unknown"].append("memory")
        # Every adapter Windows reports, by vendor: AMD/Intel cannot run CUDA but
        # Ollama can use them (user 2026-11-25). NVIDIA ones also get VRAM below.
        # wait=False: health/status must never wait for the slow Windows query (DeviceCache).
        result["adapters"] = classify_adapters(adapter_names(wait=False))
        tool = shutil.which("nvidia-smi")
        if not tool:
            if not result["adapters"]:
                result["unknown"].append("gpu")
            return result
        # A file bounds what we read into memory; no shell, windows or model start.
        try:
            with tempfile.TemporaryFile() as output:
                proc = subprocess.Popen([tool, "--query-gpu=index,uuid,name,memory.total,memory.free",
                                         "--format=csv,noheader,nounits"], stdout=output,
                                        stderr=subprocess.DEVNULL,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                try:
                    # A sleeping laptop GPU answers in 2.3 s (2026-12-25, RTX 5070 Ti
                    # Laptop). At 1.5 s the probe gave up and models loaded on the CPU.
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=1)
                    raise OSError("GPU discovery timed out")
                if proc.returncode:
                    raise OSError("GPU discovery unavailable")
                output.seek(0)
                text = output.read(8192).decode("utf-8", "replace")
            for line in text.splitlines()[:16]:
                index, uuid, name, total, free = [v.strip() for v in line.split(",", 4)]
                result["gpus"].append({"index": int(index), "uuid": uuid, "name": name[:100],
                                       "totalMiB": int(total), "freeMiB": int(free)})
        except (OSError, ValueError, subprocess.SubprocessError):
            result["gpus"] = []
            result["unknown"].append("gpu")
        return result
