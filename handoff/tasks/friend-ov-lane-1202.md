# Opt-in staged OpenVINO pipeline / second lane in the friend's Face_Regonize engine

Owner:
Conversation: 01a23743-bbab-7bc2-90f0-03c3ad230f86
Lease-until:
Status: done
Updated: 2026-12-02 22:25 +0700
Branch: claude/friend-ov-lane-1202
Last commit: f50e81ab
Plan: friend-ov-lane-1202

## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
Wire the staged OpenVINO pipeline (PR #319: apps/faces/ov_pipeline.py, tools/face_ov_pipeline_bench.py, config/face_openvino.json pipeline keys, router decide_pipeline) and a second OpenVINO lane into the FRIEND's Face_Regonize engine as OPT-IN ONLY: env/config switch, OFF by default, the friend's main behaviour byte-for-byte unchanged when off. The friend's repo E:/final_proj/mice/Face_Regonize must stay on its main branch for the friend: do NOT checkout anything there. Make a separate worktree: git -C E:/final_proj/mice/Face_Regonize worktree add D:/mice_tmp/friend_wt mice/npu-face-hook (local branch with the existing opt-in hook MICE_FACE_OV in backend/app/face_recognition/engine.py; never push it, never edit main). Facts: the friend's LIVE lane is ONE app + ONE lock for all cameras (engine.py _live_app / _live_lock / _app_for / lock_for / init_live_lane; init_live_lane falls to shared mode when the provider is not CUDA/CPU), so spreading frames needs a live POOL of apps each with its own lock, chosen by whichever is free; use the pipeline class from #319 instead of writing a second copy. Test with the friend's python E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe and PYTHONPATH=D:/mice_tmp/ovpkg (openvino): same faces and cosine >= 0.9995 vs the CUDA path through engine.detect_faces with the switch on, identical results and no new code path executed with it off, and cameras sustained at 10 fps (tools/face_ov_cams.py / face_ov_pipeline_bench.py). Our-repo side (hook module, config keys, QC with fakes proven by sabotage, records, changelog) goes to a draft PR on claude/friend-ov-lane-1202; list the friend-side diff (git diff of the local branch) in the PR body and task file. Never touch APOE/Kittifirst.

## Doing now
Completed three rounds and opened [draft PR #333](https://github.com/Mannaja78520/final_proj_mice/pull/333).

## Done
- Claimed task lease (`agy -r bf817bdb-67a1-414f-bdf5-2104503b045d`), created friend worktree `D:/mice_tmp/friend_wt` on `mice/npu-face-hook` (main repo `E:/final_proj/mice/Face_Regonize` untouched on `main`).
- Baseline `check_face_openvino` + `check_face_ov_pipeline` green (52/0).
- Reconciled the inherited live-lane module and regression check; connected opt-in capacity to the friend scheduler and included the existing background app with its shared lock on the non-CUDA path.
- Local friend commit `46b8526` on `mice/npu-face-hook`. `git -C D:/mice_tmp/friend_wt diff --stat 62b7a79 46b8526` shows 2 files, +146/-15. `backend/app/face_recognition/engine.py` +132/-3 adds the opt-in hooks. `backend/app/services/live_scheduler.py` +14/-12 gates bounded parallel turns on controller capacity. The branch is local only.

- Round 2 local synchronous fake check: 34 passed, 1 failed (closed pool reported capacity 2 instead of 1). Friend scheduler direct check: admitted 1/2/4 turns at the requested limits, rejected an extra turn by timeout, and drained to zero.

## Facts found
- Existing friend scheduler grants one live turn globally, so pooling in engine.detect_faces alone cannot overlap camera requests.

## Next
- Full QC and merge review are downstream of this draft, per the quick-only scope. The unrelated untracked `tools/dispatch_after_reset.py` caused the local combined gate's sole failure. System verification passed on clean detached candidate `f50e81ab`.

## Last commit
`f50e81ab` is the verified candidate on the pushed Mice branch. Local friend candidate is `46b8526`.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/faces/friend_ov_lane.py | Opt-in pool and pipeline bridge, reset capacity on close | verified | 35/0, 2/2 sabotage, real replay | f50e81ab |
| config/face_openvino.json | Disabled live-lane defaults | verified | scoped QC and tracked system map | 7f3fbcb2 |
| qc/checks/check_friend_ov_lane.py | Fake regression check | verified | scoped QC and tracked system map | 7f3fbcb2 |
| docs/systems.json | Register face lane QC | verified | scoped QC and tracked system map | 7f3fbcb2 |
| docs/systems/agents.md | Generated inventory | verified | scoped QC and tracked system map | 7f3fbcb2 |
| docs/systems/app-faces.md | Generated face inventory | verified | scoped QC and tracked system map | 7f3fbcb2 |
| docs/systems/motion-smooth.md | Generated QC inventory | verified | scoped QC and tracked system map | 7f3fbcb2 |
| docs/systems/qc.md | Generated QC inventory | verified | scoped QC and tracked system map | 7f3fbcb2 |
| docs/changelog/entries/2026-12-02-friend-openvino-live-lane.md | Change entry | verified | scoped QC and tracked system map | a368460d |
| docs/system_integral.html | Coordination plan entry | verified | plan CLI | f50e81ab |
| docs/system_integral_state.js | Generated plan state | verified | plan CLI | f50e81ab |
| docs/experiments/experiment-records.md | Round 2 and 3 QC and benchmark receipts | verified | raw logs linked | this checkpoint |
| docs/CHANGELOG.md | Generated change log | verified | scoped QC and tracked system map | a368460d |
| handoff/tasks/friend-ov-lane-1202.md | Task status | verified | scoped QC and tracked system map | this checkpoint |
| local friend backend/app/face_recognition/engine.py | Engine hooks | committed locally | CUDA OFF parity and real replay | 46b8526 |
| local friend backend/app/services/live_scheduler.py | Live turn capacity | committed locally | 1/2/4 turn probe and real replay | 46b8526 |
| docs/BRIDGE.md | Live claims and release records | local only | claims released | uncommitted |
## Result
- OFF mode imported no live-lane hook and exactly matched legacy CUDA face results (7 embeddings plus boxes/scores).
- Face counts 6/1/0 for all modes. Minimum cosine 0.99955631 pool (42 pairs), 0.99955730 pipeline (84 pairs).
- Four paced sources at 10 Hz for 8 s. Both opt-in modes answered 320/320 with zero lost. P95 75.12 ms pool and 136.00 ms pipeline. CUDA baseline answered 154/320 at p95 334.68 ms.
- Direct fake check 35/0, sabotage 2/2 restored green. Combined scoped gate 104/1 on the pre-existing untracked file. System verifier with tracked inventory 0 failures and clean detached snapshot passed.
- Evidence in [experiment records](../../docs/experiments/experiment-records.md#2026-12-02-friend-ov-lane-1202-windows-pc).
