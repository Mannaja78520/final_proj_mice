"""Simulated camera face range sweep QC check (fake pixel-reading detector, no real photos/ML).

Proves against a deterministic pixel-reading fake detector:
  * RangeFormula.face_px() / distance_for_px() match exact pinhole projection and reject invalid inputs;
  * config/cam_range_sim.json holds all cameras, det sizes, tiling modes, distances and 0.15 m face width,
    while matchThreshold and default detSize come from config/face_openvino.json (single source of truth);
  * FrameSynthesizer scales faces to the exact requested face_px and restores reused canvases without ghosts;
  * TileGrid generates overlapping ROI crops, guards overlap >= 1.0, and deduplicates merged detections;
  * RangeSimulator shows monotonically larger range for narrower FOV, higher resolution, larger detSize,
    and 2x2 ROI tiling vs off, separates detection from identification, counts wrong-person matches, and
    works with new data-only camera/tiling entries;
  * FacePhotoSource strictly excludes APOE / Kittifirst tokens in paths and DB rows;
  * BenchLockGuard holds and releases BENCH_LOCK + plan.py RUNNING even on exception.
"""
import copy
import math
import sqlite3
import sys
import tempfile
from pathlib import Path

import numpy as np

import qc as F

AREA = "faces"
TITLE = "Camera face range simulation formula, tiling, fake-detector range ordering, privacy filter and lock guard"
SOLO = False

_PERSON_COLORS = (
    ("fake0", (190, 190, 245), np.array([1.0, 0.0, 0.0, 0.0], np.float32)),
    ("fake1", (190, 245, 190), np.array([0.0, 1.0, 0.0, 0.0], np.float32)),
    ("fake2", (245, 190, 190), np.array([0.0, 0.0, 1.0, 0.0], np.float32)),
)


def _make_fake_photos(sim_mod):
    photos = []
    gallery = {}
    for pid, bgr, emb in _PERSON_COLORS:
        img = np.full((240, 240, 3), 128, dtype=np.uint8)
        # Bright face rectangle spanning x=[60,180), y=[40,160) -> width 120 px.
        img[40:160, 60:180, 0] = bgr[0]
        img[40:160, 60:180, 1] = bgr[1]
        img[40:160, 60:180, 2] = bgr[2]
        photos.append(sim_mod.EnrolledPhoto(pid, img, (60.0, 40.0, 180.0, 160.0), emb))
        gallery[pid] = emb
    return photos, gallery


class _FakePixelDetector:
    """Reads actual tile pixels to simulate SCRFD det_size downscaling and ArcFace recognition."""

    def __init__(self, sim_mod, det_size, min_det_eff_px=12.0, min_id_eff_px=18.0, force_wrong=False):
        self._sim = sim_mod
        self.det_size = int(det_size)
        self.min_det_eff_px = float(min_det_eff_px)
        self.min_id_eff_px = float(min_id_eff_px)
        self.force_wrong = bool(force_wrong)
        self.runtime = f"fake:{self.det_size}"
        self.seen_shapes = []

    def detect_and_embed(self, tile_img):
        h, w = tile_img.shape[:2]
        self.seen_shapes.append((w, h))
        mask = tile_img.max(axis=2) > 175
        ys, xs = np.where(mask)
        if xs.size < 4:
            return []
        x1, x2 = float(xs.min()), float(xs.max() + 1)
        y1, y2 = float(ys.min()), float(ys.max() + 1)
        rect_w = x2 - x1
        scale_to_det = min(1.0, float(self.det_size) / float(max(h, w)))
        eff_px = rect_w * scale_to_det
        if eff_px < self.min_det_eff_px:
            return []
        if eff_px >= self.min_id_eff_px:
            patch = tile_img[int(y1):int(y2), int(x1):int(x2)]
            means = patch.reshape(-1, 3).mean(axis=0)  # B, G, R
            ch = int(np.argmax(means))
            if self.force_wrong:
                ch = (ch + 1) % 3
            # Map dominant channel (R=2->idx0, G=1->idx1, B=0->idx2) back to _PERSON_COLORS embeddings.
            emb = np.zeros(4, dtype=np.float32)
            emb[2 - ch] = 1.0
        else:
            emb = np.array([0.2, 0.2, 0.2, 0.938], dtype=np.float32)  # cosine 0.2 < 0.45
        return [self._sim.DetectedFace((x1, y1, x2, y2), 0.95, emb)]


def run(t):
    tools_dir = str(F.CODE / "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import cam_range_sim as sim

    _check_formula(t, sim)
    cfg = _check_config(t, sim)
    _check_tiles(t, sim)
    _check_synth(t, sim)
    _check_simulator(t, sim, cfg)
    _check_photo_privacy(t, sim)
    _check_bench_lock(t, sim)


def _check_formula(t, sim):
    Fml = sim.RangeFormula
    px_65 = Fml.face_px(3840, 2.0, 65.0, 0.15)
    want_65 = 3840.0 * 0.15 / (2.0 * 2.0 * math.tan(math.radians(65.0) / 2.0))
    t.ok(abs(px_65 - want_65) < 1e-6, "face_px matches pinhole formula for BRIO 4K FOV 65 at 2 m",
         f"got={px_65:.4f} want={want_65:.4f}")
    px_78 = Fml.face_px(3840, 2.0, 78.0, 0.15)
    px_90 = Fml.face_px(3840, 2.0, 90.0, 0.15)
    t.ok(px_65 > px_78 > px_90, "narrower FOV yields larger face_px at same distance",
         f"65={px_65:.1f} 78={px_78:.1f} 90={px_90:.1f}")
    px_4m = Fml.face_px(3840, 4.0, 65.0, 0.15)
    t.ok(abs(px_65 / px_4m - 2.0) < 1e-6, "doubling distance halves face_px", f"ratio={px_65 / px_4m:.6f}")
    inv_d = Fml.distance_for_px(3840, px_78, 78.0, 0.15)
    t.ok(abs(inv_d - 2.0) < 1e-6, "distance_for_px is exact inverse of face_px", f"got={inv_d:.6f}")
    bad = 0
    for args in ((0, 2.0, 78.0), (1920, 0, 78.0), (1920, 2.0, 0.0), (1920, 2.0, 180.0), (1920, 2.0, 78.0, -0.1)):
        try:
            Fml.face_px(*args)
        except ValueError:
            bad += 1
    t.eq(bad, 5, "RangeFormula.face_px rejects all invalid pinhole inputs")


def _check_config(t, sim):
    cfg = sim.SimConfig.load()
    ov = sim._load_jsonc(sim.DEFAULT_OV_CONFIG)
    t.eq(cfg.face_width_m, 0.15, "config/cam_range_sim.json sets adult faceWidthM=0.15")
    t.eq(cfg.match_threshold, float(ov["matchThreshold"]),
         "matchThreshold is read from config/face_openvino.json (single source)")
    t.eq(cfg.default_det_size, int(ov["detSize"]),
         "default detSize is read from config/face_openvino.json (single source)")
    cam_names = {c.name for c in cfg.cameras}
    for want in ("brio_4k_fov65", "brio_4k_fov78", "brio_4k_fov90",
                 "brio_1080p_fov78", "brio_720p_fov78", "laptop_fhd_1080p_fov78"):
        t.ok(want in cam_names, f"camera {want} present in config/cam_range_sim.json", sorted(cam_names))
    t.eq(cfg.det_sizes, [320, 480, 640, 960], "detSizes covers 320/480/640/960")
    t.eq([m.name for m in cfg.tiling_modes], ["off", "2x2"], "tilingModes covers off and 2x2")
    t.ok(len(cfg.distances_m) >= 6 and cfg.distances_m == sorted(cfg.distances_m),
         "distancesM is a sorted sweep list", repr(cfg.distances_m))
    return cfg


def _check_tiles(t, sim):
    off = sim.TileGrid.tiles(1920, 1080, sim.TilingSpec("off", 1, 1, 0.0))
    t.eq(off, [(0, 0, 1920, 1080)], "off tiling returns single full-frame tile")
    grid = sim.TileGrid.tiles(3840, 2160, sim.TilingSpec("2x2", 2, 2, 0.2))
    t.eq(len(grid), 4, "2x2 tiling returns 4 tiles")
    t.ok(grid[0][0] == 0 and grid[1][2] == 3840 and grid[0][2] > grid[1][0],
         "2x2 tiles cover full width and overlap horizontally", repr(grid))
    t.ok(grid[0][1] == 0 and grid[2][3] == 2160 and grid[0][3] > grid[2][1],
         "2x2 tiles cover full height and overlap vertically", repr(grid))
    raised = False
    try:
        sim.TileGrid.tiles(1920, 1080, sim.TilingSpec("bad", 2, 2, 1.0))
    except ValueError:
        raised = True
    t.ok(raised, "TileGrid rejects overlap >= 1.0", "must guard against infinite tile count")
    merged = sim.TileGrid.merge_detections([
        sim.DetectedFace((100, 100, 200, 200), 0.7, None),
        sim.DetectedFace((102, 101, 202, 201), 0.95, None),
        sim.DetectedFace((500, 500, 600, 600), 0.8, None),
    ])
    t.eq(len(merged), 2, "merge_detections deduplicates overlapping boxes and keeps distant ones")
    t.eq(merged[0].score, 0.95, "merge_detections retains highest-score detection")


def _check_synth(t, sim):
    photos, _ = _make_fake_photos(sim)
    synth = sim.FrameSynthesizer((128, 128, 128), bg_noise_std=0.0, seed=17)
    frame, gt = synth.render(photos[0], 1280, 720, 60.0, slot_seed=1)
    mask = frame.max(axis=2) > 175
    _, xs = np.where(mask)
    got_w = float(xs.max() - xs.min() + 1)
    t.ok(abs(got_w - 60.0) <= 2.0, "FrameSynthesizer scales face pixels to requested face_px",
         f"got_w={got_w} gt_w={gt[2] - gt[0]:.1f}")
    canvas, rect1, _ = synth.render_reused(None, None, photos[0], 640, 360, 40.0, slot_seed=2)
    canvas, rect2, _ = synth.render_reused(canvas, rect1, photos[1], 640, 360, 40.0, slot_seed=99)
    # Only one bright rectangle should remain after canvas reuse.
    mask2 = canvas.max(axis=2) > 175
    t.ok(int(mask2.sum()) <= 44 * 44, "render_reused restores prior patch with no ghost face",
         f"bright_px={int(mask2.sum())} rect1={rect1} rect2={rect2}")


def _check_simulator(t, sim, cfg):
    photos, gallery = _make_fake_photos(sim)
    test_cams = [
        sim.CameraSpec("brio_4k_fov65", 1920, 1080, 65.0),
        sim.CameraSpec("brio_4k_fov90", 1920, 1080, 90.0),
        sim.CameraSpec("brio_720p_fov78", 640, 360, 78.0),
    ]
    dists = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0]
    created = {}

    def make_det(sz):
        d = _FakePixelDetector(sim, sz, min_det_eff_px=12.0, min_id_eff_px=18.0)
        created[sz] = d
        return d

    runner = sim.RangeSimulator(cfg, make_det, sim.FrameSynthesizer((128, 128, 128), bg_noise_std=0.0, seed=17))
    rep = runner.run(photos, gallery, cameras=test_cams, det_sizes=[320, 640], distances_m=dists)
    by_key = {(r["camera"], r["detSize"], r["tiling"]): r for r in rep["rows"]}

    r_320_off = by_key[("brio_4k_fov65", 320, "off")]
    r_640_off = by_key[("brio_4k_fov65", 640, "off")]
    r_320_2x2 = by_key[("brio_4k_fov65", 320, "2x2")]
    r_90_off = by_key[("brio_4k_fov90", 640, "off")]
    r_720_off = by_key[("brio_720p_fov78", 640, "off")]

    t.ok(r_640_off["maxDetectedM"] > r_320_off["maxDetectedM"],
         "larger detSize (640 vs 320) increases maxDetectedM",
         f"640={r_640_off['maxDetectedM']} 320={r_320_off['maxDetectedM']}")
    t.ok(r_640_off["maxIdentifiedM"] > r_320_off["maxIdentifiedM"],
         "larger detSize (640 vs 320) increases maxIdentifiedM",
         f"640={r_640_off['maxIdentifiedM']} 320={r_320_off['maxIdentifiedM']}")
    t.ok(r_320_2x2["maxDetectedM"] > r_320_off["maxDetectedM"],
         "2x2 ROI tiling increases maxDetectedM vs off at detSize 320",
         f"2x2={r_320_2x2['maxDetectedM']} off={r_320_off['maxDetectedM']}")
    t.ok(r_320_2x2["maxIdentifiedM"] > r_320_off["maxIdentifiedM"],
         "2x2 ROI tiling increases maxIdentifiedM vs off at detSize 320",
         f"2x2={r_320_2x2['maxIdentifiedM']} off={r_320_off['maxIdentifiedM']}")
    t.ok(r_640_off["maxIdentifiedM"] > r_90_off["maxIdentifiedM"],
         "narrower FOV (65 vs 90 deg) increases maxIdentifiedM",
         f"65={r_640_off['maxIdentifiedM']} 90={r_90_off['maxIdentifiedM']}")
    t.ok(r_640_off["maxIdentifiedM"] > r_720_off["maxIdentifiedM"],
         "higher resolution gives larger maxIdentifiedM",
         f"hi={r_640_off['maxIdentifiedM']} lo={r_720_off['maxIdentifiedM']}")
    for row in rep["rows"]:
        t.ok(row["maxDetectedM"] >= row["maxIdentifiedM"],
             f"maxDetectedM >= maxIdentifiedM for {row['camera']}/{row['detSize']}/{row['tiling']}",
             f"det={row['maxDetectedM']} id={row['maxIdentifiedM']}")
        lat = row["latencyMs"]
        t.ok(lat["frames"] > 0 and 0.0 <= lat["p50"] <= lat["p95"],
             f"valid latency stats for {row['camera']}/{row['detSize']}/{row['tiling']}", repr(lat))
    # Verify detector actually received smaller tile crops in 2x2 mode.
    t.ok(any(w < 1920 for w, _ in created[320].seen_shapes),
         "2x2 tiling actually passes cropped tiles to detector", repr(set(created[320].seen_shapes)))

    # Wrong-person match must count as wrong, never identified.
    wrong_sim = sim.RangeSimulator(
        cfg,
        lambda sz: _FakePixelDetector(sim, sz, min_det_eff_px=10.0, min_id_eff_px=12.0, force_wrong=True),
        sim.FrameSynthesizer((128, 128, 128), bg_noise_std=0.0, seed=17),
    )
    wrep = wrong_sim.run(photos, gallery, cameras=[test_cams[0]], det_sizes=[640],
                         tiling_modes=[sim.TilingSpec("off", 1, 1, 0.0)], distances_m=[1.0])
    d0 = wrep["rows"][0]["distances"][0]
    t.ok(d0["detected"] == 3 and d0["identified"] == 0 and d0["wrong"] == 3,
         "wrong-person matches are counted in wrong and never in identified", repr(d0))

    # Data-driven extensibility: adding a new camera & 3x3 tiling in config data works with zero code edits.
    raw = copy.deepcopy(sim._load_jsonc(sim.DEFAULT_CONFIG))
    raw["cameras"].append({"name": "custom_tele_50", "width": 1920, "height": 1080, "hFovDeg": 50.0})
    raw["tilingModes"].append({"name": "3x3", "cols": 3, "rows": 3, "overlap": 0.15})
    ext_cfg = sim.SimConfig(raw, sim._load_jsonc(sim.DEFAULT_OV_CONFIG))
    ext_cam = [c for c in ext_cfg.cameras if c.name == "custom_tele_50"]
    ext_tile = [m for m in ext_cfg.tiling_modes if m.name == "3x3"]
    ext_rep = sim.RangeSimulator(
        ext_cfg, lambda sz: _FakePixelDetector(sim, sz),
        sim.FrameSynthesizer((128, 128, 128), bg_noise_std=0.0, seed=17),
    ).run(photos[:1], gallery, cameras=ext_cam, det_sizes=[320], tiling_modes=ext_tile, distances_m=[2.0])
    t.eq(ext_rep["rows"][0]["camera"], "custom_tele_50", "data-added camera runs without code edit")
    t.eq(ext_rep["rows"][0]["tiling"], "3x3", "data-added 3x3 tiling runs without code edit")


def _check_photo_privacy(t, sim):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder = root / "_photo_test"
        folder.mkdir()
        for name in ("apoe_01.jpg", "Kittifirst_face.jpg", "known_safe.jpg", "noface.jpg"):
            (folder / name).write_bytes(b"\xff\xd8\xff\xe0")
        src = sim.FacePhotoSource([str(folder)], ["apoe", "kittifirst", "kitti"], root=root)
        got = src.discover(max_photos=10)
        names = [p.name for _, p, _ in got["candidates"]]
        t.eq(names, ["known_safe.jpg"], "FacePhotoSource skips APOE, Kittifirst, and noface files")

        # Also verify SQLite metadata filtering excludes APOE/Kittifirst rows.
        friend = root / "friend_app"
        (friend / "database").mkdir(parents=True)
        (friend / "storage" / "p").mkdir(parents=True)
        (friend / "storage" / "p" / "ok.jpg").write_bytes(b"\xff\xd8")
        (friend / "storage" / "p" / "apoe.jpg").write_bytes(b"\xff\xd8")
        c = sqlite3.connect(str(friend / "database" / "app.db"))
        c.execute("create table person (id text, first_name text, image_path text, embedding blob)")
        vec = np.array([1.0, 0.0, 0.0, 0.0], np.float32).tobytes()
        c.execute("insert into person values ('1', 'Safe User', 'p/ok.jpg', ?)", (vec,))
        c.execute("insert into person values ('2', 'APOE Subject', 'p/ok.jpg', ?)", (vec,))
        c.execute("insert into person values ('3', 'Kittifirst Guest', 'p/apoe.jpg', ?)", (vec,))
        c.commit()
        c.close()
        src2 = sim.FacePhotoSource([str(friend)], ["apoe", "kittifirst", "kitti"], root=root)
        got2 = src2.discover(max_photos=10)
        t.eq(len(got2["candidates"]), 1, "SQLite photo source excludes APOE and Kittifirst records")
        t.eq(len(got2["gallery"]), 1, "SQLite gallery excludes APOE and Kittifirst embeddings")


def _check_bench_lock(t, sim):
    with tempfile.TemporaryDirectory() as tmp:
        lock = Path(tmp) / "BENCH_LOCK"
        calls = []

        def fake_plan(args):
            calls.append(list(args))
            if args == ["show"]:
                return 0, "RUNNING: QC finished: 10 passed, 0 failed, started 2026-12-02 14:34\n"
            return 0, "ok\n"

        guard = sim.BenchLockGuard(lock, "gemini:test-sim", "camcaps range sim", retry_sec=0.01, plan_runner=fake_plan)
        busy_guard = sim.BenchLockGuard(
            lock, "gemini:test-sim", "camcaps range sim", retry_sec=0.01,
            plan_runner=lambda a: (0, "RUNNING: other bench, started 2026-12-02 14:30\n"),
        )
        t.ok(not guard._plan_is_busy(), "QC finished line in plan.py show is treated as idle", "")
        t.ok(busy_guard._plan_is_busy(), "active RUNNING line in plan.py show is treated as busy", "")
        calls.clear()
        try:
            with guard:
                t.ok(lock.is_file(), "BenchLockGuard creates BENCH_LOCK while running", str(lock))
                t.contains(lock.read_text(encoding="utf-8"), "gemini:test-sim",
                           "BenchLockGuard writes session name into BENCH_LOCK")
                raise RuntimeError("boom")
        except RuntimeError:
            pass
        t.ok(not lock.exists(), "BenchLockGuard removes BENCH_LOCK on exit/exception", str(lock))
        t.eq(calls, [["show"], ["running", "camcaps range sim"], ["running", "--clear"]],
             "BenchLockGuard checks plan.py show, sets running, and clears on exit")
