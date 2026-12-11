# RL for the three untrained songs

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:ai-watch
Conversation: agy dispatch
Lease-until: 2026-12-11 15:08 +0700
Status: doing
Updated: 2026-12-11 14:23 +0700
Branch: claude/rl-songs-1211
Last commit: 39adfd04
Plan: -

## Goal
User 2026-12-11 "RL, is it all done? do all the remaining work": train + evaluate RL dance imitation (tools/rl_compare) for entaneer_the_first, la_phu_phing, mor_chor_ramluek from the 2026-11-23 lab videos (E:/final_proj/mice/video). Budget: one camera/take per song (best pose coverage on a short probe), servo_5mm only, rl + hybrid + rl_smooth, max 3 rounds per song, stop when gain < 2 %, GPU cap 8 h, order entaneer -> la_phu_phing -> mor_chor_ramluek. Do not retrain come_and_cheer / witsawa.

## Doing now
Round 1 running detached: `.local/rl_songs_1211/run_all.sh` (extract 30 FPS -> retarget -> RL under BENCH_LOCK -> board files -> compare). Resume = run it again.

## Resume (if the PC or the session dies)
All private work is in E:/final_proj/mice/mice_system/.local/rl_songs_1211 (README there lists the run order).
- Extraction resumes from <name>_raw.partial.jsonl: `python lab_extract.py extract <song> <take> <camera> <name>`.
- RL resumes from the last round_NN when run.py is re-run without --fresh.

## File status
Baseline: 4548dc25

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/rl-songs-1211.md` | this task | doing | - | this checkpoint |

## Facts found
- Pipeline (private): lab_extract.py (new, reuses extract_30fps.frame_record) -> cheer_rig_1029_30fps/retarget_30fps.cjs (now takes --dir/--name/--anchor) -> python -m tools.rl_compare.run --data-dir/--out/--set -> to_sequence -> check_pass.py / compare_reach.py.
- Song clock: song s = camera s + shift; shift from _out/rl-video-1203/voice-isolated/alignment-candidates.json (stairs->song + stairs->camera). Entaneer peak 0.436 (usable); la_phu 0.134 and mor_chor 0.186/0.134 weak -> whole clip kept, music offset unverified.
- 3 s probe (rl-video-1203 pose pilot): both arms visible best on glass_wall for Entaneer (30/30) and la_phu (20/30), sotus_wall for mor_chor 2118 (26/31).

## Done
- Probe (3 windows x 4 s at 5 FPS per camera, probe_<song>.json): picked entaneer glass_wall (arm cover 1.0, 0 multi-person), la_phu_phing glass_wall (0.97, 0), mor_chor_ramluek 2118 sotus_wall (1.0, 7/64 multi). Stairs/garden views show 2+ people most frames.

- Entaneer r1 done (6084 s wall, 20 PPO rounds, ~270 s/round): rl boneMusic 8.83 deg, jerk 19699, gap 16.6 mm, Studio 0; hybrid = rl (planner never better); planner_music 51.8 deg. Board files en000/en120/en240 (15 files each, Studio 0 flags). Rounds 6-20 gained nothing (8.69 -> 8.83), so la_phu / mor_chor run 10 PPO rounds (run_rest.sh).

## Next
1. Probe all cameras, pick one per song; extract 30 FPS; retarget; RL (final_all.sh settings); board files; records.

## Blocked
- nothing
