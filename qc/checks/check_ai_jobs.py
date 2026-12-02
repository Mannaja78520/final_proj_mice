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
    profiles = hw.load_profiles()
    intel = ["openvino==2026.5.0", "openvino-genai==2026.5.0.0", "openvino-tokenizers==2026.5.0.0"]
    cuda = ["nvidia-cublas-cu12", "nvidia-cudnn-cu12"]
    cases = [
        ("CUDA hidden", [NVIDIA, INTEL_GPU, INTEL_NPU], "-1", [gpu, npu], {"intel"}, "intel-nuc", intel),
        ("NPU hidden", [INTEL_GPU], "0", [gpu], {"intel"}, "intel-nuc", intel),
        ("iGPU hidden", [INTEL_NPU], "", [npu], {"intel"}, "intel-nuc", intel),
        ("CPU only", [], "", [], set(), "cpu", []),
        ("NVIDIA PC", [NVIDIA, INTEL_GPU], "0", [], {"nvidia", "intel"}, "nvidia", cuda),
        ("AMD PC", [{"DeviceName": "AMD Radeon RX 7800 XT", "DeviceClass": "DISPLAY"}],
         "", [], {"amd"}, "amd", []),
    ]
    for profile_id, profile in profiles.items():
        t.eq(profile["id"], profile_id, profile_id + ": installer ID")
        t.eq(set(profile["name"]), {"th", "en", "zh", "ja"}, profile_id + ": translated name")
        t.eq(set(profile["description"]), {"th", "en", "zh", "ja"}, profile_id + ": translated description")
        t.eq(set(profile["jobs"]), {"stt", "face_det", "face_embed", "llm"}, profile_id + ": all jobs")

    with tempfile.TemporaryDirectory() as work:
        worker = ai_jobs.AiJobs(lambda _: None, F.CODE)
        job = dict(job, verdict=str(Path(work) / "verdict.json"))
        for name, rows, visible, devices, vendors, wanted_profile, packages in cases:
            adapters = hw.inventory(rows, cuda_visible=visible)
            t.eq({a["vendor"] for a in adapters}, vendors, name + ": detected vendors")
            profile_id = hw.suggest_profile(adapters, profiles)
            t.eq(profile_id, wanted_profile, name + ": suggested installer profile")
            profile = profiles[profile_id]
            t.eq(profile["pipExtras"], packages, name + ": exact runtime packages")
            with patch.object(ai_jobs, "openvino_devices", return_value=("fake", [cpu, *devices])) as probe:
                status, queue = worker.stt(job, profile)
            t.eq(status.get("openvino", []), devices, name + ": eligible OpenVINO devices")
            t.eq(probe.called, bool(devices), name + ": no OpenVINO probe on an unsupported profile")
            t.eq(bool(queue), bool(devices), name + ": queue measurement only for an eligible device")
            t.eq(status["device"], "cuda" if "nvidia" in vendors else "cpu", name + ": immediate fallback")

        cfg = ov_whisper.load_config()
        model = next(iter(cfg["models"]))
        with patch.object(ov_whisper, "driver_identity", return_value=["cpu", [("gpu", gpu[1], "1")]]):
            before = ov_whisper.key(cfg, model, "fake", [gpu])
        with patch.object(ov_whisper, "driver_identity", return_value=["cpu", [("gpu", gpu[1], "2")]]):
            after = ov_whisper.key(cfg, model, "fake", [gpu])
            next_model = dict(cfg, models={model: dict(cfg["models"][model], revision="new")})
            t.ok(after != ov_whisper.key(next_model, model, "fake", [gpu]),
                 "model revision invalidates speech verdict", model)
        t.ok(before != after, "driver-only changes invalidate speech verdict", str(after))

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
