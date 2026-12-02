# hires-crop-1202 — Does a higher-resolution face crop help small/far faces?

Owner: gemini (Gemini 4 Neon High via tools/gemini_dispatch.py). Coordinator: Claude. Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Keep THIS file current at every step (## Doing now / Done / Next / Last commit / File status) and push a WIP commit around every step. Standing user approvals: run anything, install into separate venvs (heavy files on D:\), delete only your own temp files, PR with label auto-merge after full QC green. NEVER run two timing benchmarks at once: before any timed run wait until E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK does not exist, create it (name+time), delete it after (also on failure), and ALSO check python tools/plan.py show for a RUNNING camcaps timing line. Low priority for heavy jobs. Do not touch friend repos or shipped defaults. Records: docs/experiments/experiment-records.md; changelog: python tools/changelog.py new <slug> "<title>" --kind new --area <area>, then build. Max 3 rounds, stop if gain < 2%. Report in ## Result.

Branch is off claude/project-thread-cf5kru; read tools/face_ov_bench.py (scenes(), size_test(), build(), step()) and apps/faces/ov_session.py. Run with the friend's python E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe and PYTHONPATH=D:/mice_tmp/ovpkg (openvino). Question (user): w600k_r50 is fixed at 112x112 (aligned 5-landmark crop). The real lever: run detection on the downscaled frame (det 320 / 640) but take the aligned 112 crop from a HIGHER-resolution frame (camera 1280 or 1920 wide instead of the hub 640). Write tools/face_hires_test.py (new file; do not edit the bench files): for the 125 registered people (gallery(): their profile photos; real people: print only counts and numbers, never names/photos, nothing in git) build scenes where the face is 12, 16, 20, 24, 32 px wide in a 640x360 frame AND the same scene at 1280x720 and 1920x1080 (face 2x / 3x bigger in px). Paths: (A) today: det on the 640 frame, align + embed from the 640 frame; (B) det on the 640-downscaled frame, align + embed from the 1280 frame (landmarks scaled up); (C) same from 1920; (D) det directly on 1280/1920 frame (det 640). Per path and face size: found, correct identity (cosine vs stored embedding >= 0.45), wrong-person count, extra ms per frame (resize + larger warp), and bytes per frame (JPEG q6 sizes at 640/1280/1920). Engines: ort_cuda and ov GPU.0 det + NPU rec. Optionally list whether any 112+ input ArcFace/AdaFace model exists in the insightface packs (do NOT adopt one: registered faces would need re-enrolling). Offline stills only: do not change what resolution the hub/cameras deliver (another thread, claude/project-thread-db4sdd, owns camera capture). Add the numbers to docs/experiments/experiment-records.md section 'Face on the NPU' (create it if missing, append a sub-section), changelog entry kind new area faces. Table to the coordinator.

## Doing now
Step 3 (Round 2): Run `tools/face_hires_test.py` with `--jpeg-q6 --tag round2` (`ort_cuda` + `ov_igpu_det_npu_rec`) under `BENCH_LOCK` to test real hub ffmpeg MJPEG `-q:v 6` compression (fixed `SimilarityTransform` cold-start warmup). Hypothesis: under JPEG q6, 640x360 degrades at 12-20 px while 1280/1920 hires crops gain even more (>= 2 pp). Stop after Round 2 unless a new >= 2 pp lever appears.

## Facts found
- `tools/face_ov_bench.py:94-98,191-260`: `gallery()` loads 126 registered people (125 detectable faces; all photos present, median 2316x3088, min 384x501).
- `insightface` 1.0.1: `ArcFaceONNX.get` runs `face_align.norm_crop(img, kps, 112)` then `get_feat(aimg)`; `RetinaFace._detect_candidates` downscales with `cv2.resize` (`INTER_LINEAR`) to `det_size` and divides `bboxes`/`kpss` by `det_scale`. Official packs (`buffalo_l/m/s`, `antelopev2`) all ship 112x112 recognition only; no >112x112 ArcFace/AdaFace model in packs.
- `config/faces.json:43-44`: hub cameras encode `-vf scale=640:-2,fps=10 -vcodec mjpeg -q:v 6` (`ffmpeg` 9.0.2 on PATH).
- Round 1 JPEG q6 (`n=125`): 640 mean **5.3 KB** (0.43 Mbps @10fps, `imdecode` p50 1.43 ms), 1280 **18.4 KB** (1.51 Mbps, 4.86 ms), 1920 **44.0 KB** (3.60 Mbps, 11.56 ms).
- Round 1 clean scenes (`n=125`, CUDA & OV GPU.0+NPU agree within +/-1 face):
  - `det=320`, 12 px: `A_640` 3/125 (2.4%, cos 0.460) -> `B_1280`/`C_1920` 9/125 (7.2%, +4.8 pp, cos 0.786/0.877).
  - `det=640`, 12 px: `A_640` 49/125 (39.2%, cos 0.463) -> `B_1280` 78-79/125 (62.4-63.2%, +23-24 pp, cos 0.786) -> `D_1920` **97/125 (77.6%, +38.4 pp, cos 0.892)** (`INTER_LINEAR` 1920->640 found 100 vs `INTER_AREA` 81!).
  - `det=640`, 16 px: `A_640` 107-108/125 (85.6-86.4%, cos 0.648) -> `D_1920` **115/125 (92.0%, +5.6-6.4 pp, cos 0.931)**.
  - Extra ms (excluding cold-start): larger warp ~+0.02 ms; explicit `INTER_AREA` resize +0.25-0.45 ms (1280->640), +1.3-1.7 ms (1920->640); `D_1280`/`D_1920` internal resize ~0-1.5 ms.

## Done
- Step 1 (`8461bcac`): Wrote `tools/face_hires_test.py` + registered in `docs/systems.json` (`app-faces`) + rebuilt `docs/systems/app-faces.md`.
- Step 2 (Round 1): Ran `jpeg`, `ort_cuda`, `ov_igpu_det_npu_rec` under `BENCH_LOCK` (raw in `.local/face/hires/round1_*.json`). Fixed cold-start `SimilarityTransform` warmup in `tools/face_hires_test.py`.

## Next
1. Finish Round 2 (`--jpeg-q6 --tag round2`, `ort_cuda` + `ov_igpu_det_npu_rec`) under `BENCH_LOCK`.
2. Append results + insightface pack note to `docs/experiments/experiment-records.md` section `Face on the NPU`, add changelog entry (`--kind new --area faces`) + build.
3. Run QC, verify clean git status, push final commit, report summary table to coordinator.

## Last commit
8461bcac

## File status
Baseline: e111c9be (`tools/gemini_dispatch.py` shows dirty pre-existing; untouched, not owned).

| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/hires-crop-1202.md` | Round 1 results, Round 2 plan | done | not run | this checkpoint |
| `tools/face_hires_test.py` | Hires-crop bench + warmup fix | done | Round 1 ran clean (CUDA + OV) | this checkpoint |
| `docs/systems.json` | Add `tools/face_hires_test.py` to `app-faces` | done | `systems.py which` -> `app-faces` | `8461bcac` |
| `docs/systems/app-faces.md` | Rebuild subsystem header | done | `systems.py build` | `8461bcac` |
| `docs/experiments/experiment-records.md` | Append `Face on the NPU` hires-crop results | pending | not run | uncommitted |
| `docs/changelog/entries/2026-12-02-face-hires-crop-test.md` | New changelog entry (`faces`) | pending | not run | uncommitted |
| `docs/CHANGELOG.md` | Rebuild changelog | pending | not run | uncommitted |

## Result
Round 1 (clean scenes, n=125) shows +23-38 pp at 12 px and +6 pp at 16 px; Round 2 (`--jpeg-q6`) in progress.
