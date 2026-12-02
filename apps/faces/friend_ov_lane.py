"""Opt-in OpenVINO live pool and StagedPipeline bridge for Face_Regonize's engine.py.

Why (handoff/tasks/friend-ov-lane-1202.md, 2026-12-02): Face_Regonize's LIVE lane uses ONE
FaceAnalysis app + ONE lock for all cameras (and init_live_lane falls to shared mode when the
provider is not CUDA/CPU). This module provides two opt-in modes (OFF by default) without
duplicating apps/faces/ov_pipeline.py:
- "pool": LiveAppPool spreads concurrent live frames across the primary live app + a second
  OpenVINO lane (each with its own lock, chosen by whichever is free).
- "pipeline": PipelineBridge wraps ov_pipeline.StagedPipeline (detect -> align -> embed -> match)
  for synchronous engine.detect_faces() callers.
Data: config/face_openvino.json ("liveLane", "pipeline", "detSize", "cacheFolder").
"""
import os
import queue
import threading
import time
from contextlib import contextmanager

import numpy as np

try:
    from . import ov_pipeline, ov_session
except ImportError:
    import ov_pipeline
    import ov_session

_TRUTHY = ("1", "true", "on", "yes")
_VALID_MODES = ("off", "pool", "pipeline")


def _is_truthy(val):
    return str(val or "").strip().lower() in _TRUTHY


def resolve_mode(cfg=None, env=None):
    """Return 'off', 'pool', or 'pipeline'. Always 'off' unless explicitly opted in."""
    cfg = cfg if cfg is not None else ov_session.load_config()
    env = os.environ if env is None else env
    raw = str(env.get("FACE_OV_LIVE_MODE", "")).strip().lower()
    if raw:
        return raw if raw in _VALID_MODES else "off"
    if _is_truthy(env.get("FACE_OV_PIPELINE", "")):
        return "pipeline"
    if _is_truthy(env.get("FACE_OV_LIVE_POOL", "")):
        return "pool"
    lcfg = cfg.get("liveLane", {})
    if lcfg.get("enabled", False):
        mode = str(lcfg.get("mode", "pool")).strip().lower()
        return mode if mode in _VALID_MODES else "off"
    if cfg.get("pipeline", {}).get("enabled", False):
        return "pipeline"
    return "off"


def parse_second_lane(cfg=None, env=None):
    """Return {'det': device, 'rec': device} for the second OpenVINO lane."""
    cfg = cfg if cfg is not None else ov_session.load_config()
    env = os.environ if env is None else env
    raw = str(env.get("FACE_OV_SECOND_LANE", "")).strip()
    if raw:
        parsed = dict(p.split("=", 1) for p in raw.split(",") if "=" in p)
        if "det" in parsed and "rec" in parsed:
            return {"det": parsed["det"].strip(), "rec": parsed["rec"].strip()}
    lane = cfg.get("liveLane", {}).get("secondLane", {})
    return {"det": str(lane.get("det", "GPU.0")), "rec": str(lane.get("rec", "NPU"))}


class OVFaceApp:
    """Lightweight FaceAnalysis-compatible wrapper backed by OpenVINO sessions."""

    def __init__(self, det_model, rec_model, label="ov"):
        self.det_model = det_model
        self.models = {"recognition": rec_model}
        self.label = str(label)


def build_ov_app(base_app, det_device, rec_device, det_size=(320, 320), cache_dir=None, core=None):
    """Build a second OpenVINO FaceAnalysis-compatible app using base_app's ONNX model files."""
    import openvino as ov
    from insightface.model_zoo.arcface_onnx import ArcFaceONNX
    from insightface.model_zoo.retinaface import RetinaFace

    files = ov_session.model_files(base_app)
    core = core or ov.Core()
    rec_size = tuple(base_app.models["recognition"].input_size)

    det_sess = ov_session.OVSession(files["det"], det_device, cache_dir, size=det_size, core=core)
    det_model = RetinaFace(model_file=str(files["det"]), session=det_sess)
    det_model.prepare(ctx_id=-1, input_size=det_size)

    rec_sess = ov_session.OVSession(files["rec"], rec_device, cache_dir, size=rec_size, core=core)
    rec_model = ArcFaceONNX(model_file=str(files["rec"]), session=rec_sess)
    rec_model.prepare(ctx_id=-1)

    det_model.detect(np.zeros((det_size[1], det_size[0], 3), np.uint8), max_num=0, metric="default")
    rec_model.get_feat(np.zeros((rec_size[1], rec_size[0], 3), np.uint8))
    return OVFaceApp(det_model, rec_model, label="OpenVINO:%s+%s" % (det_device, rec_device))


class _PoolSlot:
    """One app + dedicated lock inside LiveAppPool."""

    def __init__(self, app, lock, label):
        self.app = app
        self.lock = lock if lock is not None else threading.Lock()
        self.label = str(label)
        self.calls = 0


class LiveAppPool:
    """Pool of live FaceAnalysis apps, each with its own lock, picking whichever slot is free."""

    def __init__(self, slots):
        if not slots:
            raise ValueError("LiveAppPool requires at least one slot")
        self._slots = [_PoolSlot(app, lock, label) for app, lock, label in slots]
        self._cond = threading.Condition()
        self._rr = 0

    def __len__(self):
        return len(self._slots)

    def _try_acquire(self):
        n = len(self._slots)
        start = self._rr
        for offset in range(n):
            idx = (start + offset) % n
            slot = self._slots[idx]
            if slot.lock.acquire(blocking=False):
                self._rr = (idx + 1) % n
                slot.calls += 1
                return slot
        return None

    @contextmanager
    def acquire(self, timeout=None):
        """Acquire any free (app, lock, label) slot; wait up to timeout if all are busy."""
        deadline = None if timeout is None else (time.perf_counter() + max(0.0, float(timeout)))
        slot = None
        with self._cond:
            while True:
                slot = self._try_acquire()
                if slot is not None:
                    break
                if deadline is not None:
                    rem = deadline - time.perf_counter()
                    if rem <= 0.0:
                        raise TimeoutError("All live face inference lanes are busy")
                    self._cond.wait(timeout=min(rem, 0.05))
                else:
                    self._cond.wait(timeout=0.05)
        try:
            yield slot.app, slot.lock, slot.label
        finally:
            slot.lock.release()
            with self._cond:
                self._cond.notify()

    def stats(self):
        with self._cond:
            return [{"label": s.label, "calls": s.calls} for s in self._slots]


class PipelineBridge:
    """Synchronous bridge over ov_pipeline.StagedPipeline for engine.detect_faces() callers.

    Allocates an exclusive CameraBank slot per in-flight detect() call so concurrent camera
    threads overlap across stages without overwriting each other's pending requests.
    """

    def __init__(self, pipeline, num_slots, default_timeout_s=5.0):
        self.pipeline = pipeline
        self.default_timeout_s = float(default_timeout_s)
        self._free_slots = queue.Queue()
        self.capacity = max(1, int(num_slots))
        for i in range(self.capacity):
            self._free_slots.put(i)
        self._lock = threading.Lock()
        self._waiters = {}
        self._started = False
        # Hook into the pipeline's result callback without modifying StagedPipeline internals
        self._prev_on_result = pipeline._user_on_result
        pipeline._user_on_result = self._on_result

    def start(self):
        if not self._started:
            self.pipeline.start()
            self._started = True

    def stop(self, timeout=5.0):
        if self._started:
            self.pipeline.stop(timeout=timeout)
            self._started = False
        with self._lock:
            for ev, box in self._waiters.values():
                box["error"] = RuntimeError("PipelineBridge stopped")
                ev.set()
            self._waiters.clear()

    def _on_result(self, job):
        key = (job.cam_id, job.seq)
        with self._lock:
            waiter = self._waiters.pop(key, None)
        if waiter is not None:
            ev, box = waiter
            box["job"] = job
            ev.set()
        if self._prev_on_result is not None:
            self._prev_on_result(job)

    def detect(self, image_bgr, timings=None, timeout=None):
        """Run one frame through StagedPipeline and return [(normed_emb, bbox, det_score), ...]."""
        wait_s = self.default_timeout_s if timeout is None else max(0.0, float(timeout))
        deadline = time.perf_counter() + wait_s
        try:
            slot_id = self._free_slots.get(timeout=wait_s)
        except queue.Empty as exc:
            raise TimeoutError("Staged face pipeline slots are busy") from exc

        ev = threading.Event()
        box = {}
        key = None
        try:
            expected_seq = self.pipeline.bank.slots[slot_id].seq + 1
            key = (slot_id, expected_seq)
            with self._lock:
                self._waiters[key] = (ev, box)
            self.pipeline.submit(slot_id, image_bgr)
            rem = max(0.0, deadline - time.perf_counter())
            if not ev.wait(timeout=rem):
                raise TimeoutError("Staged face pipeline timed out")
            if "error" in box:
                raise box["error"]
            job = box["job"]
        finally:
            if key is not None:
                with self._lock:
                    self._waiters.pop(key, None)
            self._free_slots.put(slot_id)

        if timings is not None:
            timings["detection_ms"] = float(job.stage_ms.get("detect", 0.0))
            timings["embedding_ms"] = float(job.stage_ms.get("align", 0.0)) + float(job.stage_ms.get("embed", 0.0))

        bboxes = job.bboxes
        if bboxes is None or len(bboxes) == 0:
            return []
        embs = job.embeddings
        out = []
        for i in range(len(bboxes)):
            raw = np.asarray(embs[i], dtype=np.float32).flatten()
            norm = float(np.linalg.norm(raw)) or 1.0
            normed = (raw / norm).astype(np.float32)
            bbox = tuple(float(v) for v in bboxes[i, 0:4])
            score = float(bboxes[i, 4])
            out.append((normed, bbox, score))
        return out

    def stats(self):
        return self.pipeline.stats()


class FriendLaneController:
    """Single opt-in controller called by Face_Regonize engine.py when MICE_FACE_OV is set."""

    def __init__(self, mode="off", pool=None, bridge=None, provider_label=None):
        self.mode = mode
        self.pool = pool
        self.bridge = bridge
        self.provider_label = provider_label or mode

    def capacity(self):
        if self.pool is not None:
            return len(self.pool)
        if self.bridge is not None:
            return self.bridge.capacity
        return 1

    def is_active(self):
        if self.mode == "pool":
            return self.pool is not None
        if self.mode == "pipeline":
            return self.bridge is not None
        return False

    def detect_via_pipeline(self, image_bgr, timings=None, timeout=None):
        if self.bridge is None:
            raise RuntimeError("PipelineBridge is not active")
        return self.bridge.detect(image_bgr, timings=timings, timeout=timeout)

    def status(self):
        info = {"mode": self.mode, "provider": self.provider_label}
        if self.pool is not None:
            info["slots"] = self.pool.stats()
        if self.bridge is not None:
            info["pipeline"] = self.bridge.stats()
        return info

    def close(self):
        if self.bridge is not None:
            self.bridge.stop()
            self.pool = None
        self.bridge = None
        self.mode = "off"


def init_live(background_app, primary_live_app=None, primary_live_lock=None,
              cfg=None, env=None, ov_app_builder=None, pipeline_builder=None,
              det_size=(320, 320), core=None):
    """Build an active FriendLaneController when opted in, or None when OFF."""
    cfg = cfg if cfg is not None else ov_session.load_config()
    mode = resolve_mode(cfg=cfg, env=env)
    if mode == "off":
        return None

    lcfg = cfg.get("liveLane", {})
    cache = ov_session.ROOT / cfg.get("cacheFolder", ".local/face/cache")
    det_px = int(det_size[0] if isinstance(det_size, (tuple, list)) else det_size)
    det_pair = (det_px, det_px)

    if mode == "pool":
        sec = parse_second_lane(cfg=cfg, env=env)
        builder = ov_app_builder or build_ov_app
        ov_app = builder(background_app, sec["det"], sec["rec"],
                         det_size=det_pair, cache_dir=cache, core=core)
        slots = []
        if primary_live_app is not None:
            slots.append((primary_live_app, primary_live_lock, "primary"))
        slots.append((ov_app, threading.Lock(), getattr(ov_app, "label", "OpenVINO:second")))
        pool = LiveAppPool(slots)
        label = "+".join(s["label"] for s in pool.stats())
        ov_session.log("friend_ov_lane pool active: %s" % label)
        return FriendLaneController(mode="pool", pool=pool, provider_label=label)

    if mode == "pipeline":
        num_cams = max(1, int(lcfg.get("pipelineCameras", 16)))
        timeout_s = max(0.5, float(lcfg.get("pipelineTimeoutMs", 5000)) / 1000.0)
        if pipeline_builder is not None:
            pipe = pipeline_builder(num_cams, cfg)
        else:
            files = ov_session.model_files(background_app)
            pipe_cfg = dict(cfg)
            pipe_cfg["pipeline"] = dict(cfg.get("pipeline", {}), enabled=True)
            pipe = ov_pipeline.apply_pipeline(num_cams, files, cfg=pipe_cfg, det_size=det_px, core=core)
        if pipe is None:
            return None
        bridge = PipelineBridge(pipe, num_cams, default_timeout_s=timeout_s)
        bridge.start()
        ov_session.log("friend_ov_lane pipeline active (%d slots)" % num_cams)
        return FriendLaneController(mode="pipeline", bridge=bridge, provider_label="OpenVINO:pipeline")

    return None
