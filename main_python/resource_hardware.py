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


def windows_devices():
    """Read present Windows display and accelerator PnP records, with their drivers."""
    if os.name != "nt":
        return []
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false);"
             "$ids = (Get-PnpDevice -PresentOnly -ErrorAction Stop).InstanceId;"
             "Get-CimInstance Win32_PnPSignedDriver | Where-Object {"
             " $_.DeviceID -in $ids -and ($_.DeviceClass -eq 'DISPLAY' -or"
             " $_.DeviceName -match 'Intel.*(?:AI Boost|Neural Processing Unit|NPU)')"
             "} | Select-Object DeviceName,DeviceClass,DriverVersion | ConvertTo-Json -Compress"],
            capture_output=True, encoding="utf-8", errors="replace", timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=True,
        )
        rows = json.loads(result.stdout) if result.stdout.strip() else []
        return [rows] if isinstance(rows, dict) else rows or []
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def inventory(rows=None, cuda_visible=None, table=None):
    """Shared hardware labels used by install, benchmarking and status."""
    table = table or load_vendors()
    rows = windows_devices() if rows is None else rows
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


def hardware_tier(adapters=None):
    """Map detected adapters to installer tier names: gpu, gpu-other, igpu, cpu."""
    adapters = inventory() if adapters is None else adapters
    vendors = {a["vendor"] for a in adapters}
    if "nvidia" in vendors:
        return "nvidia", "gpu"
    if "amd" in vendors:
        return "amd", "gpu-other"
    # The NUC profile is for computers without a separate graphics card.
    has_discrete = any(a["kind"] == "gpu" and not a.get("integrated") for a in adapters)
    if not has_discrete and any(
        a["vendor"] == "intel" and (a.get("integrated") or a["kind"] == "npu")
        for a in adapters
    ):
        return "intel", "igpu"
    return "none", "cpu"


def suggest_profile(adapters=None, profiles=None):
    """Choose the first matching profile using installer tier names (gpu, gpu-other, igpu, cpu)."""
    adapters = inventory() if adapters is None else adapters
    profiles = load_profiles() if profiles is None else profiles
    vendor, tier = hardware_tier(adapters)
    for profile_id, profile in profiles.items():
        match = profile["match"]
        if match.get("vendor") == vendor and match.get("tier") == tier:
            return profile_id
    return "cpu"


def adapter_names():
    return [gpu["name"] for gpu in inventory() if gpu["kind"] == "gpu"]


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
        result["adapters"] = classify_adapters(adapter_names())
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
                    proc.wait(timeout=1.5)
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
