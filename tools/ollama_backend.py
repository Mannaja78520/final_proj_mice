"""Which chip runs the local Ollama on a PC whose only GPU is built in: measured, not assumed.

Why (NUC test 2026-12-01, docs/experiments/experiment-records.md): the old rule
started Ollama with OLLAMA_VULKAN=1 for an Intel/AMD-only PC. Ollama 0.34 skips a
built-in GPU unless OLLAMA_IGPU_ENABLE=1 too, so it ran on the CPU without a word.
With both set, a 4 Xe iGPU wrote 5 tok/s where the CPU wrote 15. Which one wins
depends on the chip, so each PC measures both once (`python tools/ollama_serve.py
--bench`, started in the background on first use) and remembers the faster one in
.local/ollama_backend.json; every start writes its choice and why to
.local/ollama_backend.log. A new GPU, driver set or Ollama version measures again.
Data (which names are built-in GPUs, the env per choice) is config/gpu_vendors.json.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".local" / "ollama_backend.json"
LOG = ROOT / ".local" / "ollama_backend.log"
# A question about the size of the Voice's real prompt (~530 tokens measured 2026-12-01).
BENCH_TEXT = ("You are the host robot at an event. Visitors ask about the booth, prices, games, "
              "toilets, opening hours and prizes. Answer in one or two short polite sentences. ") * 14


def exe():
    """The installer's portable Ollama (.local/ollama/) when present, else the one on PATH."""
    for name in ("ollama.exe", "ollama"):
        p = ROOT / ".local" / "ollama" / name
        if p.is_file():
            return str(p)
    return "ollama"


def with_exe_path(env):
    """env with the portable Ollama's folder first on PATH (its runners live beside it)."""
    path = exe()
    if path == "ollama":
        return env
    return dict(env, PATH=str(Path(path).parent) + os.pathsep + env.get("PATH", ""))


def ollama_version():
    try:
        out = subprocess.run([exe(), "--version"], capture_output=True, text=True, timeout=10,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return (out.stdout or out.stderr).strip().splitlines()[-1][:80]
    except (OSError, subprocess.SubprocessError, IndexError):
        return ""


class Backend:
    """The env Ollama starts with, from the adapters, the vendor table and the saved measurement."""

    def __init__(self, table, adapters, state_path=STATE, log_path=LOG, version=None, model=""):
        self.table, self.adapters = table, adapters
        self.state_path, self.log_path = Path(state_path), Path(log_path)
        self._version = version
        self.model = model

    def version(self):
        if self._version is None:
            self._version = ollama_version()
        return self._version

    def key(self):
        return json.dumps([sorted((a["name"], a.get("driver", "")) for a in self.adapters),
                           self.version(), self.model, "two rounds"], ensure_ascii=False)

    def saved(self):
        try:
            got = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return got if got.get("key") == self.key() else None

    def choose(self, mode="auto"):
        """{env, choice, why, bench}. bench = this PC still needs measuring."""
        if mode == "off" or not self.adapters:
            return {"env": {}, "choice": "default", "why": "no GPU rule applies", "bench": False}
        if mode != "auto":
            row = next((v for v in self.table.get("vendors", []) if v["id"] == mode), None)
            return {"env": dict((row or {}).get("ollamaEnv", {})), "choice": mode,
                    "why": "gpuBackend set to %s" % mode, "bench": False}
        if any(a["cudaRuntime"] for a in self.adapters):
            return {"env": {}, "choice": "cuda", "why": "NVIDIA GPU: Ollama's own CUDA path", "bench": False}
        gpu = next((a for a in self.adapters if a["ollamaEnv"]), None)
        if gpu is None:
            return {"env": {}, "choice": "default", "why": "no GPU Ollama can use", "bench": False}
        if not gpu.get("integrated"):
            return {"env": dict(gpu["ollamaEnv"]), "choice": "gpu",
                    "why": "%s (separate GPU)" % gpu["name"], "bench": False}
        gpu_env = dict(gpu["ollamaEnv"], **self.table.get("integratedEnv", {}))
        cpu_env = dict(self.table.get("cpuEnv", {}))
        got = self.saved()
        if got and got.get("choice") == "gpu":
            return {"env": gpu_env, "choice": "gpu", "why": got.get("why", ""), "bench": False}
        if got:
            return {"env": cpu_env, "choice": "cpu", "why": got.get("why", ""), "bench": False}
        # Not measured yet: the CPU won the only measurement we have (NUC test 2026-12-01).
        return {"env": cpu_env, "choice": "cpu", "bench": True,
                "why": "%s is built in and not measured on this PC yet: CPU for now, measuring" % gpu["name"]}

    def log(self, text):
        line = "%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text)
        sys.stderr.write(line)
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass

    def decide(self, gpu, cpu):
        """Two bench results -> what is saved. A GPU run that did not reach the GPU loses."""
        def secs(r):
            return r.get("seconds") if r and r.get("ok") else None
        g, c = secs(gpu), secs(cpu)
        if gpu and gpu.get("ok") and not gpu.get("onGpu"):
            g = None
        choice = "gpu" if g is not None and (c is None or g < c) else "cpu"
        why = "measured one answer, twice: built-in GPU %s, CPU %s -> %s" % (
            "%.1f s" % g if g is not None else "failed/not used", "%.1f s" % c if c is not None else "failed",
            "GPU" if choice == "gpu" else "CPU")
        return {"key": self.key(), "choice": choice, "why": why, "gpu": gpu, "cpu": cpu,
                "at": time.strftime("%Y-%m-%d %H:%M:%S")}

    def save(self, result):
        """Save the new result; the ones before it stay in "earlier" (measurements are never thrown away)."""
        try:
            old = json.loads(self.state_path.read_text(encoding="utf-8"))
            result = dict(result, earlier=old.pop("earlier", []) + [old])
        except (OSError, ValueError):
            pass
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(result, indent=1), encoding="utf-8")


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _post(url, body, timeout=600):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def measure(env, model, wait=60):
    """One temporary `ollama serve` with `env` on a free port: load, then one timed answer."""
    port = _free_port()
    env = dict(env, OLLAMA_HOST="127.0.0.1:%d" % port)
    base = "http://127.0.0.1:%d" % port
    proc = subprocess.Popen([exe(), "serve"], env=with_exe_path(env), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        t0 = time.time()
        while time.time() - t0 < wait:
            try:
                urllib.request.urlopen(base + "/api/tags", timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        opts = {"temperature": 0, "num_predict": 48}
        _post(base + "/api/generate", {"model": model, "prompt": "hi", "stream": False, "options": opts})  # load
        ps = json.loads(urllib.request.urlopen(base + "/api/ps", timeout=10).read())
        on_gpu = any((m.get("size_vram") or 0) > 0 for m in ps.get("models", []))
        t1 = time.time()
        got = _post(base + "/api/generate", {"model": model, "prompt": BENCH_TEXT + "Where is the toilet?",
                                             "stream": False, "options": opts})
        return {"ok": True, "seconds": round(time.time() - t1, 2), "onGpu": on_gpu,
                "promptTokens": got.get("prompt_eval_count"), "writeTokens": got.get("eval_count")}
    except (OSError, ValueError) as e:
        return {"ok": False, "error": "%s: %s" % (e.__class__.__name__, str(e)[:160])}
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()


def measure_both(gpu_env, cpu_env, model, rounds=2):
    """(GPU run, CPU run) of the alternated round that was worst for the GPU: it wins only if it was faster in every round."""
    runs = [(measure(gpu_env, model), measure(cpu_env, model)) for _ in range(rounds)]
    bad = [r for r in runs if not r[0].get("ok") or not r[0].get("onGpu")]
    both = [r for r in runs if r[1].get("ok")]
    return (bad or sorted(both, key=lambda r: r[1]["seconds"] - r[0]["seconds"]) or runs)[0]


def low_priority_kwargs():
    """Popen options for a background job that must not slow the user's apps (user 2026-11-26)."""
    if os.name == "nt":
        flags = 0x00004000 | getattr(subprocess, "CREATE_NO_WINDOW", 0)     # BELOW_NORMAL_PRIORITY_CLASS
        return {"creationflags": flags}
    return {"start_new_session": True, "preexec_fn": lambda: os.nice(10)}
