# Opt-in staged OpenVINO pipeline / second lane in the friend's Face_Regonize engine

Owner: codex
Conversation: 01a23743-bbab-7bc2-90f0-03c3ad230f86
Lease-until: 2026-12-02 22:52 +0700
Status: doing
Updated: 2026-12-02 22:07 +0700
Branch: claude/friend-ov-lane-1202
Last commit: 9adca3d9
Plan: friend-ov-lane-1202

## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
Wire the staged OpenVINO pipeline (PR #319: apps/faces/ov_pipeline.py, tools/face_ov_pipeline_bench.py, config/face_openvino.json pipeline keys, router decide_pipeline) and a second OpenVINO lane into the FRIEND's Face_Regonize engine as OPT-IN ONLY: env/config switch, OFF by default, the friend's main behaviour byte-for-byte unchanged when off. The friend's repo E:/final_proj/mice/Face_Regonize must stay on its main branch for the friend: do NOT checkout anything there. Make a separate worktree: git -C E:/final_proj/mice/Face_Regonize worktree add D:/mice_tmp/friend_wt mice/npu-face-hook (local branch with the existing opt-in hook MICE_FACE_OV in backend/app/face_recognition/engine.py; never push it, never edit main). Facts: the friend's LIVE lane is ONE app + ONE lock for all cameras (engine.py _live_app / _live_lock / _app_for / lock_for / init_live_lane; init_live_lane falls to shared mode when the provider is not CUDA/CPU), so spreading frames needs a live POOL of apps each with its own lock, chosen by whichever is free; use the pipeline class from #319 instead of writing a second copy. Test with the friend's python E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe and PYTHONPATH=D:/mice_tmp/ovpkg (openvino): same faces and cosine >= 0.9995 vs the CUDA path through engine.detect_faces with the switch on, identical results and no new code path executed with it off, and cameras sustained at 10 fps (tools/face_ov_cams.py / face_ov_pipeline_bench.py). Our-repo side (hook module, config keys, QC with fakes proven by sabotage, records, changelog) goes to a draft PR on claude/friend-ov-lane-1202; list the friend-side diff (git diff of the local branch) in the PR body and task file. Never touch APOE/Kittifirst.

## Doing now
Round 3 (of 3): fix controller capacity after pool close, then verify once with scoped QC, sabotage, and a paced camera/accuracy trial. Fixed input: InsightFace sample images, 320 px detection, 4 camera sources at 10 Hz, 8 s per mode. Gates: identical OFF bytes, identical face counts and cosine >= 0.9995 ON, <1% lost and p95 <= 200 ms. Stop after this round. Report any gate that cannot run within the shared QC window.

## Done
- Claimed task lease (`agy -r bf817bdb-67a1-414f-bdf5-2104503b045d`), created friend worktree `D:/mice_tmp/friend_wt` on `mice/npu-face-hook` (main repo `E:/final_proj/mice/Face_Regonize` untouched on `main`).
- Baseline `check_face_openvino` + `check_face_ov_pipeline` green (52/0).
- Reconciled the inherited live-lane module and regression check; connected opt-in capacity to the friend scheduler and included the existing background app with its shared lock on the non-CUDA path.
- Local friend diff from 62b7a79: modified backend/app/face_recognition/engine.py (live pool and staged pipeline hooks), backend/app/services/live_scheduler.py (bounded parallel turns). Use git -C D:/mice_tmp/friend_wt diff --stat HEAD for local patch metadata.

- Round 2 local synchronous fake check: 34 passed, 1 failed (closed pool reported capacity 2 instead of 1). Friend scheduler direct check: admitted 1/2/4 turns at the requested limits, rejected an extra turn by timeout, and drained to zero.

## Facts found
- Existing friend scheduler grants one live turn globally, so pooling in engine.detect_faces alone cannot overlap camera requests.

## Next
- Write `qc/checks/check_friend_ov_lane.py` (fakes) + prove with `tools/sabotage.py`.
- Run real verification on friend's venv (`E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe` + `PYTHONPATH=D:/mice_tmp/ovpkg`) under `.local/perf/BENCH_LOCK`: OFF vs CUDA byte-identical, ON (`pool` + `pipeline`) cosine >= 0.9995, sustained cameras at 10 fps.
- Record raw numbers in `docs/experiments/experiment-records.md`, add changelog, update `docs/systems.json`, push WIP, open draft PR.
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/faces/friend_ov_lane.py | Opt-in pool and pipeline bridge | WIP | not run | this checkpoint |
| config/face_openvino.json | Disabled live-lane defaults | WIP | not run | this checkpoint |
| qc/checks/check_friend_ov_lane.py | Fake regression check | WIP | not run | this checkpoint |
| docs/systems.json | Register face lane QC | WIP | not run | this checkpoint |
| docs/systems/agents.md | Generated inventory | WIP | not run | this checkpoint |
| docs/systems/app-faces.md | Generated face inventory | WIP | not run | this checkpoint |
| docs/systems/motion-smooth.md | Generated QC inventory | WIP | not run | this checkpoint |
| docs/systems/qc.md | Generated QC inventory | WIP | not run | this checkpoint |
| docs/changelog/entries/2026-12-02-friend-openvino-live-lane.md | Change entry | WIP | not run | this checkpoint |
| docs/system_integral.html | Coordination plan entry | WIP | plan CLI | this checkpoint |
| docs/system_integral_state.js | Generated plan state | WIP | plan CLI | this checkpoint |
| docs/experiments/experiment-records.md | Round 2 direct fake and scheduler receipts | WIP | 34/1 and 3 limits | this checkpoint |
| docs/CHANGELOG.md | Generated change log | WIP | not run | this checkpoint |
| handoff/tasks/friend-ov-lane-1202.md | Task status | WIP | not run | this checkpoint |
| local friend backend/app/face_recognition/engine.py | Engine hooks | uncommitted | not run | none |
| local friend backend/app/services/live_scheduler.py | Live turn capacity | uncommitted | not run | none |
## Result
