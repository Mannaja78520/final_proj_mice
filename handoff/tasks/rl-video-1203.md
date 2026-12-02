# RL from four multi-view dance videos and old baseline
Owner: codex:12030238-dd35
Updated: 2026-12-03 02:39 +0700
Lease-until: 2026-12-03 03:24 +0700
Conversation: codex-desktop-rl-video-1203
Status: doing
Branch: task/rl-video-1203
Baseline: 40bcd8ac

## Goal
Train and evaluate RL from the four songs in E:/final_proj/mice/video, compare old results and previously missed moves; deliver validated improvements. Continue after usage limits via existing handoff rules.

## Doing now
Inventory and verify manifest, synchronize audio, inspect prior reference/extraction and evaluation pipeline. Do not move robot or disturb Voice.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/rl-video-1203.md | task and continuation | doing | input README and prior handoff read | this checkpoint |

## Facts found
- E:/final_proj/mice/video/README.md: 30 clips; 4 songs, 6 short unknown; per-song audio, 23 Nov cameras not synchronized and labels are backgrounds.
- handoff/tasks/rl-quality-playlist-1030.md: six prior deliverables and unresolved human/3D/beat and crossing limits; retain old baselines and checkpoints. Prior output requires actual rounded YAML and continuous limits checks before delivery.
- Main checkout is dirty and behind origin; isolated worktree from origin/main preserves other work. AI_RULES.md absent both main and origin/main.
- PC assistant keep-running check reports on, but config/ai_watch.json codex auto_resume=false; automatic resume for this desktop chat has not been established. Do not assert it works.
- Voice service PID 45284 occupies GPU; do not stop it.

## Done
- Read rules, shared memory, source README, prior handoff; isolated branch created.

## Next
1. Verify actual 30 manifest hashes and references; inventory old inputs, scripts and evaluator; align unsynchronized cameras using audio before extracting poses.
2. Compare old outputs and missed moves on common metrics; train only on valid references with held-out evaluation, preserve checkpoints and record results.
3. Deliver checked projects/previews through results and verify motion constraints; no physical motion without authorization.
4. Check watcher actual operation and whether this desktop chat is detected; record limitation and arrange authorized continuation.

## Blocked
- None established; no training has run for these inputs yet.
