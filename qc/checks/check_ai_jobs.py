"""Fake new PCs and prove lock ownership without starting AI or timing real hardware."""
import json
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
    for folder in ("main_python", "tools", "apps/voice", "apps/faces"):
        sys.path.insert(0, str(F.CODE / folder))
    import ai_jobs
    import face_ov_bench
    import ov_session
    import ov_whisper
    import resource_hardware as hw
    from bench_lock import timing_lock

    registry = ai_jobs.load_jobs(F.CODE)
    job = registry["jobs"]["stt"]
    face_job = registry["jobs"]["face"]
    t.ok(face_job.get("managed", True) is not False, "face job is managed by the registry", repr(face_job))
    cpu = ("CPU", "Intel Core")
    gpu = ("GPU.0", INTEL_GPU["DeviceName"])
    npu = ("NPU", INTEL_NPU["DeviceName"])
    profiles = hw.load_profiles()
    expected_tiers = {"nvidia": "gpu", "amd": "gpu-other", "amd-apu": "apu", "intel-nuc": "igpu", "cpu": "cpu"}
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
        # the card decides, not the processor's brand (user 2026-12-04): Radeon built-in only = its own kind;
        # a Radeon built-in beside an NVIDIA card = NVIDIA; Intel built-in beside a Radeon card = AMD
        ("Ryzen built-in only", [{"DeviceName": "AMD Radeon(TM) 780M Graphics", "DeviceClass": "DISPLAY"}], "", [], {"amd"}, "amd-apu", []),
        ("AMD processor + NVIDIA", [NVIDIA, {"DeviceName": "AMD Radeon(TM) Graphics", "DeviceClass": "DISPLAY"}], "0", [], {"nvidia", "amd"}, "nvidia", cuda),
        ("Intel + Radeon card", [INTEL_GPU, {"DeviceName": "AMD Radeon RX 7800 XT", "DeviceClass": "DISPLAY"}], "", [], {"intel", "amd"}, "amd", []),
    ]
    for profile_id, profile in profiles.items():
        t.eq(profile["id"], profile_id, profile_id + ": installer ID")
        t.eq(profile["match"]["tier"], expected_tiers[profile_id], profile_id + ": installer tier name")
        t.eq(set(profile["name"]), {"th", "en", "zh", "ja"}, profile_id + ": translated name")
        t.eq(set(profile["description"]), {"th", "en", "zh", "ja"}, profile_id + ": translated description")
        t.eq(set(profile["jobs"]), {"stt", "face_det", "face_embed", "llm"}, profile_id + ": all jobs")

    with tempfile.TemporaryDirectory() as work:
        worker = ai_jobs.AiJobs(lambda _: None, F.CODE)
        job = dict(job, verdict=str(Path(work) / "verdict.json"))
        face_verdict = Path(work) / "face_verdict.json"
        face_job = dict(face_job, verdict=str(face_verdict))
        for name, rows, visible, devices, vendors, wanted_profile, packages in cases:
            adapters = hw.inventory(rows, cuda_visible=visible)
            t.eq({a["vendor"] for a in adapters}, vendors, name + ": detected vendors")
            _, tier = hw.hardware_tier(adapters)
            t.eq(tier, expected_tiers[wanted_profile], name + ": hardware tier matches installer")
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

            ov_ver = "fake" if devices else None
            with patch.object(ai_jobs, "openvino_devices", return_value=(ov_ver, [cpu, *devices])), \
                 patch.object(ov_session, "hardware_key", return_value={"openvino": "fake", "detSize": 320}), \
                 patch.object(ai_jobs, "face_blocker", return_value=""):
                f_status, f_queue = worker.face(face_job, profile, adapters)
            t.eq(f_status.get("openvino", []), devices, name + ": face eligible OpenVINO devices")
            t.eq(bool(f_queue), bool(devices), name + ": face queues bench only when eligible device present")
            t.eq(f_status["device"], "cuda" if "nvidia" in vendors else "default", name + ": face immediate fallback")

        # Face valid verdict vs stale verdict (key mismatch re-queues bench)
        intel_adapters = hw.inventory([INTEL_GPU, INTEL_NPU], cuda_visible="")
        fake_key = {"openvino": "2026.5", "devices": [["GPU.0", "Arc", "1"], ["NPU", "AI Boost", "2"]], "detSize": 320}
        face_verdict.write_text(json.dumps({
            "key": fake_key, "use": {"det": "GPU.0", "rec": "NPU"},
            "reason": "ov:GPU.0+ov:NPU: frees the most", "bar": {"engine": "ort_cpu", "p95": 42.0},
        }), encoding="utf-8")
        with patch.object(ai_jobs, "openvino_devices", return_value=("2026.5", [cpu, gpu, npu])), \
             patch.object(ov_session, "hardware_key", return_value=fake_key):
            f_ok, f_q = worker.face(face_job, profiles["intel-nuc"], intel_adapters)
        t.eq(f_ok["device"], "GPU.0+NPU", "face uses measured det+rec pair")
        t.eq(f_ok["reason"], "measured", "face reports measured verdict")
        t.eq(f_q, [], "valid face verdict queues no benchmark")
        t.ok("42.0 ms" in f_ok.get("detail", ""), "face detail includes measured p95", str(f_ok))

        stale_key = dict(fake_key, detSize=640)
        with patch.object(ai_jobs, "openvino_devices", return_value=("2026.5", [cpu, gpu, npu])), \
             patch.object(ov_session, "hardware_key", return_value=stale_key), \
             patch.object(ai_jobs, "face_blocker", return_value=""):
            f_stale, f_q2 = worker.face(face_job, profiles["intel-nuc"], intel_adapters)
        t.eq(f_stale["reason"], "pending", "changed detSize or driver invalidates face verdict")
        t.ok(bool(f_q2) and f_q2[0][-1] == "auto", "stale face verdict queues face_ov_bench auto", str(f_q2))

        # A fresh install (nobody registered): no benchmark is queued to crash.
        fresh = Path(work) / "fresh" / "MICE_system"
        with patch.object(ai_jobs, "openvino_devices", return_value=("2026.5", [cpu, gpu, npu])), \
             patch.object(ov_session, "hardware_key", return_value=stale_key):
            t.ok("no registered person" in ai_jobs.face_blocker(fresh), "no gallery blocks the face bench",
                 ai_jobs.face_blocker(fresh))
            with patch.object(ai_jobs, "face_blocker", return_value="waiting: x"):
                b_status, b_queue = worker.face(face_job, profiles["intel-nuc"], intel_adapters)
        t.eq(b_queue, [], "a blocked face bench is not queued")
        t.eq(b_status.get("detail"), "waiting: x", "the status says what it waits for")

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

        # Face BenchLock delegates to shared atomic BENCH_LOCK
        face_lock = Path(work) / "FACE_BENCH_LOCK"
        with patch.object(face_ov_bench, "LOCK", face_lock):
            with face_ov_bench.BenchLock():
                t.ok(face_lock.read_text(encoding="utf-8").startswith("face_ov_bench pid="),
                     "face_ov_bench uses shared atomic BENCH_LOCK format", "")
        t.ok(not face_lock.exists(), "face_ov_bench releases BENCH_LOCK on exit", str(face_lock))
