"""Fake new PCs and prove lock ownership without starting AI or timing real hardware."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "hub"
TITLE = "AI jobs detect only usable hardware and serialize measurements"
SLOW = False

INTEL_GPU = {"DeviceName": "Intel(R) Arc Graphics", "DeviceClass": "DISPLAY", "DriverVersion": "1"}
INTEL_NPU = {"DeviceName": "Intel(R) AI Boost", "DeviceClass": "ComputeAccelerator", "DriverVersion": "2"}
NVIDIA = {"DeviceName": "NVIDIA GeForce RTX", "DeviceClass": "DISPLAY", "DriverVersion": "3"}


def run(t):
    for folder in ("main_python", "tools", "apps/voice"):
        sys.path.insert(0, str(F.CODE / folder))
    import ai_jobs
    import ov_whisper
    import resource_hardware as hw
    from bench_lock import timing_lock

    registry = ai_jobs.load_jobs(F.CODE)
    job = registry["jobs"]["stt"]
    cpu = ("CPU", "Intel Core")
    gpu = ("GPU.0", INTEL_GPU["DeviceName"])
    npu = ("NPU", INTEL_NPU["DeviceName"])
    intel = registry["runtimes"]["openvino"]["packages"]
    cuda = registry["runtimes"]["cuda"]["packages"]
    cases = [
        ("CUDA hidden", [NVIDIA, INTEL_GPU, INTEL_NPU], "-1", [gpu, npu], {"intel"}, intel),
        ("NPU hidden", [NVIDIA, INTEL_GPU], "0", [gpu], {"nvidia", "intel"}, cuda + intel),
        ("iGPU hidden", [INTEL_NPU], "", [npu], {"intel"}, intel),
        ("CPU only", [], "", [], set(), []),
    ]
    with tempfile.TemporaryDirectory() as work:
        worker = ai_jobs.AiJobs(lambda _: None, F.CODE)
        job = dict(job, verdict=str(Path(work) / "verdict.json"))
        for name, rows, visible, devices, vendors, packages in cases:
            adapters = hw.inventory(rows, cuda_visible=visible)
            t.eq({a["vendor"] for a in adapters}, vendors, name + ": detected vendors")
            t.eq(ai_jobs.runtime_packages(registry, adapters), packages, name + ": exact runtime packages")
            with patch.object(ai_jobs, "openvino_devices", return_value=("fake", [cpu, *devices])):
                status, queue = worker.stt(job, adapters)
            t.eq(status["openvino"], devices, name + ": eligible OpenVINO devices")
            t.eq(bool(queue), bool(devices), name + ": queue measurement only for an eligible device")
            t.eq(status["device"], "cuda" if "nvidia" in vendors else "cpu", name + ": immediate fallback")

        cfg = ov_whisper.load_config()
        model = next(iter(cfg["models"]))
        with patch.object(ov_whisper, "driver_identity", return_value=["cpu", [("gpu", gpu[1], "1")]]):
            before = ov_whisper.key(cfg, model, "fake", [gpu])
        with patch.object(ov_whisper, "driver_identity", return_value=["cpu", [("gpu", gpu[1], "2")]]):
            after = ov_whisper.key(cfg, model, "fake", [gpu])
        t.ok(before != after, "driver-only changes invalidate speech verdict", str(after))
        next_model = dict(cfg, models={model: dict(cfg["models"][model], revision="new")})
        t.ok(ov_whisper.key(cfg, model, "fake", [gpu]) != ov_whisper.key(next_model, model, "fake", [gpu]),
             "model revision invalidates speech verdict", model)

        lock = Path(work) / "BENCH_LOCK"
        lock.write_text("other benchmark", encoding="utf-8")
        os.utime(lock, (0, 0))
        waited = []

        def release_other(delay):
            waited.append(lock.read_text(encoding="utf-8"))
            lock.unlink()

        try:
            with timing_lock("fake AI measurement", path=lock, sleep=release_other):
                t.ok(lock.read_text(encoding="utf-8").startswith("fake AI measurement pid="),
                     "lock names owner and time before measurement", "")
                raise RuntimeError("simulated measurement failure")
        except RuntimeError:
            pass
        t.eq(waited, ["other benchmark"], "old lock is respected, never reclaimed")
        t.ok(not lock.exists(), "owned lock is removed on failure", str(lock))
