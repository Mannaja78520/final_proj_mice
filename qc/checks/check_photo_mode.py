"""Offline 24 MP tiled + multi-scale photo mode is opt-in and merges detections.

Verifies config/photo_mode.json and main_python/photo_mode.py without real
photos or GPU models: config-driven tiling, 24 MP cap, opt-in guard, seam
overlap deduplication, multi-scale recovery of tiny and large faces, and reuse
of apps/faces/friend_api.look (busy retry + kept refusal).
"""
import json
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "faces"
TITLE = "offline 24 MP tiled multi-scale photo mode is opt-in and merges faces"
SLOW = False

sys.path.insert(0, str(F.CODE / "main_python"))
import photo_mode as M  # noqa: E402


class _SyntheticSlicer:
    """Zero-dependency slicer for deterministic 24 MP tests."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.crops = 0

    def open(self, _source):
        return self.width, self.height, ("synthetic", (self.width, self.height))

    def crop_jpeg(self, _handle, tile):
        self.crops += 1
        return b"\xff\xd8" + ("%d:%d:%d:%d" % (tile.x, tile.y, tile.w, tile.h)).encode() + b"\xff\xd9"


def _make_scene_detector(truth_faces):
    """Fake detector returning faces visible inside each TileSpec.

    Simulates real detector limits: a face is detected only when its apparent
    size in the tile is between 32 px and 900 px and at least 35% of it sits
    inside the tile. Clipped faces get lower score and unknown identity.
    """
    calls = []

    def detect(_jpeg, tile):
        calls.append(tile)
        found = []
        for gt in truth_faces:
            gx1, gy1, gx2, gy2 = gt["box"]
            sx1 = gx1 * tile.scale - tile.x
            sy1 = gy1 * tile.scale - tile.y
            sx2 = gx2 * tile.scale - tile.x
            sy2 = gy2 * tile.scale - tile.y
            ix1, iy1 = max(0.0, sx1), max(0.0, sy1)
            ix2, iy2 = min(float(tile.w), sx2), min(float(tile.h), sy2)
            if ix2 <= ix1 or iy2 <= iy1:
                continue
            full_area = (sx2 - sx1) * (sy2 - sy1)
            vis_area = (ix2 - ix1) * (iy2 - iy1)
            if full_area <= 0 or (vis_area / full_area) < 0.35:
                continue
            apparent_w = sx2 - sx1
            if apparent_w < 32.0 or apparent_w > 900.0:
                continue
            clipped = (sx1 < 0 or sy1 < 0 or sx2 > tile.w or sy2 > tile.h)
            found.append({
                "who": "" if clipped else gt["who"],
                "id": "" if clipped else gt["id"],
                "known": False if clipped else gt["known"],
                "status": "unknown" if clipped else "matched",
                "box": [ix1, iy1, ix2, iy2],
                "score": 0.55 if clipped else gt["score"],
            })
        return found

    return detect, calls


def run(t):
    # 1. Shipped config/photo_mode.json loads cleanly and is opt-in only.
    cfg = M.PhotoModeConfig.from_file()
    t.eq(cfg.enabled_by_default, False, "photo mode is disabled by default")
    t.eq(cfg.opt_in_only, True, "photo mode is opt-in only")
    t.eq(cfg.max_megapixels, 24.0, "photo mode supports up to 24 MP")
    t.ok(cfg.tile_size >= 640 and 0.0 < cfg.overlap < 0.5 and len(cfg.scales) >= 2,
         "config sets tileSize, overlap, and multi-scale pyramid",
         (cfg.tile_size, cfg.overlap, cfg.scales))

    # 2. Tile parameters come from config file, not hardcoded constants.
    with tempfile.TemporaryDirectory() as tmp:
        custom_path = Path(tmp) / "photo_mode.json"
        custom_path.write_text(json.dumps({
            "enabledByDefault": False,
            "optInOnly": True,
            "maxMegapixels": 24.0,
            "tileSize": 1000,
            "overlap": 0.2,
            "scales": [1.0],
            "fullFramePass": False,
            "nmsIouThreshold": 0.5,
        }), encoding="utf-8")
        custom_cfg = M.PhotoModeConfig.from_file(custom_path)
        _ww, _wh, _ws, custom_tiles = M.TilePlanner(custom_cfg).plan(2000, 1000)
        t.eq(len(custom_tiles), 3, "custom tileSize=1000 overlap=0.2 plans 3 horizontal tiles")
        t.eq([tile.x for tile in custom_tiles], [0, 800, 1000],
             "custom tile starts follow config stride and cover right edge")

    # 2b. Invalid overlap (>= 0.85) raises ValueError.
    bad_overlap = False
    try:
        M.PhotoModeConfig.from_dict({"overlap": 0.9, "scales": [1.0]})
    except ValueError:
        bad_overlap = True
    t.ok(bad_overlap, "overlap 0.9 raises ValueError", "overlap must stay in [0.0, 0.85)")

    # 3. Opt-in guard blocks accidental real-time invocation.
    detect_fn, calls = _make_scene_detector([])
    proc = M.PhotoModeProcessor(detect_fn, config=cfg, slicer=_SyntheticSlicer(6000, 4000))
    refused = False
    try:
        proc.run("unused.jpg")
    except ValueError:
        refused = True
    t.ok(refused, "run() without opt_in=True is refused", "photo mode must be opt-in only")
    t.eq(len(calls), 0, "refused call runs zero detector passes")

    # 4. 24 MP (6000x4000) multi-scale + overlapping tiles recover small, seam, and large faces.
    truth = [
        # Distant small face (60x60): visible only at scale=1.0
        {"who": "Distant", "id": "p1", "known": True, "score": 0.91,
         "box": [2200.0, 1400.0, 2260.0, 1460.0]},
        # Medium face straddling tile 0's right seam (x=1280) at scale=1.0
        {"who": "Seam", "id": "p2", "known": True, "score": 0.94,
         "box": [1230.0, 500.0, 1370.0, 640.0]},
        # Huge close-up face (1600x1600): larger than a 1280 tile, caught by coarse/full-frame pass
        {"who": "Closeup", "id": "p3", "known": True, "score": 0.96,
         "box": [3200.0, 1800.0, 4800.0, 3400.0]},
    ]
    det24, calls24 = _make_scene_detector(truth)
    slicer24 = _SyntheticSlicer(6000, 4000)
    res24 = M.PhotoModeProcessor(det24, config=cfg, slicer=slicer24).run("24mp.jpg", opt_in=True)
    t.eq((res24.work_width, res24.work_height), (6000, 4000), "24 MP image stays full resolution")
    t.ok(len(res24.scales_used) >= 3, "multi-scale pyramid ran multiple scales", res24.scales_used)
    t.eq(len(res24.faces), 3, "all 3 faces (small, seam, close-up) merged to exactly 3 detections")
    t.eq([f["who"] for f in res24.faces], ["Closeup", "Seam", "Distant"],
         "merged faces sorted nearest-first with non-clipped identities preserved")
    seam_face = next((f for f in res24.faces if f["who"] == "Seam"), None)
    t.ok(seam_face is not None and seam_face["tileHits"] >= 2,
         "seam face was detected across overlapping tiles/scales and merged once", seam_face)
    if seam_face:
        t.ok(M.DetectionMerger.iou(seam_face["box"], truth[1]["box"]) > 0.95,
             "merged seam box maps accurately back to original 24 MP coordinates", seam_face["box"])

    # 5. Images over 24 MP (e.g. 36 MP) cap working pixels at 24 MP while preserving original boxes.
    det36, _ = _make_scene_detector([
        {"who": "Ultra", "id": "p4", "known": True, "score": 0.92,
         "box": [3000.0, 2000.0, 3200.0, 2200.0]},
    ])
    res36 = M.PhotoModeProcessor(det36, config=cfg, slicer=_SyntheticSlicer(7360, 4912)).run(
        "36mp.jpg", opt_in=True
    )
    t.ok(res36.work_width * res36.work_height <= cfg.max_pixels,
         "over-24MP image is capped at 24 MP working size",
         (res36.work_width, res36.work_height))
    t.eq(len(res36.faces), 1, "36 MP face recovered after downscale")
    if res36.faces:
        t.ok(M.DetectionMerger.iou(res36.faces[0]["box"], [3000.0, 2000.0, 3200.0, 2200.0]) > 0.9,
             "36 MP box mapped accurately back to original coordinates", res36.faces[0]["box"])

    # 6. FriendApiFaceDetector reuses apps/faces/friend_api.look: retries busy and stops on kept.
    seq = iter([
        ("busy", [], "429"),
        ("ok", [{"who": "Alice", "id": "1", "known": True, "box": [10, 10, 90, 90], "score": 0.9}], "12 ms"),
        ("kept", [], "did not say kept: false"),
        ("ok", [{"who": "ShouldNotRun", "id": "2", "known": True, "box": [10, 10, 90, 90], "score": 0.9}], "10 ms"),
    ])
    look_calls = []

    def fake_look(entry, token, jpeg, camera="", timeout=5.0):
        look_calls.append(camera)
        return next(seq)

    friend_det = M.FriendApiFaceDetector(
        entry={"api": "http://127.0.0.1:8000"},
        token="tok",
        camera="photo-mode",
        busy_retries=2,
        look_fn=fake_look,
        sleep_fn=lambda _s: None,
    )
    first_faces = friend_det.detect(b"\xff\xd8x\xff\xd9")
    t.eq(len(first_faces), 1, "FriendApiFaceDetector retries busy and returns ok faces")
    t.eq(len(look_calls), 2, "busy retry made 2 calls before ok")
    second_faces = friend_det.detect(b"\xff\xd8y\xff\xd9")
    t.eq(second_faces, [], "kept refusal returns no faces")
    t.ok(friend_det.stopped_reason.startswith("kept:"),
         "kept refusal stops detector for safety", friend_det.stopped_reason)
    third_faces = friend_det.detect(b"\xff\xd8z\xff\xd9")
    t.eq(third_faces, [], "stopped detector sends no more tiles after kept refusal")
    t.eq(len(look_calls), 3, "no fourth API call was sent after kept refusal")

    # 7. Must not build a second device router (uses apps/faces wrappers only).
    src = (F.CODE / "main_python" / "photo_mode.py").read_text(encoding="utf-8")
    t.ok("ov_session" not in src and "openvino" not in src.lower() and "CUDAExecutionProvider" not in src,
         "photo_mode.py does not build a second device router",
         "keep device routing in apps/faces wrappers")
