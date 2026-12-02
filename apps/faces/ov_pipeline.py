"""Staged multi-camera face pipeline: detect -> align -> embed -> match across devices.

Why (handoff/tasks/staged-pipeline-1202.md, 2026-12-02): one sequential pipeline sustains ~45-55 fps
(4 cams at det 320, 2 at det 640); two side-by-side lanes sustain 8 at 320, 4 at 640. Splitting into
four pipelined stages lets detect of frame N+1 overlap align/embed/match of frame N, runs concurrent
OpenVINO THROUGHPUT infer requests and multiple ORT CUDA streams per device, and batches aligned face
crops for embedding. Newest-frame-wins per camera drops late frames instead of queuing stale faces.

Opt-in: `apply_pipeline()` returns None when `config/face_openvino.json` pipeline.enabled is false
(and FACE_OV_PIPELINE is unset), leaving the friend's default path unchanged.
Data: config/face_openvino.json ("pipeline" and "freeOrder" / "matchThreshold" / "detSize").
"""
import collections
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

try:
    from . import ov_session
except ImportError:
    import ov_session


@dataclass
class FrameJob:
    """One camera frame moving through detect -> align -> embed -> match."""

    cam_id: int
    seq: int
    frame: object
    arrived_at: float
    bboxes: object = None
    kpss: object = None
    crops: list = field(default_factory=list)
    embeddings: object = None
    matches: list = field(default_factory=list)
    done_at: float = 0.0
    stage_ms: dict = field(default_factory=dict)


class CameraSlot:
    """Newest-frame-wins slot for a single camera; a late unread frame is overwritten and counted."""

    def __init__(self, cam_id):
        self.cam_id = int(cam_id)
        self._lock = threading.Lock()
        self._item = None
        self.seq = 0
        self.sent = 0
        self.dropped = 0

    def put(self, frame, now=None):
        ts = time.perf_counter() if now is None else float(now)
        with self._lock:
            dropped = self._item is not None
            if dropped:
                self.dropped += 1
            self.seq += 1
            self.sent += 1
            self._item = FrameJob(cam_id=self.cam_id, seq=self.seq, frame=frame, arrived_at=ts)
            return dropped

    def take(self):
        with self._lock:
            item = self._item
            self._item = None
            return item

    def stats(self):
        with self._lock:
            return {"camId": self.cam_id, "sent": self.sent, "dropped": self.dropped}


class CameraBank:
    """Fair round-robin bank of CameraSlots so no camera starves under load."""

    def __init__(self, num_cameras):
        self.slots = [CameraSlot(i) for i in range(max(1, int(num_cameras)))]
        self._rr = 0
        self._rr_lock = threading.Lock()
        self._cond = threading.Condition()

    def put(self, cam_id, frame, now=None):
        dropped = self.slots[cam_id].put(frame, now=now)
        with self._cond:
            self._cond.notify()
        return dropped

    def _try_take(self):
        n = len(self.slots)
        with self._rr_lock:
            start = self._rr
            for offset in range(n):
                idx = (start + offset) % n
                job = self.slots[idx].take()
                if job is not None:
                    self._rr = (idx + 1) % n
                    return job
        return None

    def take_next(self, stop_event, timeout=0.05):
        job = self._try_take()
        if job is not None:
            return job
        with self._cond:
            if not stop_event.is_set():
                self._cond.wait(timeout=timeout)
        return self._try_take()

    def wake_all(self):
        with self._cond:
            self._cond.notify_all()

    def stats(self):
        per = [s.stats() for s in self.slots]
        return {
            "sent": sum(p["sent"] for p in per),
            "dropped": sum(p["dropped"] for p in per),
            "cameras": per,
        }


class StageQueue:
    """Inter-stage queue with per-camera newest-frame-wins replacement and batch coalescing."""

    def __init__(self, name, latest_per_cam=True):
        self.name = name
        self.latest_per_cam = bool(latest_per_cam)
        self._cond = threading.Condition()
        self._order = collections.deque()
        self._by_cam = {}
        self.dropped = 0
        self.enqueued = 0

    def put(self, job):
        with self._cond:
            self.enqueued += 1
            if self.latest_per_cam:
                if job.cam_id in self._by_cam:
                    self._by_cam[job.cam_id] = job
                    self.dropped += 1
                else:
                    self._by_cam[job.cam_id] = job
                    self._order.append(job.cam_id)
            else:
                self._order.append(job)
            self._cond.notify()

    def _pop_locked(self):
        if not self._order:
            return None
        if self.latest_per_cam:
            cam_id = self._order.popleft()
            return self._by_cam.pop(cam_id)
        return self._order.popleft()

    def get(self, stop_event, timeout=0.05):
        with self._cond:
            if not self._order and not stop_event.is_set():
                self._cond.wait(timeout=timeout)
            return self._pop_locked()

    def get_batch(self, max_items, wait_ms, stop_event, item_count_fn=None, timeout=0.05):
        """Pop one job, then coalesce more jobs up to `max_items` within `wait_ms`."""
        count_fn = item_count_fn or (lambda _j: 1)
        first = self.get(stop_event, timeout=timeout)
        if first is None:
            return []
        batch = [first]
        total = count_fn(first)
        if max_items <= 1 or total >= max_items:
            return batch
        deadline = time.perf_counter() + max(0.0, float(wait_ms)) / 1000.0
        with self._cond:
            while total < max_items and not stop_event.is_set():
                if self._order:
                    peek = self._by_cam[self._order[0]] if self.latest_per_cam else self._order[0]
                    nxt_count = count_fn(peek)
                    if total + nxt_count > max_items and batch:
                        break
                    batch.append(self._pop_locked())
                    total += nxt_count
                    continue
                rem = deadline - time.perf_counter()
                if rem <= 0:
                    break
                self._cond.wait(timeout=rem)
        return batch

    def wake_all(self):
        with self._cond:
            self._cond.notify_all()

    def __len__(self):
        with self._cond:
            return len(self._order)


class DeviceLane:
    """One device backend for a stage (detect or embed), owning N concurrent request slots."""

    def __init__(self, stage_name, spec, runner=None, model_file=None, det_size=(320, 320),
                 cache_dir=None, core=None):
        self.stage_name = stage_name
        self.engine = str(spec["engine"])
        self.requests = max(1, int(spec.get("requests", 1)))
        self.batch_size = max(1, int(spec.get("batchSize", 1)))
        self.hint = str(spec.get("hint", "THROUGHPUT" if self.requests > 1 else "LATENCY"))
        self._runner = runner
        self._models = []
        self._slot_queue = None
        if runner is None and model_file is not None:
            self._build_real(model_file, det_size, cache_dir, core)

    def _build_real(self, model_file, det_size, cache_dir, core):
        if self.stage_name == "detect":
            from insightface.model_zoo.retinaface import RetinaFace
            if self.engine.startswith("ov:"):
                sess = ov_session.OVSession(
                    model_file, self.engine[3:], cache_dir, size=det_size,
                    batch=1, core=core, hint=self.hint, num_requests=self.requests)
                m = RetinaFace(model_file=str(model_file), session=sess)
                m.prepare(ctx_id=-1, input_size=det_size)
                self._models = [m]
            else:
                self._models = self._build_ort_models(RetinaFace, model_file, det_size)
        elif self.stage_name == "embed":
            from insightface.model_zoo.arcface_onnx import ArcFaceONNX
            if self.engine.startswith("ov:"):
                sess = ov_session.OVSession(
                    model_file, self.engine[3:], cache_dir, size=(112, 112),
                    batch=self.batch_size, core=core, hint=self.hint, num_requests=self.requests)
                m = ArcFaceONNX(model_file=str(model_file), session=sess)
                m.prepare(ctx_id=-1)
                self._models = [m]
            else:
                self._models = self._build_ort_models(ArcFaceONNX, model_file, None)
        else:
            raise ValueError("unknown stage for DeviceLane: %s" % self.stage_name)

        if len(self._models) > 1:
            self._slot_queue = collections.deque(self._models)
            self._slot_cond = threading.Condition()

    def _build_ort_models(self, cls, model_file, det_size):
        import onnxruntime as ort
        cuda = self.engine == "ort_cuda"
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if cuda else ["CPUExecutionProvider"]
        out = []
        for _ in range(self.requests):
            opts = ort.SessionOptions()
            if not cuda:
                opts.intra_op_num_threads = max(1, (os.cpu_count() or 4) // max(1, self.requests))
            sess = ort.InferenceSession(str(model_file), sess_options=opts, providers=providers)
            m = cls(model_file=str(model_file), session=sess)
            if det_size is not None:
                m.prepare(ctx_id=0 if cuda else -1, input_size=det_size)
            else:
                m.prepare(ctx_id=0 if cuda else -1)
            out.append(m)
        return out

    def _acquire_model(self):
        if len(self._models) == 1:
            return self._models[0]
        with self._slot_cond:
            while not self._slot_queue:
                self._slot_cond.wait()
            return self._slot_queue.popleft()

    def _release_model(self, m):
        if len(self._models) > 1:
            with self._slot_cond:
                self._slot_queue.append(m)
                self._slot_cond.notify()

    def run_detect(self, frame):
        if self._runner is not None:
            return self._runner(frame)
        m = self._acquire_model()
        try:
            return m.detect(frame, max_num=0, metric="default")
        finally:
            self._release_model(m)

    def run_embed_batch(self, crops):
        if not crops:
            return np.empty((0, 512), dtype=np.float32)
        if self._runner is not None:
            return np.asarray(self._runner(crops), dtype=np.float32)
        m = self._acquire_model()
        try:
            return np.asarray(m.get_feat(list(crops)), dtype=np.float32)
        finally:
            self._release_model(m)


class WorkerPool:
    """Owns worker threads for a stage across one or more DeviceLanes (or CPU workers)."""

    def __init__(self, name, targets):
        self.name = name
        self._targets = list(targets)
        self._threads = []

    def start(self):
        self._threads = [
            threading.Thread(target=fn, args=args, name="%s-%d" % (self.name, i), daemon=True)
            for i, (fn, args) in enumerate(self._targets)
        ]
        for t in self._threads:
            t.start()

    def join(self, timeout=5.0):
        for t in self._threads:
            t.join(timeout=timeout)


class Stage:
    """Base pipeline stage with latency tracking and clean start/stop lifecycle."""

    def __init__(self, name, stop_event):
        self.name = name
        self.stop_event = stop_event
        self._lat_lock = threading.Lock()
        self.latencies_ms = []
        self.batches = []
        self.pool = None

    def _record(self, ms, batch_n=1):
        with self._lat_lock:
            self.latencies_ms.append(float(ms))
            self.batches.append(int(batch_n))

    def start(self):
        if self.pool:
            self.pool.start()

    def join(self, timeout=5.0):
        if self.pool:
            self.pool.join(timeout=timeout)

    def stats(self):
        with self._lat_lock:
            vals = list(self.latencies_ms)
            bs = list(self.batches)
        if not vals:
            return {"count": 0, "p50": 0.0, "p95": 0.0, "avgBatch": 0.0}
        return {
            "count": len(vals),
            "p50": round(float(np.percentile(vals, 50)), 2),
            "p95": round(float(np.percentile(vals, 95)), 2),
            "avgBatch": round(float(np.mean(bs)), 2),
        }


class DetectStage(Stage):
    """Pulls newest frames from CameraBank, runs detect lanes in parallel, forwards to align."""

    def __init__(self, bank, lanes, out_queue, on_empty, stop_event):
        super().__init__("detect", stop_event)
        self.bank = bank
        self.lanes = list(lanes)
        self.out_queue = out_queue
        self.on_empty = on_empty
        targets = [(self._worker, (lane,)) for lane in self.lanes for _ in range(lane.requests)]
        self.pool = WorkerPool("detect", targets)

    def _worker(self, lane):
        while not self.stop_event.is_set():
            job = self.bank.take_next(self.stop_event)
            if job is None:
                continue
            t0 = time.perf_counter()
            bboxes, kpss = lane.run_detect(job.frame)
            ms = (time.perf_counter() - t0) * 1000.0
            self._record(ms, 1)
            job.bboxes = bboxes
            job.kpss = kpss
            job.stage_ms["detect"] = ms
            if bboxes is None or len(bboxes) == 0:
                job.done_at = time.perf_counter()
                self.on_empty(job)
            else:
                self.out_queue.put(job)


class AlignStage(Stage):
    """Aligns detected faces (112x112 norm_crop) on CPU, overlapping with GPU/NPU stages."""

    def __init__(self, in_queue, out_queue, workers, stop_event, aligner=None):
        super().__init__("align", stop_event)
        self.in_queue = in_queue
        self.out_queue = out_queue
        self._aligner = aligner
        targets = [(self._worker, ()) for _ in range(max(1, int(workers)))]
        self.pool = WorkerPool("align", targets)

    def _align_one(self, frame, kps):
        if self._aligner is not None:
            return self._aligner(frame, kps)
        from insightface.utils import face_align
        return face_align.norm_crop(frame, landmark=kps, image_size=112)

    def _worker(self):
        while not self.stop_event.is_set():
            job = self.in_queue.get(self.stop_event)
            if job is None:
                continue
            t0 = time.perf_counter()
            job.crops = [self._align_one(job.frame, job.kpss[i]) for i in range(len(job.bboxes))]
            ms = (time.perf_counter() - t0) * 1000.0
            self._record(ms, len(job.crops))
            job.stage_ms["align"] = ms
            self.out_queue.put(job)


class EmbedStage(Stage):
    """Coalesces aligned face crops into per-device batches and runs embed lanes in parallel."""

    def __init__(self, in_queue, out_queue, lanes, batch_wait_ms, stop_event):
        super().__init__("embed", stop_event)
        self.in_queue = in_queue
        self.out_queue = out_queue
        self.lanes = list(lanes)
        self.batch_wait_ms = float(batch_wait_ms)
        targets = [(self._worker, (lane,)) for lane in self.lanes for _ in range(lane.requests)]
        self.pool = WorkerPool("embed", targets)

    def _worker(self, lane):
        while not self.stop_event.is_set():
            jobs = self.in_queue.get_batch(
                lane.batch_size, self.batch_wait_ms, self.stop_event,
                item_count_fn=lambda j: max(1, len(j.crops)))
            if not jobs:
                continue
            crops = [c for j in jobs for c in j.crops]
            t0 = time.perf_counter()
            embs = lane.run_embed_batch(crops)
            ms = (time.perf_counter() - t0) * 1000.0
            self._record(ms, len(crops))
            offset = 0
            for j in jobs:
                n = len(j.crops)
                j.embeddings = embs[offset:offset + n]
                offset += n
                j.stage_ms["embed"] = ms
                self.out_queue.put(j)


class MatchStage(Stage):
    """Matches embeddings against normalized gallery vectors and emits completed FrameJobs."""

    def __init__(self, in_queue, gallery_ids, gallery_matrix, threshold, workers, on_result, stop_event):
        super().__init__("match", stop_event)
        self.in_queue = in_queue
        self.gallery_ids = list(gallery_ids) if gallery_ids is not None else []
        if gallery_matrix is not None and len(gallery_matrix) > 0:
            gm = np.asarray(gallery_matrix, dtype=np.float32)
            norms = np.linalg.norm(gm, axis=1, keepdims=True)
            self.gallery_matrix = gm / np.maximum(norms, 1e-12)
        else:
            self.gallery_matrix = None
        self.threshold = float(threshold)
        self.on_result = on_result
        targets = [(self._worker, ()) for _ in range(max(1, int(workers)))]
        self.pool = WorkerPool("match", targets)

    def _match_embs(self, embs):
        if self.gallery_matrix is None or embs is None or len(embs) == 0:
            return []
        arr = np.asarray(embs, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        normed = arr / np.maximum(norms, 1e-12)
        sims = normed @ self.gallery_matrix.T
        out = []
        for row in sims:
            best = int(np.argmax(row))
            score = float(row[best])
            out.append((self.gallery_ids[best], score) if score >= self.threshold else (None, score))
        return out

    def _worker(self):
        while not self.stop_event.is_set():
            job = self.in_queue.get(self.stop_event)
            if job is None:
                continue
            t0 = time.perf_counter()
            job.matches = self._match_embs(job.embeddings)
            ms = (time.perf_counter() - t0) * 1000.0
            self._record(ms, len(job.matches))
            job.stage_ms["match"] = ms
            job.done_at = time.perf_counter()
            self.on_result(job)


class StagedPipeline:
    """Four-stage multi-camera face pipeline (detect -> align -> embed -> match)."""

    def __init__(self, num_cameras, detect_lanes, embed_lanes, cfg=None,
                 gallery_ids=None, gallery_matrix=None, aligner=None, on_result=None):
        self.cfg = cfg or ov_session.load_config()
        pcfg = self.cfg.get("pipeline", {})
        self.stop_event = threading.Event()
        self.bank = CameraBank(num_cameras)
        self.q_align = StageQueue("align", latest_per_cam=True)
        self.q_embed = StageQueue("embed", latest_per_cam=True)
        self.q_match = StageQueue("match", latest_per_cam=True)
        self._user_on_result = on_result
        self._done_lock = threading.Lock()
        self.latencies_ms = []
        self.completed = 0

        self.detect = DetectStage(self.bank, detect_lanes, self.q_align, self._finish, self.stop_event)
        self.align = AlignStage(self.q_align, self.q_embed, pcfg.get("alignWorkers", 2),
                                self.stop_event, aligner=aligner)
        self.embed = EmbedStage(self.q_embed, self.q_match, embed_lanes,
                                pcfg.get("batchWaitMs", 2.0), self.stop_event)
        self.match = MatchStage(self.q_match, gallery_ids, gallery_matrix,
                                self.cfg.get("matchThreshold", 0.45),
                                pcfg.get("matchWorkers", 2), self._finish, self.stop_event)
        self.stages = [self.detect, self.align, self.embed, self.match]
        self._started_at = 0.0

    def _finish(self, job):
        lat = (job.done_at - job.arrived_at) * 1000.0
        with self._done_lock:
            self.latencies_ms.append(lat)
            self.completed += 1
        if self._user_on_result is not None:
            self._user_on_result(job)

    def start(self):
        self.stop_event.clear()
        self._started_at = time.perf_counter()
        for st in self.stages:
            st.start()

    def stop(self, timeout=5.0):
        self.stop_event.set()
        self.bank.wake_all()
        for q in (self.q_align, self.q_embed, self.q_match):
            q.wake_all()
        for st in self.stages:
            st.join(timeout=timeout)

    def submit(self, cam_id, frame, now=None):
        return self.bank.put(cam_id, frame, now=now)

    def stats(self, elapsed=None):
        el = max(1e-6, (time.perf_counter() - self._started_at) if elapsed is None else float(elapsed))
        bstats = self.bank.stats()
        with self._done_lock:
            lat = list(self.latencies_ms)
            done_n = self.completed
        sent = max(1, bstats["sent"])
        stage_drops = self.q_align.dropped + self.q_embed.dropped + self.q_match.dropped
        dropped_total = max(bstats["sent"] - done_n, bstats["dropped"] + stage_drops)
        p50 = round(float(np.percentile(lat, 50)), 2) if lat else 0.0
        p95 = round(float(np.percentile(lat, 95)), 2) if lat else 0.0
        p99 = round(float(np.percentile(lat, 99)), 2) if lat else 0.0
        return {
            "sent": bstats["sent"],
            "completed": done_n,
            "cameraDropped": bstats["dropped"],
            "stageDropped": stage_drops,
            "droppedPct": round(100.0 * dropped_total / sent, 1),
            "answeredFps": round(done_n / el, 1),
            "p50": p50,
            "p95": p95,
            "p99": p99,
            "stages": {st.name: st.stats() for st in self.stages},
        }


def select_best_requests(rows, p95_slack=0.0):
    """Pick the highest-fps request count from a 1/2/4 sweep, stopping when p95 gets worse.

    rows: [{"requests": int, "fps": float, "p95": float}, ...] ordered by ascending requests.
    """
    ordered = sorted(rows, key=lambda r: int(r["requests"]))
    if not ordered:
        return None
    best = ordered[0]
    best_p95 = float(best["p95"])
    for row in ordered[1:]:
        if float(row["p95"]) > best_p95 * (1.0 + float(p95_slack)):
            break
        if float(row["fps"]) > float(best["fps"]):
            best = row
        if float(row["p95"]) < best_p95:
            best_p95 = float(row["p95"])
    return dict(best)


def decide_pipeline(cameras, fps, profiles, cfg=None):
    """Choose single-lane vs multi-device spread lanes for `cameras * fps` needed.

    profiles: {"detect": [{"engine", "fps", "p95", "requests", "batchSize", "ok"}], "embed": [...]}.
    Picks highest freeOrder (NPU > iGPU > CUDA > CPU) first; adds another device lane when the
    current device(s) saturate (sum(fps) * saturateMargin < need_fps).
    """
    cfg = cfg or ov_session.load_config()
    order = cfg.get("freeOrder", ["NPU", "GPU.0", "CUDA", "CPU"])
    margin = float(cfg.get("pipeline", {}).get("saturateMargin", 0.85))
    need = float(cameras) * float(fps)
    chosen = {}
    sustains = True
    reasons = []
    for stage in ("detect", "embed"):
        cands = [p for p in profiles.get(stage, []) if p.get("ok", True) and float(p.get("fps", 0)) > 0]
        cands.sort(key=lambda p: (ov_session.rank(p["engine"], order), -float(p["fps"]), float(p.get("p95", 0))))
        picked = []
        cap = 0.0
        for p in cands:
            picked.append({
                "engine": p["engine"],
                "requests": int(p.get("requests", 1)),
                "batchSize": int(p.get("batchSize", 1)),
                "hint": p.get("hint", "THROUGHPUT" if int(p.get("requests", 1)) > 1 else "LATENCY"),
                "fps": float(p["fps"]),
            })
            cap += float(p["fps"])
            if cap * margin >= need:
                break
        chosen[stage] = picked
        if cap * margin < need:
            sustains = False
        reasons.append("%s=%s(%.0ffps)" % (stage, "+".join(x["engine"] for x in picked) or "none", cap))
    spread = any(len(v) > 1 for v in chosen.values())
    mode = "spread" if spread else "single"
    why = "%s for %.0f fps (%d cams x %.0f fps): %s" % (mode, need, int(cameras), float(fps), ", ".join(reasons))
    return {"mode": mode, "needFps": need, "stages": chosen, "sustains": sustains, "reason": why}


def apply_pipeline(num_cameras, model_files, cfg=None, gallery_ids=None, gallery_matrix=None,
                   det_size=None, on_result=None, core=None):
    """Opt-in builder for StagedPipeline. Returns None when disabled so default path stays unchanged."""
    cfg = cfg or ov_session.load_config()
    pcfg = cfg.get("pipeline", {})
    force = os.environ.get("FACE_OV_PIPELINE", "").strip().lower() in ("1", "true", "on", "yes")
    if not pcfg.get("enabled", False) and not force:
        return None
    det_px = int(det_size or cfg.get("detSize", 320))
    cache = ov_session.ROOT / cfg.get("cacheFolder", ".local/face/cache")
    stages_cfg = pcfg.get("stages", {})
    det_specs = stages_cfg.get("detect", {}).get("lanes", [])
    emb_specs = stages_cfg.get("embed", {}).get("lanes", [])
    if not det_specs or not emb_specs:
        return None
    det_lanes = [
        DeviceLane("detect", sp, model_file=model_files["det"], det_size=(det_px, det_px),
                   cache_dir=cache, core=core)
        for sp in det_specs
    ]
    emb_lanes = [
        DeviceLane("embed", sp, model_file=model_files["rec"], cache_dir=cache, core=core)
        for sp in emb_specs
    ]
    return StagedPipeline(
        num_cameras, det_lanes, emb_lanes, cfg=cfg,
        gallery_ids=gallery_ids, gallery_matrix=gallery_matrix, on_result=on_result)
