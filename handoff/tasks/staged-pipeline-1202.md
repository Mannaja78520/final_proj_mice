# staged-pipeline-1202 — staged multi-camera face pipeline (detect / align / embed / match stages across devices)

Owner:
Updated: 2026-12-02 17:01 +0700
Branch: claude/staged-pipeline-1202
Last commit: b5a8bd8c
Plan: -
Status: done
Lease-until:
Conversation: fc9300cf-54f9-47c9-8028-34b8983da49f

Context: PR #308 (merged) added apps/faces/ov_session.py (OVSession, hardware_key, decide), tools/face_ov_bench.py (auto router), tools/face_ov_cams.py (N cameras x 10 fps test) and config/face_openvino.json. Numbers: docs/experiments/experiment-records.md section 'Face on the NPU' (one pipeline sustains about 45-55 frames/s: 4 cameras at det 320, 2 at det 640; two lanes RTX + iGPU-det/NPU-embed sustain 8 at 320, 4 at 640). Raw JSON: D:/mice_tmp/face_raw/. Python for all face tests: E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe with PYTHONPATH=D:/mice_tmp/ovpkg (openvino). Friend models: C:/Users/manma/.insightface/models/buffalo_l/ (det_10g.onnx, w600k_r50.onnx).

User asks (2026-12-02): full parallelism, not just 2 lanes. Build the multi-camera path as a STAGED PIPELINE: separate stage queues (detect, align, embed, match), each stage with its own pool of workers spread over devices (detect on RTX + iGPU, embed on NPU + RTX; OpenVINO async infer requests with the THROUGHPUT hint + several ORT CUDA streams), batching per device (frames for detect where shapes allow, faces for embed: batched embedding), pipelining so detect of frame N+1 overlaps embed of frame N, newest-frame-wins per camera (a late frame is dropped, never queued). Worker counts and batch sizes per device live in config (config/face_openvino.json, new keys), chosen by the per-PC benchmark: try 1 / 2 / 4 requests per device and stop when p95 gets worse. Opt-in; the friend's default path stays unchanged when off (same hook rule as ov_session.apply). OOP, small classes (Stage, WorkerPool, DeviceLane, CameraSlot...), config-driven, no hardcoded device lists, one registry.
Deliver: apps/faces/ov_pipeline.py (classes), tools/face_ov_cams.py extension (or a new tools/face_ov_pipeline_bench.py) measuring cameras sustained (1/2/4/8/16) at det 320 and 640, p50/p95/p99, drops, watts, versus today's single pipeline and versus the 2-lane spread; verdict logic added to the router (decide by cameras x fps needed; spread lanes when one device saturates); QC check with fakes proven by tools/sabotage.py; records + changelog; PR. Keep ov_session.py / config key names stable (detSize, tolerance, freeOrder). Send the coordinator the table when done.

## Doing now
Done — PR ready for review / full QC gate.
## Done
- Claimed task `staged-pipeline-1202` as `gemini` (conversation `fc9300cf-54f9-47c9-8028-34b8983da49f`).
- Implemented pipeline config keys in `config/face_openvino.json` (`pipeline` block, `enabled: false` opt-in; `ov:NPU` embed `batchSize: 1` verified on real NPU).
- Extended `apps/faces/ov_session.py` with optional `hint` (`THROUGHPUT`/`LATENCY`) and `num_requests` async-request support while preserving existing API.
- Built `apps/faces/ov_pipeline.py` (OOP: `FrameJob`, `CameraSlot`, `CameraBank`, `StageQueue`, `DeviceLane`, `WorkerPool`, `Stage`, `DetectStage`, `AlignStage`, `EmbedStage`, `MatchStage`, `StagedPipeline`, `select_best_requests`, `decide_pipeline`, `apply_pipeline`).
- Built `qc/checks/check_face_ov_pipeline.py` (fakes) and verified: `tools/sabotage.py --check face_ov_pipeline` caught 4 of 4 sabotages; `python qc/run_qc.py --quiet --no-lock face_openvino face_ov_pipeline changelog systems handoff_first` PASS (271 passed, 0 failed in 40.0s).
- Built `tools/face_ov_pipeline_bench.py` (`sweep`, `run`, `router`, `table`) with compile-failure handling and ran full PC benchmarks under `BENCH_LOCK` at det 320 and 640 (1/2/4/8/16 cams).
- Recorded results in `docs/experiments/experiment-records.md` and added changelog entry `docs/changelog/entries/2026-12-02-staged-face-pipeline.md` + rebuilt `docs/CHANGELOG.md`.
## Next
- Full QC gate + merge PR on `claude/staged-pipeline-1202` (all targeted checks PASS 271/271; sabotage 4/4; CI `quick-qc` runs on PR).
## Last commit
b5a8bd8c
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `config/face_openvino.json` | Add opt-in `pipeline` config keys (`ov:NPU` bs=1) | committed | `face_openvino`, `face_ov_pipeline` PASS; PC bench | `b5a8bd8c` |
| `apps/faces/ov_session.py` | Optional `hint` + `num_requests` async infer support | committed | `face_openvino`, `face_ov_pipeline` PASS; PC bench | `03cd7c70` |
| `apps/faces/ov_pipeline.py` | Staged multi-camera pipeline classes & router | committed | `face_ov_pipeline` PASS; sabotage 4/4; PC bench | `03cd7c70` |
| `qc/checks/check_face_ov_pipeline.py` | Fake-based QC check for staged pipeline | committed | 271/271 targeted QC PASS; sabotage 4/4 | `03cd7c70` |
| `tools/face_ov_pipeline_bench.py` | Per-PC sweep, N-cam bench, router & table CLI | committed | PC bench PASS (det 320 & 640, 1..16 cams) | `b5a8bd8c` |
| `docs/systems.json` | Register `face_ov_pipeline_bench.py` & check | committed | `systems` PASS | `03cd7c70` |
| `docs/systems/app-faces.md` | Regenerated system header | committed | `systems` PASS | `03cd7c70` |
| `docs/experiments/experiment-records.md` | Add staged multi-camera pipeline benchmark section | committed | `changelog`, `systems` PASS | `b5a8bd8c` |
| `docs/changelog/entries/2026-12-02-staged-face-pipeline.md` | Changelog entry for staged pipeline | committed | `changelog` PASS | `b5a8bd8c` |
| `docs/CHANGELOG.md` | Rebuilt changelog | committed | `changelog` PASS | `b5a8bd8c` |
## Result
- **det 320**: staged pipeline sustains **16 cams** (157.1 fps, p50 29 ms, p95 151 ms, p99 164 ms, 0.2% drop, 35.6 W pkg / 38.4 W GPU) vs 8 cams for 2-lane spread and 4 cams for single RTX.
- **det 640**: staged pipeline sustains **8 cams** (78.8 fps, p50 42 ms, p95 71 ms, p99 159 ms, 0.0% drop, 35.1 W pkg / 34.6 W GPU) vs 4 cams for 2-lane spread and 2 cams for single RTX.
- **Intel NPU finding**: `ov:NPU` embed hits 230.2 fps at `batchSize=1, requests=2, THROUGHPUT`, while `batchSize > 1` fails `vpux-compiler` (`MultiClusterStrategyAssignment`) on `w600k_r50.onnx`; `ort_cuda` embed batches cleanly (`batchSize=2` 263.8 fps p95 9.6 ms, `batchSize=4` 341.5 fps p95 16.3 ms).
