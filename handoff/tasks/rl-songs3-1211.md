# RL in simulation for the three untrained cheer clips

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Tier: hard
Queue: auto
Conversation: auto-202612111144
Lease-until: 2026-12-11 20:40 +0700
Status: doing
Updated: 2026-12-11 19:55 +0700
Branch: claude/rl-songs3-1211
Last commit: cd420dcb
Plan: -

## Goal
User 2026-12-11: "ส่งงานให้ gpt ทำด้วยสิ". Train RL in SIMULATION ONLY (never the real robot) for the three cheer clips that have no RL run yet. MAIN = E:/final_proj/mice/mice_system.
- 9xOEOfDo7NA (เลือดเอ็นทาเนียร์), hgB_vo7PEdw (เชียร์เรามาเชียร์), YJwyYWiMWHI (Entaneer the Great)
- Inputs: MAIN/results/cheer/clips/<id>/ (project.json, sequence.yaml, audio, report.md), MAIN/results/cheer/clips.json, MAIN/results/cheer/code_snapshot/playlist/
- Reuse today's pipeline: handoff/tasks/rl-songs-1211.md, MAIN/.local/rl_songs_1211/ (README, HANDOVER_1211.md, gpu_run.py), tools/rl_compare
- Same settings: servo_5mm, rl + hybrid + rl_smooth, 10 PPO rounds per clip, at most 3 pipeline rounds, stop if gain < 2%, GPU cap 8 h. Do not start while MAIN/.local/perf/BENCH_LOCK is held.
- Private outputs: MAIN/.local/rl_songs3_1211/ only

## Doing now
Running RL round 1 (10 PPO rounds, servo_5mm, reach 95%/2deg, lift 0.3, smooth 0.5) for clip 3 (`YJwyYWiMWHI` / `entaneer_great_center_candidate_30fps`) under `MAIN/.local/perf/BENCH_LOCK`.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/rl-songs3-1211.md` | task progress and pose-source facts | uncommitted | not run | pending |

## Facts found
- MICE_VIDEO_DIR (E:/final_proj/mice/video) does not hold these three clips; their source videos and extracted 30fps pose+retarget references ALREADY exist locally in `MAIN/.local/rl_playlist_1030/sources/` (`9xOEOfDo7NA.mp4`, `hgB_vo7PEdw.mp4`, `YJwyYWiMWHI.mp4`) and `MAIN/.local/rl_playlist_1030/references/` (`blood_entaneer_center_candidate_30fps`, `cheer_rao_ma_cheer_center_candidate_30fps`, `entaneer_great_center_candidate_30fps` — `.json`, `_analysis.json`, `_summary.json`, plus `*_raw.json`). No download needed.
- Verified `tools.rl_compare.reference.load_dance()` loads all three cleanly:
  - `blood_entaneer_center_candidate_30fps` (`9xOEOfDo7NA`): 2496 frames, 83.25 s, arm_ok 0.800, 676 keys, 0 retarget hits.
  - `cheer_rao_ma_cheer_center_candidate_30fps` (`hgB_vo7PEdw`): 2711 frames, 90.42 s, arm_ok 0.799, 817 keys, 0 retarget hits.
  - `entaneer_great_center_candidate_30fps` (`YJwyYWiMWHI`): 2706 frames, 90.26 s, arm_ok 0.765, 795 keys, 0 retarget hits.
- Caveat from `rl_playlist_1030/raw_validation.json`: `center_candidate` (`anchorX=0.5`), multi-person (`max_people` 6-10), tracking/identity unaudited.
- GPU available: NVIDIA GeForce RTX 5070 Ti Laptop GPU (`cuda: True`). `MAIN/.local/perf/BENCH_LOCK` is free.

## Done
- Step 1: Verified pose data and `load_dance()` for all 3 clips; checked `BENCH_LOCK` and GPU.
- Clip 1 r1 (`9xOEOfDo7NA` / `blood_entaneer_center_candidate_30fps`, 10 PPO rounds, 1735.1 s wall): `planner_music` 43.41 deg (raw 45.65, lift follow 22%) -> `rl` 13.24 deg (raw 18.45, liftCorr 0.973, lift follow 94%, jerk 26914, gap 15.7 mm, Studio 0), `hybrid` 11.90 deg (raw 17.11, lift follow 94%, jerk 27368, gap 15.7 mm, Studio 0), `rl_smooth` 13.91 deg, `hybrid_smooth` 12.58 deg. Board `be*` from `hybrid` (407 keys, 14 files/cap, largest 4359 B): `check_pass.py` 0 frames < 5 mm and 0 Studio flags on `be120_`/`be240_`/`be000_`.
- Clip 2 r1 (`hgB_vo7PEdw` / `cheer_rao_ma_cheer_center_candidate_30fps`, 10 PPO rounds, 2542.0 s wall): `planner_music` 47.54 deg (raw 49.85, lift follow 18%) -> `rl` 14.52 deg (raw 21.33, liftCorr 0.979, lift follow 96%, jerk 26307, gap 12.1 mm, Studio 0), `hybrid` 14.49 deg (raw 21.30, lift follow 96%, jerk 27034, gap 12.1 mm, Studio 0), `rl_smooth` 14.90 deg, `hybrid_smooth` 14.87 deg. Board `cr*` from `hybrid` (436 keys, 15 files/cap, largest 4773 B): `check_pass.py` 0 frames < 5 mm on all 3 caps, 0 Studio flags on `cr240_`/`cr000_`, 4 Studio flags on `cr120_` (min gap 8.9 mm, `left forearm is too close to the opposite arm`).

## Next
1. Check each clip has pose data usable by tools/rl_compare. If it needs downloading source video, do not download: set Status blocked and say why.
2. Retarget, train, check collisions (check_pass.py), compare (compare_reach.py).
3. Add raw numbers, setup, date and verdict to docs/experiments/experiment-records.md. Never delete or overwrite existing results or data.
4. Open a PR with label auto-merge.

## Blocked
- nothing
