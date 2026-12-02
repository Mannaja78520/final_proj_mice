# hires-crop-1202 — Does a higher-resolution face crop help small/far faces?

Owner: gemini (Gemini 4 Neon High via tools/gemini_dispatch.py). Coordinator: Claude. Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Keep THIS file current at every step (## Doing now / Done / Next / Last commit / File status) and push a WIP commit around every step. Standing user approvals: run anything, install into separate venvs (heavy files on D:\), delete only your own temp files, PR with label auto-merge after full QC green. NEVER run two timing benchmarks at once: before any timed run wait until E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK does not exist, create it (name+time), delete it after (also on failure), and ALSO check python tools/plan.py show for a RUNNING camcaps timing line. Low priority for heavy jobs. Do not touch friend repos or shipped defaults. Records: docs/experiments/experiment-records.md; changelog: python tools/changelog.py new <slug> "<title>" --kind new --area <area>, then build. Max 3 rounds, stop if gain < 2%. Report in ## Result.

Branch is off claude/project-thread-cf5kru; read tools/face_ov_bench.py (scenes(), size_test(), build(), step()) and apps/faces/ov_session.py. Run with the friend's python E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe and PYTHONPATH=D:/mice_tmp/ovpkg (openvino). Question (user): w600k_r50 is fixed at 112x112 (aligned 5-landmark crop). The real lever: run detection on the downscaled frame (det 320 / 640) but take the aligned 112 crop from a HIGHER-resolution frame (camera 1280 or 1920 wide instead of the hub 640). Write tools/face_hires_test.py (new file; do not edit the bench files): for the 125 registered people (gallery(): their profile photos; real people: print only counts and numbers, never names/photos, nothing in git) build scenes where the face is 12, 16, 20, 24, 32 px wide in a 640x360 frame AND the same scene at 1280x720 and 1920x1080 (face 2x / 3x bigger in px). Paths: (A) today: det on the 640 frame, align + embed from the 640 frame; (B) det on the 640-downscaled frame, align + embed from the 1280 frame (landmarks scaled up); (C) same from 1920; (D) det directly on 1280/1920 frame (det 640). Per path and face size: found, correct identity (cosine vs stored embedding >= 0.45), wrong-person count, extra ms per frame (resize + larger warp), and bytes per frame (JPEG q6 sizes at 640/1280/1920). Engines: ort_cuda and ov GPU.0 det + NPU rec. Optionally list whether any 112+ input ArcFace/AdaFace model exists in the insightface packs (do NOT adopt one: registered faces would need re-enrolling). Offline stills only: do not change what resolution the hub/cameras deliver (another thread, claude/project-thread-db4sdd, owns camera capture). Add the numbers to docs/experiments/experiment-records.md section 'Face on the NPU' (create it if missing, append a sub-section), changelog entry kind new area faces. Table to the coordinator.

## Doing now
Step 2 (Round 1): Run `tools/face_hires_test.py` (`jpeg`, `run ort_cuda`, `run ov_igpu_det_npu_rec`, `--tag round1`) under `BENCH_LOCK` (waits automatically for `claude face_ov_bench` lock to clear and checks `plan.py show`). Hypothesis: cropping the 112x112 face from 1280/1920 instead of 640 raises identity rate by >= 2 pp on 12-32 px faces at < 2 ms extra cost. Budget: max 3 rounds, stop if gain < 2 pp.

## Facts found
- `tools/face_ov_bench.py:94-98,191-260`: `gallery()` loads 126 registered people from `Face_Regonize/database/app.db` (all 126 photos present, median 2316x3088, min 384x501); `build()` loads `buffalo_l` det+rec and swaps OpenVINO `OVSession` for `ov:*`; `BenchLock` uses `E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK`.
- `insightface` 1.0.1 (`arcface_onnx.py:66`, `face_align.py:11-29`, `retinaface.py`): `ArcFaceONNX.get` runs `face_align.norm_crop(img, kps, 112)` then `get_feat(aimg)`; `RetinaFace._detect_candidates` downscales with `cv2.resize` (`INTER_LINEAR`) to `det_size` and divides `bboxes`/`kpss` by `det_scale`.
- InsightFace packs (`buffalo_l/m/s`, `antelopev2`): all ship 112x112 recognition (`w600k_r50`, `w600k_mbf`, `glintr100`); `buffalo_sc` det-only; no >112x112 ArcFace/AdaFace model in packs.
- `config/faces.json:43-44`: hub cameras encode `-vf scale=640:-2,fps=10 -vcodec mjpeg -q:v 6`; `ffmpeg` 9.0.2 is on PATH.
- `docs/experiments/experiment-records.md` (1131 lines): no `Face on the NPU` section yet; will create it and append hires-crop sub-section.

## Done
- Step 1: Wrote `tools/face_hires_test.py` (OOP: `BenchLock`, `JpegCodec`, `SceneBuilder`, `PathEvaluator`, `HiresExperiment`; paths A/B/C at det 320 & 640 + D at det 640; AST syntax OK); registered in `docs/systems.json` (`app-faces`) and rebuilt `docs/systems/app-faces.md`.

## Next
1. Finish Round 1 (`jpeg`, `ort_cuda`, `ov_igpu_det_npu_rec` on clean multi-res scenes) under `BENCH_LOCK`.
2. If Round 1 gain >= 2 pp, run Round 2 (`--jpeg-q6 --tag round2`: real ffmpeg MJPEG `-q:v 6` round-trip at 640/1280/1920) under `BENCH_LOCK`.
3. Record results in `docs/experiments/experiment-records.md` (`Face on the NPU`), add changelog entry (`--kind new --area faces`) + build, run QC, push final WIP.

## Last commit
26a892f7

## File status
Baseline: e111c9be (`tools/gemini_dispatch.py` shows dirty pre-existing; untouched, not owned).

| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/hires-crop-1202.md` | Task progress, facts, file status | done | not run | this checkpoint |
| `tools/face_hires_test.py` | New hires-crop experiment script | done | AST OK; runtime pending | this checkpoint |
| `docs/systems.json` | Add `tools/face_hires_test.py` to `app-faces` | done | `systems.py which` -> `app-faces` | this checkpoint |
| `docs/systems/app-faces.md` | Rebuild subsystem header | done | `systems.py build` | this checkpoint |
| `docs/experiments/experiment-records.md` | Append `Face on the NPU` hires-crop results | pending | not run | uncommitted |
| `docs/changelog/entries/2026-12-02-face-hires-crop-test.md` | New changelog entry (`faces`) | pending | not run | uncommitted |
| `docs/CHANGELOG.md` | Rebuild changelog | pending | not run | uncommitted |

## Result
(pending Round 1)
