# RL in simulation for the three untrained cheer clips

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Tier: hard
Queue: auto
Conversation: auto-202612111144
Lease-until: 2026-12-11 19:29 +0700
Status: doing
Updated: 2026-12-11 18:44 +0700
Branch: claude/rl-songs3-1211
Last commit: -
Plan: -

## Goal
User 2026-12-11: "ส่งงานให้ gpt ทำด้วยสิ". Train RL in SIMULATION ONLY (never the real robot) for the three cheer clips that have no RL run yet. MAIN = E:/final_proj/mice/mice_system.
- 9xOEOfDo7NA (เลือดเอ็นทาเนียร์), hgB_vo7PEdw (เชียร์เรามาเชียร์), YJwyYWiMWHI (Entaneer the Great)
- Inputs: MAIN/results/cheer/clips/<id>/ (project.json, sequence.yaml, audio, report.md), MAIN/results/cheer/clips.json, MAIN/results/cheer/code_snapshot/playlist/
- Reuse today's pipeline: handoff/tasks/rl-songs-1211.md, MAIN/.local/rl_songs_1211/ (README, HANDOVER_1211.md, gpu_run.py), tools/rl_compare
- Same settings: servo_5mm, rl + hybrid + rl_smooth, 10 PPO rounds per clip, at most 3 pipeline rounds, stop if gain < 2%, GPU cap 8 h. Do not start while MAIN/.local/perf/BENCH_LOCK is held.
- Private outputs: MAIN/.local/rl_songs3_1211/ only

## Doing now
Not started.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/rl-songs3-1211.md` | task | pending | not run | this checkpoint |

## Facts found
- MICE_VIDEO_DIR (E:/final_proj/mice/video) does not hold these three clips; find their source pose data in project.json / playlist code first.

## Done
- nothing yet

## Next
1. Check each clip has pose data usable by tools/rl_compare. If it needs downloading source video, do not download: set Status blocked and say why.
2. Retarget, train, check collisions (check_pass.py), compare (compare_reach.py).
3. Add raw numbers, setup, date and verdict to docs/experiments/experiment-records.md. Never delete or overwrite existing results or data.
4. Open a PR with label auto-merge.

## Blocked
- nothing
