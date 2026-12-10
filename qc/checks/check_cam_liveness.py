"""IR + colour liveness / anti-spoof QC check with synthetic fakes only.

Proves against synthetic IR frames (no real camera, no real face photos):
  * bright shaded/textured oval in IR -> real;
  * dark IR frame (phone screen) -> fake (ir_too_dark);
  * flat uniform bright IR frame (printout) -> fake (ir_too_flat);
  * misaligned IR face centre outside RGB box + tolerance -> fake (ir_face_misaligned);
  * per-camera affine calibration learns from N single-face pairs, persists JSON,
    reuses across fresh LivenessChecker instances, and re-learns when camera or
    resolution changes;
  * mode gating: off (default for every app) skips IR/detector, enroll runs only
    at enroll/consent stages, always runs continuously;
  * unknown without IR stream, without IR face, or before calibration completes;
  * works with strobing IrCameraReader.grab_lit(), insightface-style wrappers,
    disabled embedding stub hook, and never raises on bad inputs or crashes.
"""
import copy
import json
from pathlib import Path
import sys
import tempfile
import types

import numpy as np

import qc as F

AREA = "faces"
TITLE = "IR + colour liveness calibrates, gates off/always/enroll, and separates real from phone/print fakes"
SOLO = False

sys.path.insert(0, str(F.CODE / "main_python"))
sys.path.insert(0, str(F.CODE / "tools"))
import cam_ir  # noqa: E402
import cam_liveness as L  # noqa: E402
import registry  # noqa: E402


def _make_real_ir(width, height, box, bg=14.0):
    """Synthetic active-IR 3D skin face: bright shaded oval with facial texture."""
    img = np.full((height, width), bg, dtype=np.float32)
    x1, y1, x2, y2 = [float(v) for v in box]
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    rx, ry = max((x2 - x1) / 2.0, 1.0), max((y2 - y1) / 2.0, 1.0)
    yy, xx = np.ogrid[:height, :width]
    nx = (xx - cx) / rx
    ny = (yy - cy) / ry
    r2 = nx * nx + ny * ny
    mask = r2 <= 1.0
    # 3D Lambertian-like dome + subtle nose/brow/cheek contour shading
    dome = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
    texture = 22.0 * np.sin(nx * 5.0) * np.cos(ny * 4.0) + 14.0 * np.cos(nx * 9.0 + ny * 6.0)
    face_val = 95.0 + 95.0 * dome + texture
    img = np.where(mask, np.clip(face_val, 0.0, 255.0), img)
    return np.rint(img).astype(np.uint8)


def _make_dark_ir(width, height, level=8):
    """Synthetic phone-screen IR frame: emits almost no near-IR light."""
    yy, xx = np.indices((height, width))
    noise = ((xx * 3 + yy * 5) % 5).astype(np.uint8)
    return np.clip(np.full((height, width), level, dtype=np.uint8) + noise, 0, 255)


def _make_flat_print_ir(width, height, box, level=165):
    """Synthetic paper printout in IR: bright but flat/uniform across face ROI."""
    img = np.full((height, width), 20, dtype=np.uint8)
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    img[max(0, y1):min(height, y2), max(0, x1):min(width, x2)] = int(level)
    return img


def _make_glare_ir(width, height, box):
    """Synthetic saturated IR glare above brightnessMax."""
    img = np.full((height, width), 20, dtype=np.uint8)
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    img[max(0, y1):min(height, y2), max(0, x1):min(width, x2)] = 252
    return img


def _to_ir_frame(gray_u8, display_name="Logitech BRIO IR", source_id="ir-0", fmt="GRAY8"):
    h, w = gray_u8.shape
    return cam_ir.IrFrame(
        source_id=source_id,
        display_name=display_name,
        width=w,
        height=h,
        pixel_format=fmt,
        stride=w,
        data=gray_u8.tobytes(),
        timestamp=1000.0,
    )


class _FakeDetector:
    """Deterministic fake IR face detector that records calls."""

    def __init__(self, boxes_fn):
        self._boxes_fn = boxes_fn
        self.calls = 0

    def __call__(self, img):
        self.calls += 1
        return self._boxes_fn(img)


class _FakeIrReader:
    """Fake IrCameraReader exposing grab_lit(frames=...)."""

    def __init__(self, frame=None, explode=False):
        self.frame = frame
        self.explode = explode
        self.calls = 0
        self.last_frames_arg = None

    def grab_lit(self, frames=6, timeout_s=None):
        self.calls += 1
        self.last_frames_arg = frames
        if self.explode:
            raise RuntimeError("fake IR hardware read crash")
        return self.frame


class _FakeStrobeBackend:
    """Fake WinRT backend for cam_ir.IrCameraReader alternating dark and lit BRIO frames."""

    def __init__(self, frames_seq):
        self._seq = list(frames_seq)
        self._idx = 0

    def available(self):
        return True

    def list_sources(self):
        return [cam_ir.IrSource("g-brio", "s-brio", "Logitech BRIO IR", 2, 1, "dev-brio", 340, 340)]

    def open_reader(self, source):
        return {"source": source}, ""

    def acquire_frame(self, session, timeout_s=2.0):
        if not self._seq:
            return None
        fr = self._seq[self._idx % len(self._seq)]
        self._idx += 1
        return fr

    def close_reader(self, session):
        pass


def _map_gt(box, sx, sy, ox, oy):
    return (box[0] * sx + ox, box[1] * sy + oy, box[2] * sx + ox, box[3] * sy + oy)


def _cfg_with(base_raw, **overrides):
    data = copy.deepcopy(base_raw)
    for k, v in overrides.items():
        if isinstance(v, dict) and isinstance(data.get(k), dict):
            data[k].update(v)
        else:
            data[k] = v
    return data


def run(t):
    # 1. Config loads via JSONC, every app defaults to 'off', embedding stub off
    raw_cfg = registry.load(F.CODE / "config" / "liveness.json") or {}
    cfg = L.LivenessConfig.from_file(F.CODE / "config" / "liveness.json")
    t.eq(cfg.default_mode, "off", "config/liveness.json defaultMode is off")
    t.ok(bool(cfg.apps) and all(m == "off" for m in cfg.apps.values()),
         "every app in config/liveness.json defaults to off", cfg.apps)
    t.ok(cfg.embedding_enabled is False, "embedding stub hook is off by default")
    t.ok(cfg.cal_min_frames >= 3, "calibration minFrames N is configured in JSON", cfg.cal_min_frames)

    with tempfile.TemporaryDirectory() as tmpdir:
        cache_dir = Path(tmpdir) / "cal"
        rgb_frame_brio = np.zeros((720, 1280, 3), dtype=np.uint8)
        sx, sy, ox, oy = 3.2, 2.0, 96.0, 20.0
        base_ir_box = (110.0, 100.0, 210.0, 220.0)
        base_rgb_box = _map_gt(base_ir_box, sx, sy, ox, oy)
        real_ir_u8 = _make_real_ir(340, 340, base_ir_box)
        real_ir_frame = _to_ir_frame(real_ir_u8)

        # 2. Mode gating: off / enroll / always + per-task override
        det_gate = _FakeDetector(lambda _img: [base_ir_box])
        rdr_gate = _FakeIrReader(frame=real_ir_frame)
        off_checker = L.LivenessChecker(detector=det_gate, ir_reader=rdr_gate, cache_dir=cache_dir)
        r_off = off_checker.check(rgb_frame_brio, base_rgb_box, app="faces")
        t.eq((r_off.state, r_off.reason), ("unknown", "mode_off"),
             "default off mode returns unknown(mode_off)")
        t.eq((det_gate.calls, rdr_gate.calls), (0, 0),
             "off mode never touches IR reader or detector")

        enroll_cfg = _cfg_with(raw_cfg, apps={"faces": "enroll"}, tasks={"door-watch": "always"})
        enroll_checker = L.LivenessChecker(
            detector=det_gate, ir_reader=rdr_gate, config=enroll_cfg, cache_dir=cache_dir
        )
        r_watch = enroll_checker.check(rgb_frame_brio, base_rgb_box, app="faces", stage="watch")
        t.eq((r_watch.state, r_watch.reason), ("unknown", "not_enroll_stage"),
             "enroll mode skips continuous watch stage")
        t.eq((det_gate.calls, rdr_gate.calls), (0, 0),
             "enroll mode does not touch IR reader or detector outside enroll/consent")

        r_enr = enroll_checker.check(rgb_frame_brio, base_rgb_box, app="faces", stage="enroll")
        t.eq((r_enr.state, r_enr.reason), ("unknown", "not_calibrated"),
             "enroll mode runs during enroll stage (first sample -> not_calibrated)")
        t.eq((det_gate.calls, rdr_gate.calls), (1, 1),
             "enroll stage invokes IR reader and detector once")
        t.eq(rdr_gate.last_frames_arg, cfg.lit_grab_frames,
             "grab_lit receives litGrabFrames from config")

        r_consent = enroll_checker.check(rgb_frame_brio, base_rgb_box, app="faces", stage="consent")
        t.eq((r_consent.state, r_consent.reason), ("unknown", "not_calibrated"),
             "consent stage also activates enroll mode")
        t.eq(det_gate.calls, 2, "consent stage invoked detector")

        # Per-task override ('door-watch': 'always') overrides app='faces' ('enroll')
        r_task = enroll_checker.check(rgb_frame_brio, base_rgb_box, app="faces", task="door-watch", stage="watch")
        t.eq(r_task.reason, "not_calibrated", "per-task 'always' overrides app 'enroll' during watch")
        t.eq(det_gate.calls, 3, "task override invoked detector")

        # 3. Unknown without IR stream, without IR frame, or without IR face
        always_cfg = _cfg_with(raw_cfg, apps={"faces": "always"})
        no_ir_checker = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: [base_ir_box]),
            ir_reader=None, config=always_cfg, cache_dir=cache_dir,
        )
        r_no_stream = no_ir_checker.check(rgb_frame_brio, base_rgb_box, app="faces")
        t.eq((r_no_stream.state, r_no_stream.reason), ("unknown", "no_ir_stream"),
             "no IR stream returns unknown(no_ir_stream)")

        empty_rdr = _FakeIrReader(frame=None)
        r_no_frame = no_ir_checker.check(rgb_frame_brio, base_rgb_box, app="faces", ir_reader=empty_rdr)
        t.eq((r_no_frame.state, r_no_frame.reason), ("unknown", "no_ir_frame"),
             "IR reader returning None yields unknown(no_ir_frame)")

        no_face_checker = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: []),
            config=always_cfg, cache_dir=cache_dir,
        )
        r_no_face = no_face_checker.check(rgb_frame_brio, base_rgb_box, real_ir_frame, app="faces")
        t.eq((r_no_face.state, r_no_face.reason), ("unknown", "no_ir_face"),
             "no detected IR face yields unknown(no_ir_face)")

        # 4. Calibration learn (BRIO 340x340 -> 1280x720), multi-face ignored, JSON persisted & reused
        cal_cache = Path(tmpdir) / "cal_brio"
        current_ir_box = [base_ir_box]
        det_brio = _FakeDetector(lambda _img: list(current_ir_box))
        checker = L.LivenessChecker(detector=det_brio, config=always_cfg, cache_dir=cal_cache)

        # Multi-face pair must NOT count toward calibration
        current_ir_box[:] = [base_ir_box, (10.0, 10.0, 60.0, 70.0)]
        r_multi = checker.check(
            rgb_frame_brio, base_rgb_box, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_multi.state, r_multi.reason), ("unknown", "not_calibrated_multi_face"),
             "multiple IR faces do not trigger single-face calibration")

        # Feed N moving single-face pairs
        n_frames = cfg.cal_min_frames
        shifts = [(-40, -30), (-20, -15), (0, 0), (25, 18), (45, 32)]
        while len(shifts) < n_frames:
            shifts.append((10 * len(shifts), 8 * len(shifts)))
        results_cal = []
        for dx, dy in shifts[:n_frames]:
            ibox = (
                base_ir_box[0] + dx, base_ir_box[1] + dy,
                base_ir_box[2] + dx, base_ir_box[3] + dy,
            )
            rbox = _map_gt(ibox, sx, sy, ox, oy)
            current_ir_box[:] = [ibox]
            ir_fr = _to_ir_frame(_make_real_ir(340, 340, ibox))
            results_cal.append(
                checker.check(rgb_frame_brio, rbox, ir_fr, camera_key="Logitech BRIO", app="faces")
            )
        t.ok(all(r.state == "unknown" and r.reason == "not_calibrated" for r in results_cal[:-1]),
             "first N-1 pairs stay unknown(not_calibrated)", results_cal[:-1])
        t.eq((results_cal[-1].state, results_cal[-1].reason), ("real", "ok"),
             "Nth pair finishes calibration and evaluates real face")

        cal = checker.get_calibration("Logitech BRIO", (1280, 720), (340, 340))
        t.ok(cal is not None, "calibration is available after N single-face pairs")
        t.ok(abs(cal.scale_x - sx) < 0.05 and abs(cal.scale_y - sy) < 0.05
             and abs(cal.offset_x - ox) < 5.0 and abs(cal.offset_y - oy) < 5.0,
             "learned affine scale+offset matches ground truth", cal)
        cal_files = list(cal_cache.glob("*.json"))
        t.eq(len(cal_files), 1, "calibration JSON persisted to cache dir")

        # Reuse across a brand-new LivenessChecker instance (loads JSON on frame 1)
        current_ir_box[:] = [base_ir_box]
        reused = L.LivenessChecker(detector=det_brio, config=always_cfg, cache_dir=cal_cache)
        r_reused = reused.check(
            rgb_frame_brio, base_rgb_box, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_reused.state, r_reused.reason), ("real", "ok"),
             "fresh LivenessChecker reuses saved JSON calibration on frame 1")
        t.ok(r_reused.score > 0.5, "real face score > 0.5", r_reused.score)

        # 5. Real vs fake decisions on calibrated camera
        # 5a. Dark IR frame = phone screen -> fake (ir_too_dark)
        dark_frame = _to_ir_frame(_make_dark_ir(340, 340))
        r_phone = reused.check(
            rgb_frame_brio, base_rgb_box, dark_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_phone.state, r_phone.reason), ("fake", "ir_too_dark"),
             "dark IR frame (phone screen) is rejected as fake(ir_too_dark)")
        t.ok(r_phone.score <= cfg.fake_score_max, "dark phone score <= fakeScoreMax", r_phone.score)

        # 5b. Flat uniform bright IR frame = printout -> fake (ir_too_flat)
        flat_frame = _to_ir_frame(_make_flat_print_ir(340, 340, base_ir_box))
        r_print = reused.check(
            rgb_frame_brio, base_rgb_box, flat_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_print.state, r_print.reason), ("fake", "ir_too_flat"),
             "flat uniform bright IR frame (printout) is rejected as fake(ir_too_flat)")
        t.ok(r_print.score <= cfg.fake_score_max, "flat print score <= fakeScoreMax", r_print.score)

        # 5c. Saturated glare -> fake (ir_too_bright)
        glare_frame = _to_ir_frame(_make_glare_ir(340, 340, base_ir_box))
        r_glare = reused.check(
            rgb_frame_brio, base_rgb_box, glare_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_glare.state, r_glare.reason), ("fake", "ir_too_bright"),
             "saturated IR glare is rejected as fake(ir_too_bright)")

        # 5d. Misaligned IR face (centre maps outside RGB box + tolerance) -> fake (ir_face_misaligned)
        shifted_rgb = (base_rgb_box[0] + 450.0, base_rgb_box[1], base_rgb_box[2] + 450.0, base_rgb_box[3])
        r_mis = reused.check(
            rgb_frame_brio, shifted_rgb, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_mis.state, r_mis.reason), ("fake", "ir_face_misaligned"),
             "IR face centre outside RGB box + tolerance rejected as fake(ir_face_misaligned)")

        # 6. Re-learn automatically when resolution or camera changes (laptop FHD IR 640x360, stationary)
        rgb_1080 = np.zeros((1080, 1920, 3), dtype=np.uint8)
        r_res_chg = reused.check(
            rgb_1080, base_rgb_box, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_res_chg.state, r_res_chg.reason), ("unknown", "not_calibrated"),
             "RGB resolution change invalidates saved calibration and triggers re-learn")

        # Stationary calibration on laptop FHD IR 640x360 -> 1920x1080 (box-size ratio path)
        lap_ir_box = (220.0, 90.0, 360.0, 250.0)
        lap_sx, lap_sy, lap_ox, lap_oy = 3.0, 3.0, 12.0, -6.0
        lap_rgb_box = _map_gt(lap_ir_box, lap_sx, lap_sy, lap_ox, lap_oy)
        lap_ir_frame = _to_ir_frame(
            _make_real_ir(640, 360, lap_ir_box), display_name="FHD IR Camera", source_id="ir-lap"
        )
        lap_det = _FakeDetector(lambda _img: [lap_ir_box])
        lap_checker = L.LivenessChecker(detector=lap_det, config=always_cfg, cache_dir=cal_cache)
        lap_res = None
        for _ in range(n_frames):
            lap_res = lap_checker.check(rgb_1080, lap_rgb_box, lap_ir_frame, camera_key="FHD IR Camera", app="faces")
        t.eq((lap_res.state, lap_res.reason), ("real", "ok"),
             "stationary laptop 640x360 IR calibrates via box-size ratio and passes real")

        # 7. Real cam_ir.IrCameraReader.grab_lit() integration with strobing BRIO frames
        #    plus insightface-style .detect() -> (bboxes, kpss) wrapper
        strobe_seq = [_to_ir_frame(_make_dark_ir(340, 340)), real_ir_frame]
        ir_reader = cam_ir.IrCameraReader(backend=_FakeStrobeBackend(strobe_seq))
        t.ok(ir_reader.open(), "fake strobing IrCameraReader opens")

        class _InsightFaceDetStub:
            def detect(self, _img):
                return np.array([[*base_ir_box, 0.99]], dtype=np.float32), None

        strobe_checker = L.LivenessChecker(
            detector=_InsightFaceDetStub(),
            ir_reader=ir_reader,
            config=always_cfg,
            cache_dir=cal_cache,
        )
        r_strobe = strobe_checker.check(
            rgb_frame_brio, base_rgb_box, camera_key="Logitech BRIO", app="faces"
        )
        ir_reader.close()
        t.eq((r_strobe.state, r_strobe.reason), ("real", "ok"),
             "strobing IrCameraReader.grab_lit() picks lit frame and InsightFace .detect() wrapper passes real")

        # 8. Optional embedding stub hook: off by default, active only when config enables it
        emb_calls = []
        emb_off_checker = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: [base_ir_box]),
            config=always_cfg,
            cache_dir=cal_cache,
            embedding_hook=lambda *_args: (emb_calls.append(1) or 0.0),
        )
        r_emb_off = emb_off_checker.check(
            rgb_frame_brio, base_rgb_box, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_emb_off.state, len(emb_calls)), ("real", 0),
             "disabled embedding stub hook is never invoked")

        emb_on_cfg = _cfg_with(always_cfg, embeddingHook={"enabled": True, "minCosineSimilarity": 0.5})
        emb_on_checker = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: [base_ir_box]),
            config=emb_on_cfg,
            cache_dir=cal_cache,
            embedding_hook=lambda *_args: 0.1,
        )
        r_emb_fail = emb_on_checker.check(
            rgb_frame_brio, base_rgb_box, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_emb_fail.state, r_emb_fail.reason), ("fake", "embedding_mismatch"),
             "enabled embedding hook rejects low similarity as fake(embedding_mismatch)")

        # 9. Data-driven threshold check: tightening brightnessMin in config rejects real frame with no code edit
        strict_cfg = _cfg_with(always_cfg, irCues={"brightnessMin": 220.0, "brightnessMax": 245.0})
        strict_checker = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: [base_ir_box]),
            config=strict_cfg,
            cache_dir=cal_cache,
        )
        r_strict = strict_checker.check(
            rgb_frame_brio, base_rgb_box, real_ir_frame, camera_key="Logitech BRIO", app="faces"
        )
        t.eq((r_strict.state, r_strict.reason), ("fake", "ir_too_dark"),
             "config threshold change takes effect without Python edits")

        # 10. Never raises on crashing detector, crashing reader, corrupt cache JSON, or malformed frames
        def _boom_det(_img):
            raise RuntimeError("detector exploded")

        boom_checker = L.LivenessChecker(detector=_boom_det, config=always_cfg, cache_dir=cal_cache)
        r_boom = boom_checker.check(rgb_frame_brio, base_rgb_box, real_ir_frame, app="faces")
        t.eq(r_boom.state, "unknown", "crashing detector returns unknown and never raises")

        boom_rdr = _FakeIrReader(explode=True)
        r_rdr_boom = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: [base_ir_box]),
            ir_reader=boom_rdr, config=always_cfg, cache_dir=cal_cache,
        ).check(rgb_frame_brio, base_rgb_box, app="faces")
        t.eq(r_rdr_boom.state, "unknown", "crashing IR reader returns unknown and never raises")

        bad_cache = Path(tmpdir) / "corrupt"
        bad_cache.mkdir(parents=True, exist_ok=True)
        (bad_cache / "broken_cam.json").write_text("{not valid json", encoding="utf-8")
        corrupt_checker = L.LivenessChecker(
            detector=_FakeDetector(lambda _img: [base_ir_box]),
            config=always_cfg, cache_dir=bad_cache,
        )
        r_corrupt = corrupt_checker.check(
            rgb_frame_brio, base_rgb_box, real_ir_frame, camera_key="broken_cam", app="faces"
        )
        t.eq((r_corrupt.state, r_corrupt.reason), ("unknown", "not_calibrated"),
             "corrupt calibration JSON is ignored safely without raising")

        bad_frame = cam_ir.IrFrame("s", "bad", 340, 340, "GRAY8", 340, b"\x00\x01", 0.0)
        r_bad_ir = reused.check(rgb_frame_brio, base_rgb_box, bad_frame, app="faces")
        t.eq((r_bad_ir.state, r_bad_ir.reason), ("unknown", "invalid_ir_frame"),
             "truncated IR frame bytes return unknown(invalid_ir_frame) safely")

        r_nan = reused.check(rgb_frame_brio, (float("nan"), 0, 100, 100), real_ir_frame, app="faces")
        t.eq((r_nan.state, r_nan.reason), ("unknown", "no_rgb_face"),
             "NaN RGB box returns unknown(no_rgb_face) safely")
