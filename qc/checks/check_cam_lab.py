"""Guided camera lab runner + generic lab menu + optional shortcut checks (simulated fakes only).

Guards tools/cam_lab.py, config/cam_lab.json, tools/lab_menu.py, config/lab_tests.json,
and optional desktop shortcuts in config/install_optional.json against:
  * losing config-driven distances, modes, spoof/lighting scenarios, or face_openvino.json threshold;
  * leaking real names or APOE/Kittifirst records from the read-only gallery;
  * crashing or failing to skip unsupported 4K/FOV/UVC/IR modes on non-BRIO cameras;
  * skipping 2x2 ROI tiling on 4K modes or ignoring resume checkpoints (duplicate steps);
  * breaking the generic config-driven lab test menu or the MICE Lab Test shortcut entry.
"""
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

import numpy as np

import qc as F

AREA = "faces"
TITLE = "guided camera lab runner, resume, preflight, and generic lab menu work with fakes"


class _FakeDetector:
    """Deterministic fake InsightFace detector keyed by frame pixel marker."""

    def __init__(self, known_emb, stranger_emb, face_present=True):
        self.known_emb = np.asarray(known_emb, dtype=np.float32)
        self.stranger_emb = np.asarray(stranger_emb, dtype=np.float32)
        self.face_present = face_present
        self.call_shapes = []

    def detect_and_embed(self, frame):
        import cam_range_sim
        h, w = frame.shape[:2]
        self.call_shapes.append((w, h))
        if not self.face_present:
            return []
        # Marker channel: frame[0,0,0] == 200 -> known enrolled face, 100 -> stranger
        tag = int(frame[0, 0, 0])
        emb = self.known_emb if tag >= 150 else self.stranger_emb
        # Scale box width smoothly with frame width so 4K > 1080p > cropped tile
        bw = max(24.0, round(w * 0.12, 1))
        bh = round(bw * 1.2, 1)
        x1 = round(w * 0.4, 1)
        y1 = round(h * 0.3, 1)
        return [cam_range_sim.DetectedFace((x1, y1, x1 + bw, y1 + bh), 0.91, emb)]


class _FakeFrameSource:
    """In-memory FrameSource standing in for BRIO (4K+FOV+UVC+IR) or laptop (1080p only)."""

    def __init__(self, name, usb_id, modes, controls, has_face=True, has_ir=False, tag_val=200):
        self.camera_name = name
        self.camera_usb_id = usb_id
        self._modes = list(modes)
        self._controls = set(controls)
        self.has_face = has_face
        self.has_ir = has_ir
        self.tag_val = int(tag_val)
        self.applied = []
        self.captured_modes = []
        self.ir_mode = "real"  # "real" | "phone"

    def list_modes(self):
        return list(self._modes)

    def supported_controls(self):
        return set(self._controls)

    def supports_mode(self, mode_cfg):
        import cam_lab
        return cam_lab.FrameSource.supports_mode(self, mode_cfg)

    def apply_controls(self, controls):
        self.applied.append(dict(controls or {}))
        return {k: {"applied": str(k).lower() in self._controls, "requested": v} for k, v in (controls or {}).items()}

    def capture_frames(self, mode_cfg, count=1, timeout_s=10.0):
        self.captured_modes.append(mode_cfg.get("id", "base"))
        w = int(mode_cfg.get("width", 640))
        h = int(mode_cfg.get("height", 360))
        # Keep synthetic frames lightweight in memory while preserving 4K vs 1080p distinction for tiling
        sw = 400 if w >= 3840 else 200
        sh = 225 if h >= 2160 else 120
        frame = np.full((sh, sw, 3), self.tag_val if self.has_face else 10, dtype=np.uint8)
        return [frame.copy() for _ in range(max(1, int(count)))]

    def capture_ir_frame(self):
        if not self.has_ir:
            return None
        return np.full((120, 200), 180 if self.ir_mode == "real" else 5, dtype=np.uint8)

    def close(self):
        pass


class _FakeLiveness:
    """Deterministic liveness fake separating real vs phone/printout vs no-IR."""

    def check(self, rgb_frame, rgb_box, ir_frame=None, **kwargs):
        import cam_liveness
        if ir_frame is None:
            return cam_liveness.LivenessResult("unknown", 0.0, "no_ir_frame")
        mean_ir = float(np.mean(ir_frame))
        if mean_ir >= 100.0:
            return cam_liveness.LivenessResult("real", 0.92, "ir_skin_match")
        return cam_liveness.LivenessResult("fake", 0.12, "ir_screen_dark")


def _make_fake_friend_db(base_dir, known_emb, second_emb):
    db_dir = Path(base_dir) / "database"
    db_dir.mkdir(parents=True, exist_ok=True)
    db = db_dir / "app.db"
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "CREATE TABLE person (id INTEGER PRIMARY KEY, first_name TEXT, last_name TEXT, "
            "email TEXT, image_path TEXT, embedding BLOB)"
        )
        conn.execute(
            "INSERT INTO person VALUES (1, 'Alice', 'SecretName', 'a@example.com', 'a.jpg', ?)",
            (np.asarray(known_emb, dtype=np.float32).tobytes(),),
        )
        conn.execute(
            "INSERT INTO person VALUES (2, 'Bob', 'OtherName', 'b@example.com', 'b.jpg', ?)",
            (np.asarray(second_emb, dtype=np.float32).tobytes(),),
        )
        # Excluded private names must NEVER enter the gallery
        conn.execute(
            "INSERT INTO person VALUES (3, 'APOE', 'Private', 'apoe@example.com', 'apoe/p.jpg', ?)",
            (np.asarray(known_emb, dtype=np.float32).tobytes(),),
        )
        conn.execute(
            "INSERT INTO person VALUES (4, 'Kittifirst', 'Friend', 'k@example.com', 'kitti/p.jpg', ?)",
            (np.asarray(second_emb, dtype=np.float32).tobytes(),),
        )
        conn.commit()
    finally:
        conn.close()
    return base_dir


def run(t):
    for sub in ("tools", "main_python", "apps/faces"):
        p = str(F.CODE / sub)
        if p not in sys.path:
            sys.path.insert(0, p)

    import cam_caps
    import cam_lab
    import lab_menu
    import registry

    # 1. Config contract: data-driven lists + single source of truth from face_openvino.json
    cfg = cam_lab.LabConfig.load(F.CODE / "config" / "cam_lab.json", F.CODE / "config" / "face_openvino.json")
    ov = registry.load(F.CODE / "config" / "face_openvino.json")
    t.eq(cfg.distances_m, [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0],
         "cam_lab.json has full 1..15 m lab distance list")
    mode_ids = [m["id"] for m in cfg.modes]
    t.ok({"brio_1080p30", "brio_4k30_roi2x2", "brio_fov65", "brio_fov78", "brio_fov90"} <= set(mode_ids),
         "cam_lab.json defines 1080p, 4K+2x2 ROI, and FOV 65/78/90 modes", mode_ids)
    t.eq(cfg.det_size, int(ov["detSize"]), "LabConfig reads detSize from config/face_openvino.json")
    t.eq(cfg.match_threshold, float(ov["matchThreshold"]), "LabConfig reads matchThreshold from config/face_openvino.json")
    t.ok("th" in cfg.prompts and "en" in cfg.prompts and "{distance}" in cfg.prompts["th"]["standAt"],
         "Thai and English guided prompts are configured")

    # 2. Read-only gallery excludes APOE/Kittifirst, hides real names, and scores margin accurately
    known_emb = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    second_emb = np.array([0.3, 0.95, 0.0, 0.0], dtype=np.float32)
    stranger_emb = np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float32)

    with tempfile.TemporaryDirectory(prefix="qc_camlab_") as tmp:
        tmp_path = Path(tmp)
        friend_dir = _make_fake_friend_db(tmp_path / "Face_Regonize", known_emb, second_emb)
        gal = cam_lab.ReadOnlyGallery.from_friend_db(friend_dir, cfg.excluded_tokens, cfg.match_threshold)
        t.eq(gal.count, 2, "read-only gallery loads 2 clean people and excludes APOE/Kittifirst")
        top_id, score, margin, matched = gal.match(known_emb)
        t.ok(matched and top_id == "enrolled_0001" and score > 0.99 and margin > 0.5,
             "known embedding matches anonymized ID with high score and positive margin",
             (top_id, score, margin, matched))
        t.ok("Alice" not in str(top_id) and "SecretName" not in str(top_id),
             "gallery match ID never exposes real names")
        s_id, s_score, _, s_matched = gal.match(stranger_emb)
        t.ok(not s_matched and s_id is None and s_score < cfg.match_threshold,
             "stranger embedding stays unmatched below threshold", (s_id, s_score, s_matched))

        # 3. Full BRIO-like run: 4K 2x2 ROI tiling, FOV 65/78/90 XU controls, spoof IR, lighting UVC, report + PNG chart
        cfg_tmp = cam_lab.LabConfig(dict(cfg.raw, outputDir=str(tmp_path / "out"),
                                         timing=dict(cfg.timing, waitFaceTimeoutSec=0.2, liveAutoTimeoutSec=0.1,
                                                     pollIntervalSec=0.01, framesPerMode=2, replayFramesPerMode=2)),
                                    ov, root=F.CODE)
        brio_modes = [
            cam_caps.CameraMode("vcodec", "mjpeg", 3840, 2160, 30.0, 3840, 2160, 30.0),
            cam_caps.CameraMode("vcodec", "mjpeg", 1920, 1080, 30.0, 1920, 1080, 30.0),
        ]
        brio_src = _FakeFrameSource("Logitech BRIO", "046d:085e", brio_modes,
                                    {"fov", "backlight", "exposure"}, has_face=True, has_ir=True)
        det = _FakeDetector(known_emb, stranger_emb, face_present=True)
        ev = cam_lab.FaceEvaluator(det, gal, runtime="fake:ov")
        logs = []
        runner = cam_lab.CamLabRunner(cfg_tmp, brio_src, ev, liveness_checker=_FakeLiveness(),
                                      lang="th", print_fn=logs.append, auto_mode=True)
        res = runner.run(session_name="brio_fake", distances_override=[1.0, 4.0])
        t.eq(res["distance_rows"], 10, "BRIO fake runs all 5 modes x 2 distances = 10 rows")
        t.eq(res["spoof_rows"], 3, "spoof section runs all 3 configured scenarios")
        t.eq(res["lighting_rows"], 15, "lighting section runs 3 scenes x 5 UVC variants = 15 rows")
        fov_applied = [c.get("fov", {}).get("deg") for c in brio_src.applied if "fov" in c]
        t.ok({65, 78, 90} <= set(fov_applied), "BRIO distance sweep applies FOV 65/78/90 via XU controls", fov_applied)
        # 4K mode has 400x225 fake frame; 2x2 ROI tiles must crop into smaller sub-images (~240x135)
        tile_calls = [s for s in det.call_shapes if 200 < s[0] < 400]
        t.ok(len(tile_calls) >= 4, "4K mode runs 2x2 ROI tile crops through detector", tile_calls[:6])
        md_text = Path(res["markdown"]).read_text(encoding="utf-8")
        t.ok("Person A" in md_text and "Alice" not in md_text and "SecretName" not in md_text,
             "summary.md uses anonymized Person A and never writes real names")
        chart_path = Path(res["chart"]) if res["chart"] else None
        t.ok(chart_path is not None and chart_path.is_file() and chart_path.read_bytes()[:4] == b"\x89PNG",
             "range_chart.png is written as a valid PNG")

        # 4. Non-BRIO laptop camera: skips 4K and FOV cleanly, no crash, IR absent -> unknown
        lap_modes = [cam_caps.CameraMode("pixel_format", "yuyv422", 1920, 1080, 30.0, 1920, 1080, 30.0)]
        lap_src = _FakeFrameSource("FHD Camera", "5986:1193", lap_modes, {"backlight", "exposure"},
                                   has_face=True, has_ir=False)
        lap_runner = cam_lab.CamLabRunner(cfg_tmp, lap_src, ev, liveness_checker=_FakeLiveness(),
                                          lang="th", print_fn=lambda *_: None, auto_mode=True)
        lap_res = lap_runner.run(session_name="laptop_fake", distances_override=[2.0])
        lap_data = json.loads(Path(lap_res["json"]).read_text(encoding="utf-8"))
        by_mode = {r["mode_id"]: r for r in lap_data["distanceRows"]}
        t.ok(not by_mode["brio_1080p30"]["skipped"], "laptop runs 1080p30 mode")
        t.ok(by_mode["brio_4k30_roi2x2"]["skipped"] and "unsupported_resolution" in by_mode["brio_4k30_roi2x2"]["reason"],
             "laptop skips 4K mode cleanly with unsupported_resolution", by_mode["brio_4k30_roi2x2"])
        t.ok(by_mode["brio_fov65"]["skipped"] and "missing_control:fov" in by_mode["brio_fov65"]["reason"],
             "laptop skips FOV 65 mode cleanly with missing_control:fov", by_mode["brio_fov65"])
        t.ok(all(r["liveness_state"] == "unknown" for r in lap_data["spoofRows"]),
             "missing IR produces unknown liveness without crashing")

        # 5. Live desk run without a person: times out and skips every section without crashing
        empty_det = _FakeDetector(known_emb, stranger_emb, face_present=False)
        empty_ev = cam_lab.FaceEvaluator(empty_det, gal, runtime="fake:ov")
        empty_runner = cam_lab.CamLabRunner(cfg_tmp, lap_src, empty_ev, liveness_checker=_FakeLiveness(),
                                            lang="th", print_fn=lambda *_: None, live_auto=True)
        empty_res = empty_runner.run(session_name="empty_desk", distances_override=[1.0, 2.0])
        empty_data = json.loads(Path(empty_res["json"]).read_text(encoding="utf-8"))
        t.ok(all(r["skipped"] and r["reason"] == "no_face_timeout" for r in empty_data["distanceRows"]),
             "empty desk run skips on no_face_timeout with zero crash")

        # 6. Resume-ability: quit after distance 1.0, then resume and finish without duplicating step 1.0
        answers = iter(["y", "n", "", "q"])  # Person A enrolled, no Person B, run 1.0m, quit at 2.0m
        part_runner = cam_lab.CamLabRunner(cfg_tmp, lap_src, ev, liveness_checker=_FakeLiveness(),
                                           lang="en", input_fn=lambda _: next(answers, ""),
                                           print_fn=lambda *_: None, auto_mode=False)
        part1 = part_runner.run(session_name="resume_sess", distances_override=[1.0, 2.0])
        t.ok(part1["stopped"] and part1["distance_rows"] == 5,
             "quitting mid-session saves partial checkpoint safely", part1)
        part2_runner = cam_lab.CamLabRunner(cfg_tmp, lap_src, ev, liveness_checker=_FakeLiveness(),
                                            lang="en", print_fn=lambda *_: None, auto_mode=True)
        part2 = part2_runner.run(session_name="resume_sess", resume=True, distances_override=[1.0, 2.0])
        t.ok(not part2["stopped"] and part2["distance_rows"] == 10,
             "resuming finishes remaining steps without duplicating already-completed distances", part2)

        # 7. Preflight checks: filters virtual camera, warns on missing optional, fails on missing core/camera
        pf_nocam = cam_lab.PreflightChecker(
            cfg_tmp, lang="th",
            importer=lambda name: object(),
            device_lister=lambda: [{"name": "OBS Virtual Camera", "usb_id": ""}],
        ).run()
        t.ok(not pf_nocam.ready and any(i.key == "camera" and i.status == "fail" for i in pf_nocam.items),
             "preflight ignores virtual cameras and reports plain failure when no real camera exists")
        pf_opt_miss = cam_lab.PreflightChecker(
            cfg_tmp, lang="th",
            importer=lambda name: (_ for _ in ()).throw(ImportError(name)) if name == "comtypes" else object(),
            device_lister=lambda: [{"name": "Logitech BRIO", "usb_id": "046d:085e"}],
        ).run()
        t.ok(pf_opt_miss.ready and any(i.key == "opt:comtypes" and i.status == "warn" for i in pf_opt_miss.items),
             "missing optional package warns but keeps preflight ready")

        # 8. Generic lab_menu + config/lab_tests.json + optional shortcut in config/install_optional.json
        cat = lab_menu.LabMenuCatalog.load(F.CODE / "config" / "lab_tests.json", root=F.CODE)
        t.ok(len(cat.tests) >= 1 and cat.tests[0].id == "cam_lab",
             "config/lab_tests.json lists cam_lab as first entry")
        # Adding a second test in config needs zero code edits
        extra_cat = lab_menu.LabMenuCatalog({
            "tests": list(cat.raw["tests"]) + [{
                "id": "voice_lab",
                "names": {"th": "ทดสอบเสียง", "en": "Voice lab"},
                "command": ["{python}", "tools/voice_lab.py"],
                "needs": ["file:config/lab_tests.json"],
            }]
        }, root=F.CODE)
        t.ok(extra_cat.by_id("voice_lab") is not None, "adding a test to lab_tests.json works with zero code edits")
        # Drop-ins: another thread's own file in config/lab_tests.d/ joins the menu (PR #330 noncam.json),
        # a one-string command runs with the menu's own Python, and a repeated id never doubles an entry.
        drop_main = tmp_path / "lab_tests.json"
        drop_main.write_text('{"tests":[{"id":"cam_lab","names":{"en":"Cam"},"command":["{python}","tools/cam_lab.py"]}]}',
                             encoding="utf-8")
        (tmp_path / "lab_tests.d").mkdir()
        (tmp_path / "lab_tests.d" / "x.json").write_text(
            '{"tests":[{"id":"x.one","names":{"en":"One"},"command":"python tools/x.py one"},'
            '{"id":"cam_lab","names":{"en":"Dup"},"command":"python dup.py"}]}', encoding="utf-8")
        drop_cat = lab_menu.LabMenuCatalog.load(drop_main, root=tmp_path)
        ids = [e.id for e in drop_cat.tests]
        t.ok(ids == ["cam_lab", "x.one"], "drop-in tests join after the main file, a repeated id is skipped", repr(ids))
        one = drop_cat.by_id("x.one")
        t.ok(one is not None and one.resolved_command(python_exe="PY")[:3] == ["PY", "tools/x.py", "one"],
             "a one-string drop-in command runs with the menu's Python", repr(one and one.command))
        real = lab_menu.LabMenuCatalog.load(F.CODE / "config" / "lab_tests.json", root=F.CODE)
        t.ok(any(e.id.startswith("noncam.") for e in real.tests) == (F.CODE / "config" / "lab_tests.d").is_dir(),
             "the shipped menu includes the non-camera lab tests from config/lab_tests.d")

        checker = lab_menu.NeedsChecker(
            root=F.CODE,
            importer=lambda name: (_ for _ in ()).throw(ImportError(name)) if name == "missing_mod" else object(),
            camera_check=lambda: False,
        )
        miss = checker.missing(["camera", "python:missing_mod", "file:does_not_exist_999.txt"])
        t.eq(miss, ["camera", "python:missing_mod", "file:does_not_exist_999.txt"],
             "NeedsChecker flags missing camera, python module, and file prerequisites")

        ran_cmds = []
        menu_runner = lab_menu.LabMenuRunner(
            cat,
            needs_checker=lab_menu.NeedsChecker(root=F.CODE, importer=lambda _: object(), camera_check=lambda: True),
            lang="th",
            input_fn=lambda _: next(iter(["1", "0"])),
            print_fn=lambda *_: None,
            exec_fn=lambda cmd: (ran_cmds.append(cmd), 0)[1],
        )
        code = menu_runner.run_entry(cat.tests[0], extra_args=["--preflight-only"], skip_confirm=True)
        t.ok(code == 0 and ran_cmds and "tools/cam_lab.py" in ran_cmds[0] and "--preflight-only" in ran_cmds[0],
             "LabMenuRunner resolves command and forwards arguments", ran_cmds)

        sc_items = lab_menu.optional_shortcut_items(ours_root=F.CODE, is_windows=True)
        lab_sc = [it for it in sc_items if it[0] == "MICE Lab Test"]
        t.ok(len(lab_sc) == 1 and lab_sc[0][1].endswith("MICE Lab Test.bat"),
             "config/install_optional.json defines MICE Lab Test desktop shortcut", sc_items)
        t.ok((F.CODE / "main_python" / "launchers" / "MICE Lab Test.bat").is_file(),
             "main_python/launchers/MICE Lab Test.bat exists on disk")

        # 9. LiveCameraSource delegates CamCaps.probe(CameraDevice) cleanly without bad kwargs
        fake_caps = cam_caps.CamCaps(
            runner=lambda cmd, timeout: "vcodec=mjpeg  min s=1920x1080 fps=30 max s=1920x1080 fps=30\n"
        )
        live_src = cam_lab.LiveCameraSource(
            cam_caps.CameraDevice(name="Fake Cam", usb_id="046d:085e"),
            caps=fake_caps,
            uvc=type("_U", (), {"probe_supported": lambda self, d: set()})(),
            ir_reader=type("_I", (), {"available": lambda self: False, "close": lambda self: None})(),
        )
        probed_modes = live_src.list_modes()
        t.ok(len(probed_modes) == 1 and probed_modes[0].width == 1920,
             "LiveCameraSource.list_modes probes CameraDevice via CamCaps.probe", probed_modes)

        # 10. camera-extras group in config/install_optional.json carries about(th/en) + recommendWhen BRIO|IR
        from installer.addons import AddonPicker
        opt_groups = registry.load(F.CODE / "config" / "install_optional.json").get("groups", [])
        cam_grp = next((g for g in opt_groups if g.get("id") == "camera-extras"), None)
        t.ok(cam_grp is not None and isinstance(cam_grp.get("about"), dict)
             and "th" in cam_grp["about"] and "en" in cam_grp["about"]
             and cam_grp.get("recommendWhen") == {"camera": "BRIO|IR"},
             "camera-extras group carries th/en about and recommendWhen BRIO|IR", cam_grp)
        if cam_grp is not None:
            p_brio = AddonPicker([cam_grp], None, None, "th", ["Logitech BRIO"], "nvidia", tmp_path / "s1.json")
            p_ir = AddonPicker([cam_grp], None, None, "th", ["FHD IR Camera"], "intel", tmp_path / "s2.json")
            p_plain = AddonPicker([cam_grp], None, None, "th", ["USB Webcam"], "intel", tmp_path / "s3.json")
            t.ok(p_brio.recommended(cam_grp) and p_ir.recommended(cam_grp) and not p_plain.recommended(cam_grp),
                 "AddonPicker recommends camera-extras on BRIO/IR cameras only")
