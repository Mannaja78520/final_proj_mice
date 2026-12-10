"""Opt-in friend engine OpenVINO live pool and StagedPipeline bridge (fakes only).

Why (handoff/tasks/friend-ov-lane-1202.md, 2026-12-02): verifies apps/faces/friend_ov_lane.py
and config/face_openvino.json liveLane keys without touching real hardware or the friend's main
branch:
- OFF by default (liveLane.enabled=false, mode='off', init_live returns None) so the friend's
  main behaviour is unchanged unless opted in;
- LiveAppPool picks whichever app+lock slot is free so concurrent live callers overlap,
  respects timeout (TimeoutError), and releases locks on exception;
- PipelineBridge wraps ov_pipeline.StagedPipeline (reusing PR #319 with zero duplication),
  returns L2-normalized float32 embeddings + exact bboxes/scores + timings, handles 0-face
  frames, isolates concurrent callers across slots, and times out cleanly;
- FriendLaneController activates 'pool' (with or without primary live app) and 'pipeline'
  modes and shuts down cleanly via close().
"""
import concurrent.futures
import os
import sys
import threading
import time
from pathlib import Path

import numpy as np

TITLE = "Friend engine opt-in OpenVINO live pool and StagedPipeline bridge"


def run(t):
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "apps" / "faces"))
    import friend_ov_lane as fol
    import ov_pipeline as ovp
    import ov_session as ovs

    cfg = ovs.load_config()
    _check_opt_in_default(t, fol, cfg)
    _check_mode_and_second_lane(t, fol, cfg)
    _check_live_app_pool(t, fol)
    _check_pipeline_bridge(t, fol, ovp, cfg)
    _check_controller_modes(t, fol, ovp, cfg)


def _check_opt_in_default(t, fol, cfg):
    lcfg = cfg.get("liveLane", {})
    t.ok(lcfg.get("enabled") is False, "liveLane is opt-in (enabled=false by default)", repr(lcfg))
    t.ok(lcfg.get("mode") == "off", "liveLane default mode is off", repr(lcfg))
    clean_env = {}
    t.ok(fol.resolve_mode(cfg=cfg, env=clean_env) == "off", "resolve_mode is off with clean env")
    got = fol.init_live(object(), cfg=cfg, env=clean_env)
    t.ok(got is None, "init_live returns None when disabled (friend default unchanged)", repr(got))


def _check_mode_and_second_lane(t, fol, cfg):
    t.ok(fol.resolve_mode(cfg=cfg, env={"FACE_OV_LIVE_MODE": "pool"}) == "pool", "env FACE_OV_LIVE_MODE=pool")
    t.ok(fol.resolve_mode(cfg=cfg, env={"FACE_OV_LIVE_MODE": "pipeline"}) == "pipeline", "env FACE_OV_LIVE_MODE=pipeline")
    t.ok(fol.resolve_mode(cfg=cfg, env={"FACE_OV_LIVE_MODE": "bogus"}) == "off", "unknown env mode falls back to off")
    t.ok(fol.resolve_mode(cfg=cfg, env={"FACE_OV_PIPELINE": "1"}) == "pipeline", "env FACE_OV_PIPELINE=1")
    t.ok(fol.resolve_mode(cfg=cfg, env={"FACE_OV_LIVE_POOL": "1"}) == "pool", "env FACE_OV_LIVE_POOL=1")

    cfg_pool = dict(cfg, liveLane=dict(cfg["liveLane"], enabled=True, mode="pool"))
    t.ok(fol.resolve_mode(cfg=cfg_pool, env={}) == "pool", "config liveLane enabled+pool activates pool")

    sec_default = fol.parse_second_lane(cfg=cfg, env={})
    t.ok(sec_default["det"] == "GPU.0" and sec_default["rec"] == "NPU",
         "default secondLane is GPU.0 + NPU", repr(sec_default))
    sec_env = fol.parse_second_lane(cfg=cfg, env={"FACE_OV_SECOND_LANE": "det=NPU,rec=GPU.0"})
    t.ok(sec_env == {"det": "NPU", "rec": "GPU.0"}, "env FACE_OV_SECOND_LANE overrides config", repr(sec_env))


def _check_live_app_pool(t, fol):
    lock0 = threading.Lock()
    lock1 = threading.Lock()
    pool = fol.LiveAppPool([("app0", lock0, "cuda"), ("app1", lock1, "ov")])
    t.ok(len(pool) == 2, "pool holds 2 slots", repr(len(pool)))

    # Concurrent callers must run in parallel on different slots (wall < 2 * sleep)
    used_labels = []
    used_lock = threading.Lock()
    barrier = threading.Barrier(2, timeout=2.0)

    def worker():
        with pool.acquire(timeout=2.0) as (app, _lk, label):
            with used_lock:
                used_labels.append((app, label))
            barrier.wait()
            time.sleep(0.06)

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(worker)
        f2 = ex.submit(worker)
        f1.result(timeout=3.0)
        f2.result(timeout=3.0)
    wall = time.perf_counter() - t0
    t.ok(len(used_labels) == 2 and {lbl for _, lbl in used_labels} == {"cuda", "ov"},
         "LiveAppPool spreads concurrent callers across both free slots", repr(used_labels))
    t.ok(wall < 0.25, "parallel slot acquire did not serialize", "wall=%.3fs" % wall)

    # All slots busy -> timeout raises TimeoutError
    lock0.acquire()
    lock1.acquire()
    timed_out = False
    try:
        try:
            with pool.acquire(timeout=0.05):
                pass
        except TimeoutError:
            timed_out = True
    finally:
        lock0.release()
        lock1.release()
    t.ok(timed_out, "LiveAppPool raises TimeoutError when all slots busy")

    # Exception inside context releases the slot lock
    try:
        with pool.acquire(timeout=0.5):
            raise ValueError("boom")
    except ValueError:
        pass
    got_after = False
    with pool.acquire(timeout=0.5):
        got_after = True
    t.ok(got_after, "LiveAppPool releases slot lock after caller exception")


def _make_fake_pipeline(ovp, cfg, num_cams=4, delay_s=0.002):
    def det_runner(frame):
        time.sleep(delay_s)
        tag = int(frame[0, 0, 0])
        if tag == 0:
            return np.zeros((0, 5), np.float32), np.zeros((0, 5, 2), np.float32)
        bb = np.array([[float(tag), 10.0, float(tag + 50), 60.0, 0.95]], np.float32)
        kps = np.zeros((1, 5, 2), np.float32)
        return bb, kps

    def aligner(frame, kps):
        tag = int(frame[0, 0, 0])
        return np.full((4, 4, 3), tag, np.uint8)

    def emb_runner(crops):
        time.sleep(delay_s)
        out = np.zeros((len(crops), 8), np.float32)
        for i, c in enumerate(crops):
            tag = int(c[0, 0, 0])
            out[i, tag % 8] = 3.0
            out[i, (tag + 1) % 8] = 4.0  # raw norm = 5.0 -> normed = [0.6, 0.8]
        return out

    det_lane = ovp.DeviceLane("detect", {"engine": "ov:GPU.0", "requests": 2, "batchSize": 1}, runner=det_runner)
    emb_lane = ovp.DeviceLane("embed", {"engine": "ov:NPU", "requests": 2, "batchSize": 2}, runner=emb_runner)
    pcfg = dict(cfg, pipeline=dict(cfg["pipeline"], batchWaitMs=5.0, alignWorkers=2, matchWorkers=2))
    return ovp.StagedPipeline(num_cams, [det_lane], [emb_lane], cfg=pcfg, aligner=aligner)


def _check_pipeline_bridge(t, fol, ovp, cfg):
    pipe = _make_fake_pipeline(ovp, cfg, num_cams=4)
    bridge = fol.PipelineBridge(pipe, num_slots=4, default_timeout_s=2.0)
    bridge.start()
    try:
        # 0-face frame
        empty_frame = np.zeros((16, 16, 3), np.uint8)
        timings_empty = {}
        res_empty = bridge.detect(empty_frame, timings=timings_empty, timeout=2.0)
        t.ok(res_empty == [], "PipelineBridge returns [] on 0-face frame", repr(res_empty))
        t.ok("detection_ms" in timings_empty, "PipelineBridge records timings on 0-face frame", repr(timings_empty))

        # 1-face frame: normalized float32 embedding + exact bbox/score + timings
        frame3 = np.full((16, 16, 3), 3, np.uint8)
        timings = {}
        res = bridge.detect(frame3, timings=timings, timeout=2.0)
        t.ok(len(res) == 1, "PipelineBridge returns 1 detected face", repr(len(res)))
        emb, bbox, score = res[0]
        norm = float(np.linalg.norm(emb))
        t.ok(emb.dtype == np.float32 and abs(norm - 1.0) < 1e-5,
             "PipelineBridge L2-normalizes embedding to float32", "dtype=%s norm=%.6f" % (emb.dtype, norm))
        t.ok(bbox == (3.0, 10.0, 53.0, 60.0) and abs(score - 0.95) < 1e-5,
             "PipelineBridge preserves exact bbox and det_score", repr((bbox, score)))
        t.ok(timings.get("detection_ms", 0) > 0 and timings.get("embedding_ms", 0) >= 0,
             "PipelineBridge fills detection_ms and embedding_ms", repr(timings))

        # 16 concurrent callers across 4 slots -> each gets its own exact tag back
        def call_one(tag):
            fr = np.full((16, 16, 3), tag, np.uint8)
            rows = bridge.detect(fr, timeout=3.0)
            return tag, rows

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(call_one, (i % 7) + 1) for i in range(16)]
            got = [f.result(timeout=4.0) for f in futs]
        all_match = all(
            len(rows) == 1 and int(rows[0][1][0]) == tag and abs(rows[0][0][tag % 8] - 0.6) < 1e-5
            for tag, rows in got
        )
        t.ok(all_match, "16 concurrent PipelineBridge.detect calls returned exact per-frame results")
    finally:
        bridge.stop()

    # Timeout check on stalled pipeline
    slow_pipe = _make_fake_pipeline(ovp, cfg, num_cams=1, delay_s=0.3)
    slow_bridge = fol.PipelineBridge(slow_pipe, num_slots=1, default_timeout_s=0.05)
    slow_bridge.start()
    timed_out = False
    try:
        try:
            slow_bridge.detect(np.full((16, 16, 3), 2, np.uint8), timeout=0.04)
        except TimeoutError:
            timed_out = True
    finally:
        slow_bridge.stop()
    t.ok(timed_out, "PipelineBridge raises TimeoutError when pipeline stalls")


def _check_controller_modes(t, fol, ovp, cfg):
    # Pool mode with primary + second OV lane
    def fake_ov_builder(base_app, det_dev, rec_dev, det_size=(320, 320), cache_dir=None, core=None):
        return fol.OVFaceApp("det", "rec", label="OpenVINO:%s+%s" % (det_dev, rec_dev))

    ctrl_pool = fol.init_live(
        object(), primary_live_app="cuda_app", primary_live_lock=threading.Lock(),
        cfg=cfg, env={"FACE_OV_LIVE_MODE": "pool"}, ov_app_builder=fake_ov_builder)
    t.ok(ctrl_pool is not None and ctrl_pool.is_active() and ctrl_pool.mode == "pool",
         "init_live builds active pool controller", repr(ctrl_pool and ctrl_pool.status()))
    t.ok(len(ctrl_pool.pool) == 2, "pool has primary + second OV lane", repr(ctrl_pool.status()))
    t.eq(ctrl_pool.capacity(), 2, "pool admission uses both slots")
    ctrl_pool.close()
    t.ok(not ctrl_pool.is_active(), "close() deactivates pool controller")
    t.eq(ctrl_pool.capacity(), 1, "disabled admission is serial")

    # Pool mode without primary (e.g. background provider was OpenVINO so init_live_lane had no CUDA live app)
    ctrl_solo = fol.init_live(
        object(), primary_live_app=None, primary_live_lock=None,
        cfg=cfg, env={"FACE_OV_LIVE_MODE": "pool"}, ov_app_builder=fake_ov_builder)
    t.ok(ctrl_solo is not None and len(ctrl_solo.pool) == 1,
         "pool works even when primary_live_app is None (non-CUDA/CPU background)")
    ctrl_solo.close()

    # Pipeline mode
    ctrl_pipe = fol.init_live(
        object(), cfg=cfg, env={"FACE_OV_LIVE_MODE": "pipeline"},
        pipeline_builder=lambda n, c: _make_fake_pipeline(ovp, c, num_cams=n))
    t.ok(ctrl_pipe is not None and ctrl_pipe.is_active() and ctrl_pipe.mode == "pipeline",
         "init_live builds active pipeline controller", repr(ctrl_pipe and ctrl_pipe.status()))
    t.eq(ctrl_pipe.capacity(), cfg["liveLane"]["pipelineCameras"], "pipeline admission uses bridge slots")
    rows = ctrl_pipe.detect_via_pipeline(np.full((16, 16, 3), 4, np.uint8), timeout=2.0)
    t.ok(len(rows) == 1 and int(rows[0][1][0]) == 4, "controller detect_via_pipeline returns face")
    ctrl_pipe.close()
    t.ok(not ctrl_pipe.is_active(), "close() stops and deactivates pipeline controller")
