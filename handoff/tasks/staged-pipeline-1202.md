# staged-pipeline-1202 — staged multi-camera face pipeline (detect / align / embed / match stages across devices)

Owner: gemini
Updated: 2026-12-02 16:05 +0700
Status: doing
Lease-until: 2026-12-02 16:50 +0700
Conversation: fc9300cf-54f9-47c9-8028-34b8983da49f

Context: PR #308 (merged) added apps/faces/ov_session.py (OVSession, hardware_key, decide), tools/face_ov_bench.py (auto router), tools/face_ov_cams.py (N cameras x 10 fps test) and config/face_openvino.json. Numbers: docs/experiments/experiment-records.md section 'Face on the NPU' (one pipeline sustains about 45-55 frames/s: 4 cameras at det 320, 2 at det 640; two lanes RTX + iGPU-det/NPU-embed sustain 8 at 320, 4 at 640). Raw JSON: D:/mice_tmp/face_raw/. Python for all face tests: E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe with PYTHONPATH=D:/mice_tmp/ovpkg (openvino). Friend models: C:/Users/manma/.insightface/models/buffalo_l/ (det_10g.onnx, w600k_r50.onnx).

User asks (2026-12-02): full parallelism, not just 2 lanes. Build the multi-camera path as a STAGED PIPELINE: separate stage queues (detect, align, embed, match), each stage with its own pool of workers spread over devices (detect on RTX + iGPU, embed on NPU + RTX; OpenVINO async infer requests with the THROUGHPUT hint + several ORT CUDA streams), batching per device (frames for detect where shapes allow, faces for embed: batched embedding), pipelining so detect of frame N+1 overlaps embed of frame N, newest-frame-wins per camera (a late frame is dropped, never queued). Worker counts and batch sizes per device live in config (config/face_openvino.json, new keys), chosen by the per-PC benchmark: try 1 / 2 / 4 requests per device and stop when p95 gets worse. Opt-in; the friend's default path stays unchanged when off (same hook rule as ov_session.apply). OOP, small classes (Stage, WorkerPool, DeviceLane, CameraSlot...), config-driven, no hardcoded device lists, one registry.
Deliver: apps/faces/ov_pipeline.py (classes), tools/face_ov_cams.py extension (or a new tools/face_ov_pipeline_bench.py) measuring cameras sustained (1/2/4/8/16) at det 320 and 640, p50/p95/p99, drops, watts, versus today's single pipeline and versus the 2-lane spread; verdict logic added to the router (decide by cameras x fps needed; spread lanes when one device saturates); QC check with fakes proven by tools/sabotage.py; records + changelog; PR. Keep ov_session.py / config key names stable (detSize, tolerance, freeOrder). Send the coordinator the table when done.

## Doing now
Step 2: Run PC multi-camera staged-pipeline benchmarks (`tools/face_ov_pipeline_bench.py sweep`, `run`, `router`, `table`) at det 320 and 640 under `E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK`.
## Done
- Claimed task `staged-pipeline-1202` as `gemini` (conversation `fc9300cf-54f9-47c9-8028-34b8983da49f`).
- Implemented pipeline config keys in `config/face_openvino.json` (`pipeline` block, `enabled: false` opt-in).
- Extended `apps/faces/ov_session.py` with optional `hint` (`THROUGHPUT`/`LATENCY`) and `num_requests` async-request support while preserving existing API.
- Built `apps/faces/ov_pipeline.py` (OOP: `FrameJob`, `CameraSlot`, `CameraBank`, `StageQueue`, `DeviceLane`, `WorkerPool`, `Stage`, `DetectStage`, `AlignStage`, `EmbedStage`, `MatchStage`, `StagedPipeline`, `select_best_requests`, `decide_pipeline`, `apply_pipeline`).
- Built `qc/checks/check_face_ov_pipeline.py` (fakes) and verified: `python qc/run_qc.py --quiet face_openvino face_ov_pipeline` PASS (52 passed, 0 failed in 1.8s); `tools/sabotage.py --check face_ov_pipeline` caught 4 of 4 sabotages.
- Built `tools/face_ov_pipeline_bench.py` (`sweep`, `run`, `router`, `table`) and registered files in `docs/systems.json`.
## Next
1. Run PC benchmarks (`sweep` + `run` + `router` + `table`) at det 320 and 640 using `BENCH_LOCK`.
2. Record numbers in `docs/experiments/experiment-records.md`, add changelog entry (`tools/changelog.py new` + `build`).
3. Run targeted QC (`face_openvino face_ov_pipeline systems changelog`) and full QC, open PR with `auto-merge`.
## Last commit
WIP pending commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `config/face_openvino.json` | Add opt-in `pipeline` config keys | modified | `face_openvino`, `face_ov_pipeline` PASS | uncommitted |
| `apps/faces/ov_session.py` | Optional `hint` + `num_requests` async infer support | modified | `face_openvino`, `face_ov_pipeline` PASS | uncommitted |
| `apps/faces/ov_pipeline.py` | Staged multi-camera pipeline classes & router | new | `face_ov_pipeline` PASS; sabotage 4/4 | uncommitted |
| `qc/checks/check_face_ov_pipeline.py` | Fake-based QC check for staged pipeline | new | 52 passed, 0 failed; sabotage 4/4 | uncommitted |
| `tools/face_ov_pipeline_bench.py` | Per-PC sweep, N-cam bench, router & table CLI | new | not run on PC yet | uncommitted |
| `docs/systems.json` | Register `face_ov_pipeline_bench.py` & check | modified | `systems.py build` next | uncommitted |
| `docs/systems/app-faces.md` | Regenerated system header | modified | `systems.py build` next | uncommitted |
## Result
