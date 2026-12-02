# Opt-in staged OpenVINO pipeline / second lane in the friend's Face_Regonize engine

Owner:
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: <doing | done (done counts only when the Last commit is on origin)>
Updated: 2026-12-02 21:35 +0700
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

Owner: (unclaimed: run python tools/handoff.py check friend-ov-lane-1202 --agent codex, then claim with your codex thread id)

## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
Wire the staged OpenVINO pipeline (PR #319: apps/faces/ov_pipeline.py, tools/face_ov_pipeline_bench.py, config/face_openvino.json pipeline keys, router decide_pipeline) and a second OpenVINO lane into the FRIEND's Face_Regonize engine as OPT-IN ONLY: env/config switch, OFF by default, the friend's main behaviour byte-for-byte unchanged when off. The friend's repo E:/final_proj/mice/Face_Regonize must stay on its main branch for the friend: do NOT checkout anything there. Make a separate worktree: git -C E:/final_proj/mice/Face_Regonize worktree add D:/mice_tmp/friend_wt mice/npu-face-hook (local branch with the existing opt-in hook MICE_FACE_OV in backend/app/face_recognition/engine.py; never push it, never edit main). Facts: the friend's LIVE lane is ONE app + ONE lock for all cameras (engine.py _live_app / _live_lock / _app_for / lock_for / init_live_lane; init_live_lane falls to shared mode when the provider is not CUDA/CPU), so spreading frames needs a live POOL of apps each with its own lock, chosen by whichever is free; use the pipeline class from #319 instead of writing a second copy. Test with the friend's python E:/final_proj/mice/Face_Regonize/backend/.venv/Scripts/python.exe and PYTHONPATH=D:/mice_tmp/ovpkg (openvino): same faces and cosine >= 0.9995 vs the CUDA path through engine.detect_faces with the switch on, identical results and no new code path executed with it off, and cameras sustained at 10 fps (tools/face_ov_cams.py / face_ov_pipeline_bench.py). Our-repo side (hook module, config keys, QC with fakes proven by sabotage, records, changelog) goes to a draft PR on claude/friend-ov-lane-1202; list the friend-side diff (git diff of the local branch) in the PR body and task file. Never touch APOE/Kittifirst.

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
