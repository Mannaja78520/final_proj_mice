"""Staged multi-camera face pipeline: pipelined stages, newest-frame-wins, batched embed, router spread.

Why (handoff/tasks/staged-pipeline-1202.md, 2026-12-02): verifies apps/faces/ov_pipeline.py and
OVSession THROUGHPUT async request pools using deterministic fakes (no hardware required):
- opt-in default leaves the friend's path unchanged when pipeline.enabled is false;
- CameraSlot and StageQueue drop stale frames (newest-frame-wins, never queue old faces);
- OVSession(hint="THROUGHPUT", num_requests=N) runs N infer requests concurrently;
- StagedPipeline overlaps detect of frame N+1 with embed of frame N, batches face crops into
  embed lanes, scatters embeddings back to the exact owning frames, and matches the right people;
- select_best_requests stops when p95 gets worse; decide_pipeline stays single-lane on the
  highest freeOrder device when it fits and spreads across devices when one saturates.
"""
import os
import shutil
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

import numpy as np

import qc as F

AREA = "faces"
TITLE = "Staged multi-camera face pipeline: stages, newest-frame-wins, batched embed, spread router"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "faces"))
    import ov_pipeline as ovp
    import ov_session as ovs

    cfg = ovs.load_config()
    _opt_in_and_config(t, ovp, cfg)
    _ov_throughput_pool(t, ovs)
    _camera_and_queue(t, ovp)
    _staged_pipeline_e2e(t, ovp, cfg)
    _router_and_sweep(t, ovp, cfg)


def _opt_in_and_config(t, ovp, cfg):
    pcfg = cfg.get("pipeline", {})
    t.ok(pcfg.get("enabled") is False, "pipeline is opt-in (enabled=false by default)", repr(pcfg))
    t.ok(pcfg.get("requestCounts") == [1, 2, 4], "requestCounts sweep config is [1, 2, 4]", repr(pcfg))
    old = os.environ.pop("FACE_OV_PIPELINE", None)
    try:
        got = ovp.apply_pipeline(4, {"det": "d.onnx", "rec": "r.onnx"}, cfg=cfg)
        t.ok(got is None, "apply_pipeline returns None when disabled (friend default path unchanged)", repr(got))
    finally:
        if old is not None:
            os.environ["FACE_OV_PIPELINE"] = old


class _Port:
    def __init__(self, name, dims):
        self.name, self.dims = name, dims

    def get_any_name(self):
        return self.name

    def get_names(self):
        return {self.name}

    def get_partial_shape(self):
        return [types.SimpleNamespace(get_length=lambda d=d: d, is_dynamic=d < 0) for d in self.dims]


def _ov_throughput_pool(t, ovs):
    state = {"active": 0, "max_active": 0, "created": 0, "compile_props": None}
    lock = threading.Lock()
    barrier = threading.Barrier(3, timeout=2.0)

    class _AsyncReq:
        def __init__(self):
            self.last = None

        def start_async(self, feed):
            self.last = next(iter(feed.values()))
            with lock:
                state["active"] += 1
                state["max_active"] = max(state["max_active"], state["active"])
            try:
                barrier.wait()
            except threading.BrokenBarrierError:
                pass

        def wait(self):
            with lock:
                state["active"] -= 1

        def get_output_tensor(self, _k):
            n = self.last.shape[0]
            return types.SimpleNamespace(data=np.ones((n, 4), dtype=np.float32))

    fake = types.ModuleType("openvino")

    class _Core:
        def read_model(self, _path):
            m = types.SimpleNamespace(inputs=[_Port("x", [1, 3, -1, -1])])
            m.reshape = lambda _s: None
            return m

        def compile_model(self, _m, _dev, props):
            state["compile_props"] = dict(props)
            comp = types.SimpleNamespace(outputs=[_Port("y", [1, 4])])

            def _make():
                state["created"] += 1
                return _AsyncReq()

            comp.create_infer_request = _make
            return comp

    fake.Core = _Core
    old = sys.modules.get("openvino")
    sys.modules["openvino"] = fake
    tmp = Path(tempfile.mkdtemp(prefix="qc_ovpipe_"))
    try:
        sess = ovs.OVSession("rec.onnx", "NPU", tmp / "cache", size=(112, 112), batch=2,
                             hint="THROUGHPUT", num_requests=3)
        props = state["compile_props"]
        t.ok(props.get("PERFORMANCE_HINT") == "THROUGHPUT"
             and props.get("PERFORMANCE_HINT_NUM_REQUESTS") == 3
             and props.get("CACHE_DIR", "").replace("\\", "/").endswith("cache/NPU/2x3x112x112_throughput"),
             "OVSession THROUGHPUT compiles with NUM_REQUESTS=3 and separate throughput cache dir", repr(props))
        t.ok(state["created"] == 3, "OVSession allocates 3 infer requests for num_requests=3", repr(state["created"]))

        errs = []

        def _call():
            try:
                out = sess.run(None, {"x": np.zeros((2, 3, 112, 112), np.float32)})
                if out[0].shape != (2, 4):
                    errs.append(out[0].shape)
            except Exception as e:  # noqa: BLE001
                errs.append(e)

        ths = [threading.Thread(target=_call) for _ in range(3)]
        for th in ths:
            th.start()
        for th in ths:
            th.join(timeout=3.0)
        t.ok(not errs and state["max_active"] == 3,
             "3 concurrent threads overlap on 3 OpenVINO async requests (max_active=3)",
             repr((state["max_active"], errs)))
    finally:
        if old is None:
            sys.modules.pop("openvino", None)
        else:
            sys.modules["openvino"] = old
        shutil.rmtree(tmp, ignore_errors=True)


def _camera_and_queue(t, ovp):
    slot = ovp.CameraSlot(0)
    t.ok(slot.put("f1", now=1.0) is False, "first frame in empty slot is not a drop", "")
    t.ok(slot.put("f2", now=2.0) is True, "second unread frame overwrites first (drop=True)", "")
    t.ok(slot.put("f3", now=3.0) is True, "third unread frame overwrites second (drop=True)", "")
    got = slot.take()
    t.ok(got is not None and got.frame == "f3" and got.seq == 3,
         "newest-frame-wins: take returns newest frame f3, never stale f1", repr(got))
    st = slot.stats()
    t.ok(st["sent"] == 3 and st["dropped"] == 2, "CameraSlot counts sent=3 dropped=2", repr(st))

    q = ovp.StageQueue("embed", latest_per_cam=True)
    stop = threading.Event()
    q.put(ovp.FrameJob(cam_id=0, seq=1, frame="old", arrived_at=1.0, crops=["c0_old"]))
    q.put(ovp.FrameJob(cam_id=0, seq=2, frame="new", arrived_at=2.0, crops=["c0_new"]))
    q.put(ovp.FrameJob(cam_id=1, seq=1, frame="cam1", arrived_at=2.1, crops=["c1"]))
    batch = q.get_batch(max_items=4, wait_ms=5.0, stop_event=stop, item_count_fn=lambda j: len(j.crops))
    t.ok(q.dropped == 1 and [j.frame for j in batch] == ["new", "cam1"],
         "StageQueue replaces stale cam 0 job in-place and coalesces cam 0 + cam 1 into one batch",
         repr((q.dropped, [j.frame for j in batch])))


def _staged_pipeline_e2e(t, ovp, cfg):
    gallery_ids = ["alice", "bob", "carol"]
    gallery = np.eye(3, 512, dtype=np.float32)

    overlap_lock = threading.Lock()
    state = {"in_detect": 0, "in_embed": 0, "saw_overlap": False,
             "det_engines": set(), "emb_engines": set(), "max_batch": 0}
    results = []
    res_lock = threading.Lock()
    done_ev = threading.Event()

    def make_det(engine):
        def _det(frame):
            with overlap_lock:
                state["det_engines"].add(engine)
                state["in_detect"] += 1
                if state["in_embed"] > 0:
                    state["saw_overlap"] = True
            time.sleep(0.015)
            with overlap_lock:
                state["in_detect"] -= 1
            who = frame["who"]
            if who is None:
                return np.empty((0, 5), np.float32), np.empty((0, 5, 2), np.float32)
            return np.array([[0, 0, 50, 50, 0.99]], np.float32), np.zeros((1, 5, 2), np.float32)
        return _det

    def make_emb(engine):
        def _emb(crops):
            with overlap_lock:
                state["emb_engines"].add(engine)
                state["in_embed"] += 1
                state["max_batch"] = max(state["max_batch"], len(crops))
                if state["in_detect"] > 0:
                    state["saw_overlap"] = True
            time.sleep(0.025)
            with overlap_lock:
                state["in_embed"] -= 1
            out = np.zeros((len(crops), 512), dtype=np.float32)
            for i, crop in enumerate(crops):
                out[i, crop] = 1.0
            return out
        return _emb

    det_lanes = [
        ovp.DeviceLane("detect", {"engine": "ov:GPU.0", "requests": 2, "batchSize": 1}, runner=make_det("ov:GPU.0")),
        ovp.DeviceLane("detect", {"engine": "ort_cuda", "requests": 2, "batchSize": 1}, runner=make_det("ort_cuda")),
    ]
    emb_lanes = [
        ovp.DeviceLane("embed", {"engine": "ov:NPU", "requests": 1, "batchSize": 4}, runner=make_emb("ov:NPU")),
        ovp.DeviceLane("embed", {"engine": "ort_cuda", "requests": 1, "batchSize": 4}, runner=make_emb("ort_cuda")),
    ]

    expected = 16

    def on_res(job):
        with res_lock:
            results.append(job)
            if len(results) >= expected:
                done_ev.set()

    pipe = ovp.StagedPipeline(
        num_cameras=8, detect_lanes=det_lanes, embed_lanes=emb_lanes,
        cfg=dict(cfg, pipeline=dict(cfg["pipeline"], batchWaitMs=20.0, alignWorkers=2, matchWorkers=2)),
        gallery_ids=gallery_ids, gallery_matrix=gallery,
        aligner=lambda fr, _kps: fr["who"], on_result=on_res)
    pipe.start()
    try:
        for i in range(expected):
            who = None if i == 0 else (i % 3)
            pipe.submit(i % 8, {"who": who, "idx": i})
            if i == 7:
                time.sleep(0.05)
        done_ev.wait(timeout=5.0)
    finally:
        pipe.stop()

    t.ok(len(results) == expected, "all 16 frames completed through staged pipeline", repr(len(results)))
    wrong = []
    empty_ok = False
    for job in results:
        who = job.frame["who"]
        if who is None:
            empty_ok = (job.matches == [] and "embed" not in job.stage_ms)
        else:
            want = gallery_ids[who]
            got = job.matches[0][0] if job.matches else None
            if got != want:
                wrong.append((job.frame["idx"], want, got))
    t.ok(empty_ok, "0-face frame short-circuits without running align/embed/match", "")
    t.ok(not wrong, "batched embeddings scatter back to exact owning frames and match right people", repr(wrong))
    t.ok(state["saw_overlap"], "detect of frame N+1 overlaps embed of frame N in time", repr(state))
    t.ok(state["max_batch"] >= 2, "embed stage batches multiple face crops together (max_batch >= 2)", repr(state["max_batch"]))
    t.ok(len(state["det_engines"]) == 2 and len(state["emb_engines"]) == 2,
         "work spreads across both configured detect devices and both embed devices",
         repr((state["det_engines"], state["emb_engines"])))


def _router_and_sweep(t, ovp, cfg):
    best = ovp.select_best_requests([
        {"requests": 1, "fps": 60.0, "p95": 18.0},
        {"requests": 2, "fps": 105.0, "p95": 17.5},
        {"requests": 4, "fps": 130.0, "p95": 24.0},
    ])
    t.ok(best and best["requests"] == 2,
         "select_best_requests picks 2 requests and stops before 4 when p95 gets worse", repr(best))

    profiles = {
        "detect": [
            {"engine": "ov:GPU.0", "fps": 90.0, "p95": 11.0, "requests": 2, "batchSize": 1, "ok": True},
            {"engine": "ort_cuda", "fps": 140.0, "p95": 9.0, "requests": 2, "batchSize": 1, "ok": True},
            {"engine": "ov:NPU", "fps": 30.0, "p95": 35.0, "requests": 1, "batchSize": 1, "ok": False},
        ],
        "embed": [
            {"engine": "ov:NPU", "fps": 180.0, "p95": 6.0, "requests": 2, "batchSize": 2, "ok": True},
            {"engine": "ort_cuda", "fps": 220.0, "p95": 5.0, "requests": 2, "batchSize": 4, "ok": True},
        ],
    }
    low = ovp.decide_pipeline(4, 10.0, profiles, cfg)
    t.ok(low["mode"] == "single" and low["sustains"]
         and [l["engine"] for l in low["stages"]["detect"]] == ["ov:GPU.0"]
         and [l["engine"] for l in low["stages"]["embed"]] == ["ov:NPU"],
         "4 cams x 10 fps fits on iGPU det + NPU embed (single mode, RTX stays free)", repr(low))

    high = ovp.decide_pipeline(12, 10.0, profiles, cfg)
    t.ok(high["mode"] == "spread" and high["sustains"]
         and [l["engine"] for l in high["stages"]["detect"]] == ["ov:GPU.0", "ort_cuda"]
         and [l["engine"] for l in high["stages"]["embed"]] == ["ov:NPU"],
         "12 cams x 10 fps saturates iGPU detect -> spreads detect to iGPU+CUDA while NPU embed stays single",
         repr(high))

    huge = ovp.decide_pipeline(20, 10.0, profiles, cfg)
    t.ok(huge["mode"] == "spread" and len(huge["stages"]["embed"]) == 2,
         "20 cams x 10 fps saturates NPU embed too -> spreads embed to NPU+CUDA", repr(huge))
