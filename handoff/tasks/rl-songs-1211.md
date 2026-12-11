# RL for the three untrained songs

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:rl-songs
Conversation: rl-songs
Lease-until: 2026-12-11 18:18 +0700
Status: doing
Updated: 2026-12-11 15:18 +0700
Branch: claude/rl-songs-1211
Last commit: 57624618
Plan: -

## Goal
User 2026-12-11 "RL, is it all done? do all the remaining work": train + evaluate RL dance imitation (tools/rl_compare) for entaneer_the_first, la_phu_phing, mor_chor_ramluek from the 2026-11-23 lab videos (E:/final_proj/mice/video). Budget: one camera/take per song (best pose coverage on a short probe), servo_5mm only, rl + hybrid + rl_smooth, max 3 rounds per song, stop when gain < 2 %, GPU cap 8 h, order entaneer -> la_phu_phing -> mor_chor_ramluek. Do not retrain come_and_cheer / witsawa.

## Doing now
Records, results page and PR. Training is finished (no more GPU work).

## Resume (if the PC or the session dies)
All private work is in E:/final_proj/mice/mice_system/.local/rl_songs_1211 (README there lists the run order).
- Extraction resumes from <name>_raw.partial.jsonl: `python lab_extract.py extract <song> <take> <camera> <name>`.
- RL resumes from the last round_NN when run.py is re-run without --fresh.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4548dc25

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 57624618 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-rl-songs-1211.md` | - | added | not run | 57624618 |
| `docs/experiments/experiment-records.md` | new section 2026-12-11 RL for three untrained songs | modified | qc --changed | 57624618 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | 57624618 |

## Facts found
- Pipeline (private): lab_extract.py (new, reuses extract_30fps.frame_record) -> cheer_rig_1029_30fps/retarget_30fps.cjs (now takes --dir/--name/--anchor) -> python -m tools.rl_compare.run --data-dir/--out/--set -> to_sequence -> check_pass.py / compare_reach.py.
- Song clock: song s = camera s + shift; shift from _out/rl-video-1203/voice-isolated/alignment-candidates.json (stairs->song + stairs->camera). Entaneer peak 0.436 (usable); la_phu 0.134 and mor_chor 0.186/0.134 weak -> whole clip kept, music offset unverified.
- 3 s probe (rl-video-1203 pose pilot): both arms visible best on glass_wall for Entaneer (30/30) and la_phu (20/30), sotus_wall for mor_chor 2118 (26/31).

## Done
- Probe (3 windows x 4 s at 5 FPS per camera, probe_<song>.json): picked entaneer glass_wall (arm cover 1.0, 0 multi-person), la_phu_phing glass_wall (0.97, 0), mor_chor_ramluek 2118 sotus_wall (1.0, 7/64 multi). Stairs/garden views show 2+ people most frames.

- Entaneer r1 done (6084 s wall, 20 PPO rounds, ~270 s/round): rl boneMusic 8.83 deg, jerk 19699, gap 16.6 mm, Studio 0; hybrid = rl (planner never better); planner_music 51.8 deg. Board files en000/en120/en240 (15 files each, Studio 0 flags). Rounds 6-20 gained nothing (8.69 -> 8.83), so la_phu / mor_chor run 10 PPO rounds (run_rest.sh).

- La Phu r1 (10 rounds): rl 12.69 deg; hybrid board refused (15 collision frames), rl board used (0 collisions, Studio 0). La Phu r2 resumed to round 12 (12.63, 12.54), process ended after round 12; gain 1.2 % < 2 %, stopped (coordinator 2026-12-11), r1 set delivered.
- Mor Chor r1 (10 rounds): rl 11.30 deg; hybrid board OK (0 collisions, Studio 0).
- Every speed replayed (check_pass.py): 0 frames < 5 mm on all 9 sets; en120 has 2 Studio hand-close flags.
- Robot set: .local/robot_1211 (135 YAML + 3 MP3 + README_TH.md). Results page results/rl-songs-1211/index.html + link on results/index.html. All numbers in experiment-records.md.

## Next
1. Lab day: try en/lp/mc at 120 deg/s first (not run on the robot). Files over 8 KB untested on old firmware.

## Blocked
- nothing
