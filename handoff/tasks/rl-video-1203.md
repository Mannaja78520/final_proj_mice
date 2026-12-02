# RL from four multi-view dance videos and old baseline
Owner: codex:rl-video-1203-1203
Updated: 2026-12-03 02:59 +0700
Lease-until: 2026-12-03 03:44 +0700
Conversation: 01a23856-c968-7aa2-b27b-11237f287542
Status: doing
Branch: task/rl-video-1203
Baseline: 40bcd8ac

## Goal
Simulate MICE Voice end to end using recorded speech: transcribe with the existing MICE recognizer, compare synchronized four-camera inputs, derive a clearly simulated FAQ from verifiable speech, test question-to-answer behavior, and record timestamps, uncertainty and failures; train and evaluate RL from the four songs in E:/final_proj/mice/video, compare old results and previously missed moves; deliver validated improvements. Continue after usage limits via existing handoff rules.

## Doing now
Investigate and safely verify the existing three-AI watcher, including stale limits, desktop resume and branch-aware task discovery. QC is active elsewhere: avoid heavy GPU/disk experiments. Do not move robot or disturb Voice.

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
1. Evaluate MICE speech recognition and create simulated FAQ from the synchronized four-angle recordings, recording source timestamps and separating speculation. Transcribe speech across all clips with timestamps and uncertainty; connect instructions to video times and do not treat song lyrics as instructions. Verify actual 30 manifest hashes and references; inventory old inputs, scripts and evaluator; align unsynchronized cameras using audio before extracting poses.
2. Compare old outputs and missed moves on common metrics; train only on valid references with held-out evaluation, preserve checkpoints and record results.
3. Deliver checked projects/previews through results and verify motion constraints; no physical motion without authorization.
4. Check watcher actual operation and whether this desktop chat is detected; record limitation and arrange authorized continuation.

## Blocked
- Multiple independent QC processes running; follow shared rule and wait before heavy processing. No training or transcription has run for these inputs yet.
- AI Watch was OFF. Starting main watcher 2026-12-03 02:41 read expired historical limits and started two unwanted old resumes; stopped watcher and our spawned jobs. Logs _out/ai_watch/events.log and logs/codex-12030241-*.log. One failed app runtime provisioning. Check no collateral changes. Watcher remains OFF; task on task/rl-video-1203, not main, so fallback task discovery may miss it. Another agent owns ai-watch-lease-1202 PR #329; coordinate without modifying its files. Desktop rollout metadata cwd is E:/final_proj/mice (not repo); validate long-handoff discovery and actual desktop CLI resume before relying on it.
