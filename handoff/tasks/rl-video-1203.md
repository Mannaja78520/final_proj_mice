# RL from four multi-view dance videos and old baseline
Owner: codex:12030238-dd35
Updated: 2026-12-03 02:41 +0700
Lease-until: 2026-12-03 03:26 +0700
Conversation: 01a23843-87d2-78e1-8772-90611e8bb669
Status: doing
Branch: task/rl-video-1203
Baseline: 40bcd8ac

## Goal
Transcribe and review speech in all clips with timestamps and uncertainty; train and evaluate RL from the four songs in E:/final_proj/mice/video, compare old results and previously missed moves; deliver validated improvements. Continue after usage limits via existing handoff rules.

## Doing now
QC processes are running elsewhere: avoid heavy GPU and disk experiments. Inspect old evaluation, transcription tooling and watcher while waiting; then verify manifest and synchronize audio. Do not move robot or disturb Voice.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/rl-video-1203.md | task and continuation | doing | input README and prior handoff read | this checkpoint |

## Facts found
- E:/final_proj/mice/video/README.md: 30 clips; 4 songs, 6 short unknown; per-song audio, 23 Nov cameras not synchronized and labels are backgrounds.
- handoff/tasks/rl-quality-playlist-1030.md: six prior deliverables and unresolved human/3D/beat and crossing limits; retain old baselines and checkpoints. Prior output requires actual rounded YAML and continuous limits checks before delivery.
- Main checkout is dirty and behind origin; isolated worktree from origin/main preserves other work. AI_RULES.md absent both main and origin/main.
- PC assistant keep-running check reports on; ai_watch config scans Codex rollout files and auto_resume=false means it must launch the resume itself. No running ai_watch process found and actual desktop-chat detection/resume is unverified; do not assert it works.
- Voice service PID 45284 occupies GPU; do not stop it. Multiple qc/run_qc.py processes active; avoid heavy processing during QC.

## Done
- Read rules, shared memory, source README, prior handoff; isolated branch created.

## Next
1. Transcribe speech across all clips with timestamps and uncertainty; connect instructions to video times and do not treat song lyrics as instructions. Verify actual 30 manifest hashes and references; inventory old inputs, scripts and evaluator; align unsynchronized cameras using audio before extracting poses.
2. Compare old outputs and missed moves on common metrics; train only on valid references with held-out evaluation, preserve checkpoints and record results.
3. Deliver checked projects/previews through results and verify motion constraints; no physical motion without authorization.
4. Check watcher actual operation and whether this desktop chat is detected; record limitation and arrange authorized continuation.

## Blocked
- Multiple independent QC processes running; follow shared rule and wait before heavy processing. No training or transcription has run for these inputs yet.
- Watcher is not verified running or connected to this desktop chat; the task exists on branch task/rl-video-1203, not main, so verify discovery before relying on handoff.
