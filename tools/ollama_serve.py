"""Start the local Ollama with the settings in config/local_ai.json.

    python tools/ollama_serve.py            start it (foreground)
    python tools/ollama_serve.py --show     print the environment it would use
    python tools/ollama_serve.py --kv q8_0  one-off override (also --flash 0/1)
    python tools/ollama_serve.py --bench    built-in GPU vs CPU: measure, keep the faster (exit 0)

This PC's own settings: .local/local_ai.json over config/local_ai.json. Ollama itself:
.local/ollama/ollama.exe when the installer put one there, else the one on PATH.

Why a script: KV-cache type and flash attention are Ollama SERVER settings
(OLLAMA_KV_CACHE_TYPE, OLLAMA_FLASH_ATTENTION); nothing a request can set.
"""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from registry import strip_jsonc

KV_TYPES = ("f16", "q8_0", "q4_0")


LOCAL = ROOT / ".local" / "local_ai.json"


def load(path=None, local=LOCAL):
    """config/local_ai.json, with this PC's own .local/local_ai.json over it (git-ignored;
    the installer writes e.g. modelsDir there: a fresh PC has no D: drive)."""
    p = Path(path) if path else ROOT / "config" / "local_ai.json"
    cfg = json.loads(strip_jsonc(p.read_text(encoding="utf-8")))
    if path is None and local and Path(local).is_file():
        cfg.update(json.loads(strip_jsonc(Path(local).read_text(encoding="utf-8"))))
    return cfg


def hw_table():
    sys.path.insert(0, str(ROOT / "main_python"))
    from resource_hardware import load_vendors
    return load_vendors()


def backend(cfg):
    """tools/ollama_backend.Backend for this PC (adapters + config/gpu_vendors.json)."""
    sys.path.insert(0, str(ROOT / "main_python"))
    import resource_hardware as hw
    import ollama_backend
    table = hw_table()
    return ollama_backend.Backend(table, [a for a in hw.inventory(table=table) if a["kind"] == "gpu"],
                                  model=bench_model())


def _choice(cfg):
    """{env, choice, why, bench}: which chip Ollama uses. `gpuBackend` in config/local_ai.json:
    "auto" (default: NVIDIA = CUDA, separate AMD/Intel = Vulkan, built-in GPU = measured
    against the CPU, see tools/ollama_backend.py), "off" (leave Ollama alone), or a vendor id."""
    return backend(cfg).choose(cfg.get("gpuBackend") or "auto")


def _vendor_env(cfg):
    """Extra Ollama environment for the chosen chip (see _choice)."""
    return _choice(cfg)["env"]


def server_env(cfg, base=None, *, backend_env=None):
    """The environment variables Ollama is started with. Raises on a bad value."""
    kv = str(cfg.get("kvCache", "f16"))
    if kv not in KV_TYPES:
        raise ValueError("kvCache must be one of %s, got %r" % (", ".join(KV_TYPES), kv))
    flash = bool(cfg.get("flashAttention", False))
    if kv != "f16" and not flash:
        raise ValueError("kvCache %s needs flashAttention true (Ollama ignores it otherwise)" % kv)
    env = dict(os.environ if base is None else base)
    for k in ("OLLAMA_KV_CACHE_TYPE", "OLLAMA_FLASH_ATTENTION", "OLLAMA_KEEP_ALIVE", "OLLAMA_NUM_PARALLEL"):
        env.pop(k, None)
    if cfg.get("host"):
        env["OLLAMA_HOST"] = cfg["host"]
    if cfg.get("modelsDir"):
        env["OLLAMA_MODELS"] = cfg["modelsDir"]
    env["OLLAMA_FLASH_ATTENTION"] = "1" if flash else "0"
    env.update(_vendor_env(cfg) if backend_env is None else backend_env)
    # Ollama unloads a model after 5 idle minutes; the next question then pays the
    # whole reload (a 3.2 GB model from disk). keepAlive keeps it in memory.
    keep = cfg.get("keepAlive")
    if keep is not None:
        if not re.fullmatch(r"-1|\d+[smh]?", str(keep)):
            raise ValueError("keepAlive must be like 30m, 1h, 90s or -1 (forever), got %r" % (keep,))
        env["OLLAMA_KEEP_ALIVE"] = str(keep)
    # One voice question at a time (Brain holds one lock): extra slots only cost VRAM.
    if cfg.get("numParallel"):
        env["OLLAMA_NUM_PARALLEL"] = str(int(cfg["numParallel"]))
    if kv != "f16":
        env["OLLAMA_KV_CACHE_TYPE"] = kv
    return env


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--kv", choices=KV_TYPES)
    ap.add_argument("--flash", choices=("0", "1"))
    ap.add_argument("--bench", action="store_true", help="measure built-in GPU vs CPU once, save the faster")
    ap.add_argument("--delay", type=float, default=0, help="seconds to wait before --bench")
    a = ap.parse_args(argv)
    cfg = load(a.config)
    if a.kv:
        cfg["kvCache"] = a.kv
    if a.flash:
        cfg["flashAttention"] = a.flash == "1"
    if a.bench:
        return bench(cfg, a.delay)
    b = backend(cfg)
    got = b.choose(cfg.get("gpuBackend") or "auto")
    env = server_env(cfg, backend_env=got["env"])
    keys = ("OLLAMA_HOST", "OLLAMA_MODELS", "OLLAMA_FLASH_ATTENTION", "OLLAMA_KV_CACHE_TYPE",
            "OLLAMA_KEEP_ALIVE", "OLLAMA_NUM_PARALLEL", "OLLAMA_VULKAN", "OLLAMA_IGPU_ENABLE", "OLLAMA_LLM_LIBRARY")
    if a.show:
        for k in keys:
            print("%s=%s" % (k, env.get(k, "(unset)")))
        return 0
    b.log("start: %s (%s)" % (got["choice"], got["why"]))
    import ollama_backend
    if got["bench"] and os.environ.get("MICE_AI_JOBS_MANAGED") != "1":
        # Measure in the background, low priority, after a quiet minute: the first question
        # is not slowed, and the result applies from the next start.
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--bench", "--delay", "60"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **ollama_backend.low_priority_kwargs())
    return subprocess.call([ollama_backend.exe(), "serve"], env=ollama_backend.with_exe_path(env),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def bench_model():
    """The model the Voice asks this Ollama (config/voice_providers.json, one source)."""
    reg = json.loads(strip_jsonc((ROOT / "config" / "voice_providers.json").read_text(encoding="utf-8")))
    return reg["providers"]["ollama"]["jobs"]["think"]["model"]


def bench(cfg, delay=0):
    """Built-in GPU vs CPU, one timed answer each; saves the faster (tools/ollama_backend.py)."""
    import ollama_backend
    time.sleep(max(0, delay))
    from bench_lock import timing_lock

    with timing_lock("ollama_serve"):
        return measure_backend(cfg)


def measure_backend(cfg):
    import ollama_backend

    b = backend(cfg)
    if not b.choose(cfg.get("gpuBackend") or "auto")["bench"]:
        return 0
    gpu = next((a for a in b.adapters if a["ollamaEnv"] and a.get("integrated")), None)
    if gpu is None or any(a["cudaRuntime"] for a in b.adapters):
        b.log("bench: nothing to compare (no built-in-only GPU)")
        return 0
    base = server_env(cfg, backend_env={})
    for k in ("OLLAMA_HOST", "OLLAMA_LLM_LIBRARY", "OLLAMA_IGPU_ENABLE", "OLLAMA_VULKAN"):
        base.pop(k, None)
    model = bench_model()
    g = ollama_backend.measure(dict(base, **gpu["ollamaEnv"], **b.table.get("integratedEnv", {})), model)
    c = ollama_backend.measure(dict(base, **b.table.get("cpuEnv", {})), model)
    result = b.decide(g, c)
    b.save(result)
    b.log("bench: %s (applies from the next Ollama start)" % result["why"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
