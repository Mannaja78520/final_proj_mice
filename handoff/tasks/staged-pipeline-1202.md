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
Step 1: Add pipeline config keys to `config/face_openvino.json`, extend `apps/faces/ov_session.py` with optional throughput/async-request support (keeping existing API stable), and build `apps/faces/ov_pipeline.py` (OOP: `CameraSlot`, `StageQueue`, `DeviceLane`, `WorkerPool`, `Stage`, `StagedPipeline`, `decide_pipeline`).
## Done
- Claimed task `staged-pipeline-1202` as `gemini` (conversation `6d763eff-42b8-41c7-88c2-3e11fba587b9`).
- Read `CLAUDE.md`, `HANDOFF.md`, `tools/ai_brief.txt`, `docs/systems/app-faces.md`, `apps/faces/ov_session.py`, `config/face_openvino.json`, `tools/face_ov_bench.py`, `tools/face_ov_cams.py`, `qc/checks/check_face_openvino.py`, and baseline JSONs in `D:/mice_tmp/face_raw/bench/`.
## Next
1. Implement `config/face_openvino.json` pipeline keys + `apps/faces/ov_pipeline.py`.
2. Write `qc/checks/check_face_ov_pipeline.py` (fakes) and verify with `tools/sabotage.py`.
3. Build `tools/face_ov_pipeline_bench.py` and run PC benchmarks once `BENCH_LOCK` is free.
4. Update `docs/systems.json`, `docs/experiments/experiment-records.md`, changelog, run full QC, open PR with `auto-merge`.
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
