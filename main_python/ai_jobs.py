"""Choose optional AI runtimes and queue first-run measurements after Hub startup."""
import json
import os
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from importlib.util import find_spec
from pathlib import Path

from resource_hardware import inventory, load_profiles, openvino_devices, suggest_profile

ROOT = Path(__file__).resolve().parents[1]
STATUS = ".local/ai_jobs_status.json"


def load_jobs(root=ROOT):
    return json.loads((Path(root) / "config/ai_jobs.json").read_text(encoding="utf-8"))


def openvino_stt_candidates(profiles):
    """OpenVINO candidates for the manual benchmark and on-device verdict reader."""
    return [candidate for profile in profiles.values() if "openvino" in profile["runtimes"]
            for candidate in profile["jobs"]["stt"]]


def command(root, job, model=""):
    script, *args = job["command"]
    return [sys.executable, str(root / script), *(arg.format(model=model) for arg in args)]


def face_blocker(root):
    """Why the face measurement cannot run here yet, or "". It crashed every 5 minutes on a fresh install."""
    root = Path(root)
    friend = Path(os.environ.get("FACE_REGONIZE") or root.parent / "Face_Regonize")
    db = next((p for p in (friend / "backend/database/app.db", friend / "database/app.db") if p.is_file()), None)
    people = 0
    if db:
        try:
            with closing(sqlite3.connect(str(db))) as c:
                people = c.execute("select count(*) from person where embedding is not null").fetchone()[0]
        except sqlite3.Error:
            pass
    if not people:
        return "waiting: no registered person in Reconize yet"
    if find_spec("insightface") is None:
        return "waiting: this Python has no insightface"
    return ""


def read_status(root):
    try:
        return json.loads((Path(root) / STATUS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class AiJobs:
    """One queue per supervisor. Benchmark entry points own the PC-wide timing lock."""

    def __init__(self, log, root=ROOT):
        self.root = Path(root)
        self.log = log

    def stt(self, job, profile):
        import ov_whisper

        candidates = profile["jobs"]["stt"]
        if any(candidate["device"] == "cuda" for candidate in candidates):
            return {"device": "cuda", "reason": "hardware"}, []
        if not candidates:
            return {"device": job["fallback"], "reason": "fallback"}, []
        cfg = ov_whisper.load_config(self.root / job["config"])
        version, devices = openvino_devices()
        wanted = {candidate["device"] for candidate in candidates}
        available = [
            (device, name) for device, name in devices
            if device.split(".")[0] in wanted and ov_whisper.usable(cfg, device, name)
        ]
        status = {"device": job["fallback"], "reason": "fallback",
                  "openvino": available, "version": version}
        queue = []
        verdicts = ov_whisper.Verdicts(self.root / job["verdict"])
        for model in cfg["models"]:
            row = verdicts.get(model) or {}
            valid = bool(row) and row.get("key") == ov_whisper.key(cfg, model, version, devices)
            picked = ov_whisper.choice(model, cfg, verdicts, lambda: (version, devices)) if valid else None
            if valid and "choice" in row and (not row["choice"] or picked):
                status.update(device=picked["device"] if picked else job["fallback"], reason="measured")
                metrics = [row.get("bar", {}), *row.get("tried", [])]
                p95s = [f"{m.get('device', 'CPU')} p95 {m['p95Seconds']:.3f} s"
                        for m in metrics if "p95Seconds" in m]
                status.update(detail=" / ".join([row.get("why", ""), *p95s]).strip(" /"), model=model)
            elif available:
                retry = float(cfg.get("retryHours", 6)) * 3600
                if not valid or time.time() - float(row.get("startedAt") or 0) >= retry:
                    queue.append(command(self.root, job, model))
                status.update(reason="pending")
                if valid and row.get("why"):
                    status.update(detail=row["why"])
        return status, queue

    def face(self, job, profile, adapters):
        import ov_session

        fallback = "cuda" if any(a["vendor"] == "nvidia" for a in adapters) else job["fallback"]
        reason_default = "hardware" if fallback == "cuda" else "fallback"
        candidates = (*profile["jobs"].get("face_det", []), *profile["jobs"].get("face_embed", []))
        wanted = {c.split(".")[0] for c in candidates if c not in ("partner-default", "CUDA", "CPU")}
        if not wanted:
            return {"device": fallback, "reason": reason_default}, []
        cfg = ov_session.load_config(self.root / job["config"])
        det_size = int(cfg.get("detSize", 320))
        version, devices = openvino_devices()
        available = [
            (device, name) for device, name in devices
            if device.split(".")[0] in wanted and "NVIDIA" not in name.upper()
        ]
        status = {"device": fallback, "reason": reason_default,
                  "openvino": available, "version": version}
        try:
            row = json.loads((self.root / job["verdict"]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            row = {}
        hw_key = ov_session.hardware_key(det_size) if version else {}
        valid = bool(row) and bool(hw_key) and row.get("key") == hw_key
        if valid and "use" in row:
            use = row.get("use") or {}
            det_d, rec_d = use.get("det"), use.get("rec")
            if det_d or rec_d:
                device = det_d if det_d == rec_d else "+".join(d for d in (det_d, rec_d) if d)
            else:
                device = fallback
            bar = row.get("bar") or {}
            p95s = [f"{bar.get('engine', 'bar')} p95 {bar['p95']:.1f} ms"] if "p95" in bar else []
            detail = " / ".join([row.get("reason", ""), *p95s]).strip(" /")
            status.update(device=device, reason="measured", detail=detail)
            return status, []
        if available:
            blocked = face_blocker(self.root)
            if blocked:
                status.update(detail=blocked)
                return status, []
            status.update(reason="pending")
            return status, [command(self.root, job)]
        return status, []

    def llm(self, job, adapters):
        import ollama_backend
        import ollama_serve

        backend = ollama_backend.Backend(
            ollama_serve.hw_table(), [a for a in adapters if a["kind"] == "gpu"],
            state_path=self.root / job["verdict"], model=ollama_serve.bench_model(),
        )
        config = ollama_serve.load()
        got = backend.choose(config.get("gpuBackend") or "auto")
        saved = backend.saved() if got["choice"] in ("cpu", "gpu") and not got["bench"] else None
        reason = "pending" if got["bench"] else "measured" if saved else "hardware"
        queue = [command(self.root, job)] if got["bench"] and backend.version() else []
        return {"device": got["choice"], "reason": reason, "detail": got["why"]}, queue

    def plan(self, registry):
        adapters = inventory()
        profiles = load_profiles(self.root / "config/hardware_profiles.json")
        profile_id = suggest_profile(adapters, profiles)
        jobs, queue = {}, []
        for name, job in registry["jobs"].items():
            if job.get("managed", True) is False:
                jobs[name] = {"device": job["fallback"], "reason": "partner"}
                continue
            try:
                if name == "stt":
                    status, commands = self.stt(job, profiles[profile_id])
                elif name == "face":
                    status, commands = self.face(job, profiles[profile_id], adapters)
                else:
                    status, commands = self.llm(job, adapters)
            except (OSError, ValueError, KeyError, ImportError) as exc:
                status, commands = {"device": job["fallback"], "reason": "unavailable", "detail": str(exc)}, []
            jobs[name] = status
            queue.extend(commands)
        return {"jobs": jobs, "adapters": adapters, "profile": profile_id}, queue

    def run(self, stop):
        sys.path.insert(0, str(self.root / "tools"))
        sys.path.insert(0, str(self.root / "apps/voice"))
        sys.path.insert(0, str(self.root / "apps/faces"))
        try:
            registry = load_jobs(self.root)
        except (OSError, ValueError) as exc:
            self.log(f"AI devices: {exc}")
            return
        from ov_whisper import low_priority_kwargs

        flags = low_priority_kwargs() if os.name == "nt" else {}
        prefix = [] if os.name == "nt" else ["nice", "-n", "10"]

        first = True
        while not stop.is_set():
            try:
                registry = load_jobs(self.root)
                status, queue = self.plan(registry)
                target = self.root / STATUS
                target.parent.mkdir(parents=True, exist_ok=True)
                pending = target.with_suffix(".tmp")
                pending.write_text(json.dumps(status), encoding="utf-8")
                pending.replace(target)
                if stop.wait(registry["startDelaySeconds"] if first else 0):
                    return
                first = False
                for args in queue:
                    if stop.is_set():
                        return
                    self.log(f"AI measurement: {Path(args[1]).name}")
                    subprocess.run(prefix + args, cwd=self.root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, creationflags=flags.get("creationflags", 0))
                if queue:
                    status, _ = self.plan(registry)
                    pending.write_text(json.dumps(status), encoding="utf-8")
                    pending.replace(target)
            except (OSError, ValueError) as exc:
                self.log(f"AI devices: {exc}")
            stop.wait(registry["refreshSeconds"])
