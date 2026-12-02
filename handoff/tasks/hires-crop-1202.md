# hires-crop-1202 — Does a higher-resolution face crop help small/far faces?

Owner: gemini (Gemini 4 Neon High via tools/gemini_dispatch.py). Coordinator: Claude.
Updated: 2026-12-02 13:33 +0700
Branch: claude/hires-crop-1202
Last commit: 3b8a22c0
Plan: hires-crop-1202 (sub-task of claude/project-thread-cf5kru)

Rules: Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Keep THIS file current at every step (## Doing now / Done / Next / Last commit / File status) and push a WIP commit around every step. Standing user approvals: run anything, install into separate venvs (heavy files on D:\), delete only your own temp files, PR with label auto-merge after full QC green. NEVER run two timing benchmarks at once: before any timed run wait until E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK does not exist, create it (name+time), delete it after (also on failure), and ALSO check python tools/plan.py show for a RUNNING camcaps timing line. Low priority for heavy jobs. Do not touch friend repos or shipped defaults. Records: docs/experiments/experiment-records.md; changelog: python tools/changelog.py new <slug> "<title>" --kind new --area <area>, then build. Max 3 rounds, stop if gain < 2%. Report in ## Result.

Branch is off claude/project-thread-cf5kru; read tools/face_ov_bench.py (scenes(), size_test(), build(), step()) and apps/faces/ov_session.py. Run with the friend's python E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe and PYTHONPATH=D:/mice_tmp/ovpkg (openvino). Question (user): w600k_r50 is fixed at 112x112 (aligned 5-landmark crop). The real lever: run detection on the downscaled frame (det 320 / 640) but take the aligned 112 crop from a HIGHER-resolution frame (camera 1280 or 1920 wide instead of the hub 640). Write tools/face_hires_test.py (new file; do not edit the bench files): for the 125 registered people (gallery(): their profile photos; real people: print only counts and numbers, never names/photos, nothing in git) build scenes where the face is 12, 16, 20, 24, 32 px wide in a 640x360 frame AND the same scene at 1280x720 and 1920x1080 (face 2x / 3x bigger in px). Paths: (A) today: det on the 640 frame, align + embed from the 640 frame; (B) det on the 640-downscaled frame, align + embed from the 1280 frame (landmarks scaled up); (C) same from 1920; (D) det directly on 1280/1920 frame (det 640). Per path and face size: found, correct identity (cosine vs stored embedding >= 0.45), wrong-person count, extra ms per frame (resize + larger warp), and bytes per frame (JPEG q6 sizes at 640/1280/1920). Engines: ort_cuda and ov GPU.0 det + NPU rec. Optionally list whether any 112+ input ArcFace/AdaFace model exists in the insightface packs (do NOT adopt one: registered faces would need re-enrolling). Offline stills only: do not change what resolution the hub/cameras deliver (another thread, claude/project-thread-db4sdd, owns camera capture). Add the numbers to docs/experiments/experiment-records.md section 'Face on the NPU' (create it if missing, append a sub-section), changelog entry kind new area faces. Table to the coordinator.

## Doing now
(done — ready for coordinator review)

## Facts found
- `tools/face_ov_bench.py:94-98,191-260`: `gallery()` loads 126 registered people (125 detectable faces; median 2316x3088, min 384x501).
- `insightface` 1.0.1: `ArcFaceONNX.get` calls `face_align.norm_crop(img, kps, 112)` + `get_feat(aimg)`. `RetinaFace._detect_candidates` resizes with `INTER_LINEAR` to `det_size` and divides `bboxes`/`kpss` by `det_scale`. All official InsightFace packs (`buffalo_l/m/s`, `antelopev2`) ship 112x112 recognition only (`w600k_r50`, `w600k_mbf`, `glintr100`; `buffalo_sc` det-only); no >112x112 ArcFace/AdaFace model in packs (not adopted; would require re-enrolling all 126 people).
- `config/faces.json:43-44`: hub cameras encode `-vf scale=640:-2,fps=10 -vcodec mjpeg -q:v 6` (`ffmpeg` 9.0.2 on PATH).
- Larger 112x112 `warpAffine` adds ~0.00-0.03 ms at 1280/1920 vs 640 (`0.53-0.80 ms` total). Real overhead is CPU `cv2.imdecode` (+3.4 ms at 1280, +10.1 ms at 1920) and MJPEG q6 bytes (5.3 / 18.4 / 44.0 KB/frame = 0.43 / 1.51 / 3.60 Mbps @10fps).
- `ov_igpu_det_npu_rec` (`ov:GPU.0` det + `ov:NPU` rec) matches `ort_cuda` within +/-1 face on every cell of both rounds (`det=640`: ~36.5 ms p50 OV vs ~25.2 ms CUDA).

## Done
- Step 1 (`8461bcac`): Added `tools/face_hires_test.py` (OOP, `BenchLock` + `plan.py show` camcaps guard, low priority); registered in `docs/systems.json` (`app-faces`) + rebuilt `docs/systems/app-faces.md`.
- Step 2 (`3b8a22c0`): Round 1 (clean BGR, `n=125`, CUDA + OV GPU.0+NPU + ffmpeg MJPEG q6 byte/decode sizing) under `BENCH_LOCK`; fixed `SimilarityTransform` cold-start warmup.
- Step 3: Round 2 (`--jpeg-q6`, real hub ffmpeg MJPEG `-q:v 6` frames, `n=125`, CUDA + OV GPU.0+NPU) under `BENCH_LOCK`. Stopped after Round 2 (remaining headroom on found faces < 1 pp < 2 pp stop rule).
- Step 4: Added section `Face on the NPU` + hires-crop sub-section to `docs/experiments/experiment-records.md`; added changelog entry `docs/changelog/entries/2026-12-02-face-hires-crop-test.md` (`--kind new --area faces`) and rebuilt `docs/CHANGELOG.md` (`changelog ok`).

## Next
1. Coordinator (Claude) reviews `## Result` table below and decides whether to pair `det=640` with 1280x720 capture in the camera thread (`claude/project-thread-db4sdd`).

## Last commit
3b8a22c0

## File status
Baseline: e111c9be (`tools/gemini_dispatch.py` shows dirty pre-existing; untouched, not owned).

| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/hires-crop-1202.md` | Final results, facts, file status | done | `check_handoff_first` pass (252/252) | this checkpoint |
| `tools/face_hires_test.py` | Multi-res hires-crop test + MJPEG q6 sizer | done | Round 1 & 2 ran clean (CUDA + OV) | `3b8a22c0` |
| `docs/systems.json` | Register `tools/face_hires_test.py` in `app-faces` | done | `systems.py which` -> `app-faces` | `8461bcac` |
| `docs/systems/app-faces.md` | Rebuild subsystem header | done | `systems.py build` | `8461bcac` |
| `docs/experiments/experiment-records.md` | Add `Face on the NPU` hires-crop tables | done | verified vs `.local/face/hires/*.json` | this checkpoint |
| `docs/changelog/entries/2026-12-02-face-hires-crop-test.md` | New changelog entry (`faces`) | done | `changelog.py check` ok | this checkpoint |
| `docs/CHANGELOG.md` | Rebuild changelog | done | `changelog.py build` + `check` ok | this checkpoint |

## Result
**Verdict: YES — 1280x720 + `det=640` (`D_1280_d640` direct or `B_1280_d640`) is the sweet spot.** Offline stills only (`n=125`, threshold 0.45); shipped defaults unchanged.
- **JPEG q6 bytes & CPU decode:** 640 = **5.3 KB** (0.43 Mbps @10fps, decode 1.43 ms); 1280 = **18.4 KB** (1.51 Mbps, 4.86 ms); 1920 = **44.0 KB** (3.60 Mbps, 11.56 ms).
- **Round 2 (real hub MJPEG `-q:v 6`, `ov:GPU.0+NPU`; `ort_cuda` within +/-1 face everywhere):**

| path | 12 px found/ok (ok%, w) | 16 px found/ok (ok%, w) | 20 px found/ok (ok%, w) | 24 px ok% | 32 px ok% | ext_rw ms | tot p50 OV/CUDA |
|---|---|---|---|---|---|---|---|
| `A_640_d320` (today) | 10/1 (0.8%, w0) | 28/20 (16.0%, w0) | 60/57 (45.6%, w0) | 49.6% | 83.2% | +0.00 | 7.0-16.3 / 9.1-18.0 |
| `B_1280_d320` | 8/8 (6.4%, w0) | 34/32 (25.6%, w0) | 63/61 (48.8%, w1) | 53.6% | 84.8% | +0.28 | 7.2-17.8 / 8.7-18.6 |
| `C_1920_d320` | 9/9 (7.2%, w0) | 34/33 (26.4%, w0) | 63/61 (48.8%, w1) | 53.6% | 85.6% | +1.65 | 8.5-18.8 / 10.0-19.6 |
| `A_640_d640` | 80/6 (4.8%, w0) | 108/73 (58.4%, w0) | 118/114 (91.2%, w0) | 96.8% | 97.6% | +0.00 | 36.1-36.9 / 25.0-26.1 |
| `B_1280_d640` | 87/83 (**66.4%**, w0) | 109/107 (**85.6%**, w1) | 120/118 (**94.4%**, w1) | 97.6% | 97.6% | +0.25 | 36.2-36.9 / 25.2-26.5 |
| `C_1920_d640` | 90/87 (**69.6%**, w1) | 113/111 (**88.8%**, w1) | 120/118 (94.4%, w1) | 97.6% | 97.6% | +1.53 | 37.5-38.3 / 26.5-27.3 |
| `D_1280_d640` | 87/83 (**66.4%**, w0) | 109/107 (**85.6%**, w1) | 120/118 (**94.4%**, w1) | 97.6% | 97.6% | ~0.00 | 36.5-36.7 / 24.8-25.7 |
| `D_1920_d640` | 85/82 (65.6%, w1) | 111/109 (87.2%, w1) | 120/118 (94.4%, w1) | 97.6% | 97.6% | ~0.00 | 36.3-37.2 / 25.1-26.2 |

- **Round 1 (clean BGR, `det=640`):** 12 px `A_640` 39.2% -> `B/D_1280` 63.2% (+24 pp) -> `D_1920` 77.6% (+38.4 pp); 16 px 86.4% -> `D_1920` 92.0% (+5.6 pp); 20-32 px already 93.6-97.6% clean, cosine +.06 to +.28.
- **1280 vs 1920:** 1280 captures ~95% of MJPEG q6 gain (+61.6 pp @12px, +27.2 pp @16px, +3.2 pp @20px) at 3.5x bytes & +3.4 ms decode; 1920 costs 2.4x more bytes & +6.7 ms more decode for only +0-3.2 pp @12-16px.
- **112+ model check:** no >112x112 ArcFace/AdaFace model in InsightFace packs (all 112x112; switching would require re-enrolling all 126 people). Raw: `.local/face/hires/`.
