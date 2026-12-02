"""Shared machine budgets for Voice loads, native threads and translation jobs."""
import concurrent.futures
import os
from pathlib import Path
import sys
import threading


class VoiceResources:
    def __init__(self, code):
        code = Path(code)
        shipped = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(shipped / "main_python"))
        from resource_policy import ResourcePolicy
        self.resident = {}
        self.warning = ""
        try:
            self.policy = ResourcePolicy(os.environ.get("MICE_RESOURCE_REGISTRY") or shipped / "config/resource_policy.json",
                                         os.environ.get("MICE_RESOURCE_SETTINGS") or code / ".local/resource_settings.json")
        except (OSError, ValueError, KeyError, TypeError):
            self.policy = None
            self.warning = "อ่านนโยบายประสิทธิภาพไม่ได้ ใช้ CPU แบบประหยัดชั่วคราว"

    def vram(self):
        """The live GPU-memory arbiter (tools/vramplan.py): measures free VRAM when a model loads."""
        arb = self.__dict__.get("_vram")
        if arb is None:
            sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
            import vramplan
            shipped = Path(__file__).resolve().parents[2]
            reg = vramplan.Registry.from_file(shipped / "config" / "vram_models.json",
                                              Path(os.environ.get("MICE_LEARNED_VRAM") or shipped / ".local" / "vram_learned.json"))
            arb = self._vram = vramplan.Arbiter(reg, self._gpu_probe)
        return arb

    def _gpu_probe(self):
        """Total and free VRAM of the GPU we use, right now (None when there is none)."""
        if self.policy is None:
            return None
        snap = self.policy.capabilities.snapshot(force=True)
        from resource_hardware import visible_gpus
        gpus = visible_gpus(snap.get("gpus", []), snap.get("visibleDevices"))
        if not gpus:
            return None
        return {"totalMiB": gpus[0]["totalMiB"], "freeMiB": gpus[0]["freeMiB"]}

    def place(self, key, unload=None):
        """Where this model should load now ('cuda' or 'cpu'), by live free VRAM and priority."""
        try:
            return self.vram().request(key, unload)
        except Exception as exc:                     # noqa: BLE001 - never block a load on the planner itself
            return {"device": "cpu", "evict": [], "why": "GPU planner failed: %s" % exc, "card": None}

    def plan(self, fresh=False):
        if self.policy is not None:
            return self.policy.resolve(snapshot=self.policy.capabilities.snapshot(force=fresh))
        return {"revision":"unavailable", "profile":"fallback", "device":"cpu", "deviceIndex":0,
                "cpuThreads":1, "workers":1, "ramBudgetMiB":None, "gpus":[], "warning":self.warning}

    def admit(self, plan, workload, device="cpu"):
        key = workload + ("Cuda" if device.startswith("cuda") else "Cpu")
        minimum = self.policy.registry["minimumLoadMiB"][key] if self.policy is not None else None
        available = next((g["budgetMiB"] for g in plan["gpus"] if device == "cuda:" + str(g["index"])), None) if device.startswith("cuda") else plan["ramBudgetMiB"]
        if minimum is None or available is None or available < minimum:
            raise MemoryError("หน่วยความจำที่เหลือยังไม่พอหรืออ่านไม่ได้ เลือกโมเดลเล็กลงหรือปรับหน่วยความจำสำรอง")

    def cpu_options(self, plan, estimated_mib=None):
        self.admit(plan, "llm")
        # Only CPU is eligible. Accelerate must reject a model that cannot fit;
        # no unrestricted CPU/GPU allocation or disk offload fallback.
        if estimated_mib is not None and estimated_mib * self.policy.registry["loadHeadroom"] > plan["ramBudgetMiB"]:
            raise MemoryError("โมเดลที่เลือกใหญ่กว่างบ RAM เลือกโมเดลเล็กลงหรือปรับหน่วยความจำสำรอง")
        return {"device_map":{"":"cpu"}, "max_memory":{"cpu":str(plan["ramBudgetMiB"])+"MiB"}}

    def cpu_load(self, model, factory, config_factory, torch, plan):
        self.admit(plan, "llm")
        from accelerate import init_empty_weights
        configuration = config_factory.from_pretrained(model, trust_remote_code=True)
        with init_empty_weights(include_buffers=True):
            empty = factory.from_config(configuration, torch_dtype=torch.float32, trust_remote_code=True)
        tensors = list(empty.parameters()) + list(empty.buffers())
        estimate = sum(p.numel() * p.element_size() for p in tensors) / 1048576
        options = self.cpu_options(plan, estimate)
        del empty, tensors
        return factory.from_pretrained(model, torch_dtype=torch.float32, low_cpu_mem_usage=True,
                                       trust_remote_code=True, **options)

    def whisper(self, model, factory, force_cpu=False, unload=None):
        plan = self.plan(fresh=True)
        if plan["device"] == "cuda":
            plan = self.verify_gpus(plan, self._stt_cuda_runtime())
        attempts = [("cpu", "int8")]
        free_before = None
        if not force_cpu and plan["device"] == "cuda":
            placed = self.place("stt:" + model, unload)       # live free VRAM + priority, no fixed tiers
            plan = {**plan, "vramPlan": placed["why"]}
            if placed["device"] == "cuda":
                attempts = [("cuda", "float16")] + attempts
                free_before = (placed.get("card") or {}).get("freeMiB")
        error = None
        if attempts[0][0] == "cpu" and not force_cpu:
            ov = self._openvino_whisper(model, plan)
            if ov is not None:
                return ov
        for device, compute in attempts:
            try:
                selected_device = "cuda:" + str(plan["deviceIndex"]) if device != "cpu" else "cpu"
                if device == "cpu":
                    self.admit(plan, "stt", selected_device)
                loaded = factory(model, device=device, compute_type=compute,
                                 cpu_threads=plan["cpuThreads"], num_workers=plan["workers"],
                                 device_index=plan["deviceIndex"] if device != "cpu" else 0)
                actual = getattr(getattr(loaded, "model", None), "device", device)
                self.mark("stt:" + model, plan, str(actual), compute)
                self.vram().loaded("stt:" + model, "cuda" if device != "cpu" else "cpu", unload, free_before)
                return loaded
            except Exception as exc:
                error = exc
                if device != "cpu":
                    self.vram().released("stt:" + model)      # the GPU load failed: give its reserved room back
        raise error

    def _openvino_whisper(self, model, plan):
        """The CPU path's stand-in on an Intel built-in GPU/NPU, only where this PC measured it as good.

        apps/voice/ov_whisper.py (NUC test 2026-12-02). No verdict yet: start the one-time
        measurement in the background and hear on the CPU meanwhile. Any failure = CPU.
        """
        try:
            import ov_whisper
            got = ov_whisper.choice(model)
            if got is None:
                ov_whisper.maybe_measure(model)
                return None
            loaded = ov_whisper.OvWhisper(model, got["device"], got.get("beams", 5))
            self.mark("stt:" + model, plan, "openvino:" + got["device"], ov_whisper.load_config().get("weightFormat", ""))
            return loaded
        except Exception as exc:                     # noqa: BLE001 - the CPU path still hears
            try:
                ov_whisper.log("stt %s: OpenVINO not used (%s: %s)" % (model, exc.__class__.__name__, exc))
            except Exception:                        # noqa: BLE001
                pass
            return None

    def torch_plan(self, torch):
        plan = self.plan(fresh=True)
        if not hasattr(self, "_torch_applied"):
            torch.set_num_threads(plan["cpuThreads"])
            try:
                torch.set_num_interop_threads(plan["workers"])
            except RuntimeError:
                pass
            self._torch_applied = {"threads":torch.get_num_threads(), "interop":torch.get_num_interop_threads()}
        applied = self._torch_applied
        plan = {**plan, "torchThreads":applied["threads"], "torchInteropThreads":applied["interop"],
                "restartRequired":applied["threads"] != plan["cpuThreads"] or applied["interop"] != plan["workers"]}
        plan = self.verify_gpus(plan, torch.cuda)
        memory = {g["index"]:str(g["budgetMiB"])+"MiB" for g in plan["gpus"]}
        if plan["ramBudgetMiB"] is not None:
            memory["cpu"] = str(max(1, plan["ramBudgetMiB"]))+"MiB"
        return plan, memory

    def _stt_cuda_runtime(self):
        """The CUDA probe for Whisper. Whisper runs on CTranslate2, not torch.

        PC 2026-11-25: this PC's torch is the CPU-only build (2.15.0+cpu), so
        torch.cuda said "no GPU" and ALL THREE Whisper models loaded on CPU
        int8 (~3 GB RAM, slow) while CTranslate2 saw the RTX 5070 Ti fine
        (get_cuda_device_count() == 1). Ask the runtime that will really run
        the model. None = no torch verdict, verify_gpus then trusts a single
        physical GPU. A torch with working CUDA keeps its UUID checks.
        """
        torch = sys.modules.get("torch")
        cuda = getattr(torch, "cuda", None)
        try:
            if cuda is not None and cuda.is_available():
                return cuda
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                return None
        except Exception:
            pass
        return cuda

    def verify_gpus(self, plan, cuda):
        valid = []
        if cuda is None:
            # One physical GPU has no ordering ambiguity. For multiple GPUs,
            # require runtime UUID verification rather than guessing an index.
            valid = plan["gpus"] if plan.get("hardwareGpuCount", 1) == 1 else []
        else:
            try:
                if cuda.is_available():
                    devices = []
                    for i in range(cuda.device_count()):
                        uuid = str(getattr(cuda.get_device_properties(i), "uuid", "")).lower().replace("gpu-", "").replace("-", "")
                        devices.append((i, uuid))
                    for g in plan["gpus"]:
                        wanted = g.get("uuid", "").lower().replace("gpu-", "").replace("-", "")
                        matches = [i for i,uuid in devices if uuid and wanted and uuid == wanted]
                        if len(matches) == 1:
                            valid.append({**g,"index":matches[0]})
                        elif plan.get("hardwareGpuCount", 1) == 1 and len(devices) == 1:
                            valid.append({**g,"index":0})
            except (AttributeError, RuntimeError):
                valid = []
        updated = {**plan,"gpus":valid,"device":"cuda" if valid and plan["device"] == "cuda" else "cpu"}
        if valid: updated["deviceIndex"] = valid[0]["index"]
        elif plan["device"] == "cuda": updated["warning"] = "ยืนยัน GPU ที่พร้อมใช้ไม่ได้ จึงใช้ CPU"
        return updated

    def pick_device(self, plan, requested):
        if requested == "cpu" or plan["device"] != "cuda":
            return "cpu"
        if requested.startswith("cuda:"):
            if any(requested == "cuda:"+str(g["index"]) for g in plan["gpus"]):
                return requested
            return "cpu"
        return "cuda:"+str(plan["deviceIndex"])

    def records_lock(self):
        return self.__dict__.setdefault("_record_lock", threading.RLock())

    def mark(self, key, plan, device, compute=""):
        with self.records_lock():
            self.resident[key] = {**plan, "actualDevice":device, "compute":compute}

    def drop(self, kind):
        try:
            for k in [k for k in self.resident if k.startswith(kind + ":")]:
                self.vram().released(k)
        except Exception:                            # noqa: BLE001
            pass
        with self.records_lock():
            self.resident = {k:v for k,v in self.resident.items() if not k.startswith(kind+":")}

    def status(self):
        requested = self.policy.store.read() if self.policy is not None else {"revision":"unavailable", "settings":{}, "warning":self.warning}
        with self.records_lock():
            loaded = dict(self.resident)
        pending = any(p["revision"] != requested["revision"] or p.get("restartRequired") for p in loaded.values())
        jobs = getattr(self, "_jobs_plan", None)
        if jobs and jobs["revision"] != requested["revision"]: pending = True
        return {"requestedRevision":requested["revision"], "requested":requested["settings"], "loaded":loaded,
                "translationPool":jobs, "pending":bool(pending), "warning":requested["warning"],
                "notice":"ค่ามีผลเมื่อโหลดโมเดลครั้งถัดไป เธรดและงานแปลที่เปิดแล้วต้องเปิดตัวช่วยเสียงใหม่"}

    def map(self, function, items):
        # One item is run right here, on the caller's own request thread: it used to
        # wait in this FIFO pool (workers=1 on the light profile) BEFORE reaching the
        # priority gate, so a live job queued behind background ones and the gate
        # never saw a queue (measured 2026-11-25: gate wait 0 ms, caller wait ~3 s).
        items = list(items)
        if len(items) <= 1:
            return [function(i) for i in items]
        # One shared pool across HTTP requests; callers never nest this pool.
        lock = self.__dict__.setdefault("_jobs_lock", threading.Lock())
        with lock:
            if not hasattr(self, "_jobs"):
                self._jobs_plan = self.plan()
                self._jobs = concurrent.futures.ThreadPoolExecutor(max_workers=self._jobs_plan["workers"])
            pool = self._jobs
        return list(pool.map(function, items))

    def clear(self):
        with self.records_lock():
            self.resident.clear()
