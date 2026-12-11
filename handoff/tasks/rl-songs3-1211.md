# RL in simulation for the three untrained cheer clips

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Tier: hard
Queue: auto
Conversation: auto-202612111144
Lease-until: 2026-12-11 21:27 +0700
Status: doing
Updated: 2026-12-11 20:42 +0700
Branch: claude/rl-songs3-1211
Last commit: 225f04c0
Plan: -

## Goal
User 2026-12-11: "ส่งงานให้ gpt ทำด้วยสิ". Train RL in SIMULATION ONLY (never the real robot) for the three cheer clips that have no RL run yet. MAIN = E:/final_proj/mice/mice_system.
- 9xOEOfDo7NA (เลือดเอ็นทาเนียร์), hgB_vo7PEdw (เชียร์เรามาเชียร์), YJwyYWiMWHI (Entaneer the Great)
- Inputs: MAIN/results/cheer/clips/<id>/ (project.json, sequence.yaml, audio, report.md), MAIN/results/cheer/clips.json, MAIN/results/cheer/code_snapshot/playlist/
- Reuse today's pipeline: handoff/tasks/rl-songs-1211.md, MAIN/.local/rl_songs_1211/ (README, HANDOVER_1211.md, gpu_run.py), tools/rl_compare
- Same settings: servo_5mm, rl + hybrid + rl_smooth, 10 PPO rounds per clip, at most 3 pipeline rounds, stop if gain < 2%, GPU cap 8 h. Do not start while MAIN/.local/perf/BENCH_LOCK is held.
- Private outputs: MAIN/.local/rl_songs3_1211/ only

## Doing now
Done training and recording all 3 clips; running changed QC, pushing branch, opening PR with `auto-merge`, and releasing lease.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | rebuilt with rl-songs3-1211 entry | uncommitted | pending qc --changed | pending |
| `docs/changelog/entries/2026-12-11-rl-songs3-1211.md` | changelog entry for 3 cheer clips RL sim | uncommitted | pending qc --changed | pending |
| `docs/experiments/experiment-records.md` | added 2026-12-11 RL sim section (raw numbers, setup, caveats, verdict) | uncommitted | pending qc --changed | pending |
| `docs/systems/agents.md` | rebuilt system map | uncommitted | pending qc --changed | pending |
| `handoff/tasks/rl-songs3-1211.md` | task progress and final evidence | uncommitted | pending qc --changed | pending |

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
- Clip 3 r1 (`YJwyYWiMWHI` / `entaneer_great_center_candidate_30fps`, 10 PPO rounds, 1996.1 s wall): `planner_music` 45.49 deg (raw 46.52, lift follow 8%) -> `rl` 15.72 deg (raw 21.12, liftCorr 0.983, lift follow 98%, jerk 30991, gap 19.3 mm, Studio 0), `hybrid` 14.65 deg (raw 20.04, lift follow 98%, jerk 31948, gap 13.9 mm, Studio 0), `rl_smooth` 16.38 deg, `hybrid_smooth` 15.31 deg. Board `eg*` from `hybrid` (445 keys, 15 files/cap, largest 4750 B): `check_pass.py` 0 frames < 5 mm and 0 Studio flags on `eg120_`/`eg240_`/`eg000_`.
- Stop rule applied: last-round PPO gains <= 2.0% on all 3 clips; stopped at r1 (total GPU wall 6273.2 s ~ 1.74 h of 8 h cap).
- Recorded raw numbers, setup, caveats, and verdict in `docs/experiments/experiment-records.md`; added changelog entry `docs/changelog/entries/2026-12-11-rl-songs3-1211.md` and rebuilt `docs/CHANGELOG.md` + `docs/systems/agents.md`.

## Next
1. Lab day (optional, human-supervised): review private simulation previews in `MAIN/.local/rl_songs3_1211/r1/index.html` and audit multi-person identity on `rl_playlist_1030` references before any robot test.

## Blocked
- nothing
