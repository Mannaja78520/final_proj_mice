# Take over a task only when its AI is proven stopped

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: ai-audit-fix-1223
Lease-until: 2026-12-23 14:02 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 13:17 +0700
Branch: claude/ai-owner-proof-1223
Last commit: 281b2d27
Plan: -

## Goal
Fix the ten findings of the AI teamwork audit. This task: items 1 to 4 (takeover with proof, one gate for direct dispatch, honest availability, closing merged tasks).

## Requirements and decisions
- 2026-12-23, user (project thread): fix all ten audit items to the end, shared rules and config included.
- Item 1: a task moves to another worker only when the former process is proven gone; unclear stays with the owner.
- Item 2: direct Codex and Gemini dispatch obeys pause, lease and tier like AI Watch.
- Item 3: a ping timeout is "unknown", not "unavailable"; use the real quota when it can be read.
- Item 4: a merged task leaves the board with an archive line; its open checks move to leftover-verify-1223.
- Kind: rules tasks are never taken over by themselves (rule of 2026-12-21).

## Doing now
Review findings fixed; checks, PR, merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 066cf058

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | - | modified | not run | 281b2d27 |
| `docs/CHANGELOG.md` | - | modified | not run | 281b2d27 |
| `docs/archive/tasks_done.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-23-ai-owner-proof-1223.md` | - | added | not run | 281b2d27 |
| `docs/changelog/entries/2026-12-23-handoff-tidy-1223.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | - | modified | not run | 281b2d27 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 281b2d27 |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `handoff/tasks/ai-failover-1210.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/ai-watch-claude-handoff-1211.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/ai-watch-completion-1211.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/ai-watch-lease-1202.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/app-update-win-path-1205.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/camera-virtual-device.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/deploy-qc-1203.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/deploy-qc-guest-wait.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/deploy-test-full-1220.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/device-neutral-guest-labels.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/dynamic-paths-1219.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/face-data-map.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/fix-watchdog-aiwatch-loop-1215.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/full-test-1204.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/gacha-trial100-1216.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/gemini-lang-parity-1210.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/guard-main-root-1211.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/hub-cold-font-1205.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/leftover-verify-1223.md` | - | added | not run | uncommitted |
| `handoff/tasks/model-check-1219.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/no-popup-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/no-popup-qc-1218.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-files-hang-1219.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-jerk-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-resume-upload-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-sd-retry-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-show-stall-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-start-at-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/nong-wifi-speed-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/partner-update-1205.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/portable-skills-1213.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/qc-child-thread-1214.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/qc-health-nvidia-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/servo-torque-docs-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/sim-torque-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/studio-hub-jump-1219.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/studio-over-accel-1210.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/table-import-export-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/task-files-cleanup-1210.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/vm-winget-uninstall-1205.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/voice-helper-alive-1217.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/watcher-safe-start-1211.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/web-skills-required-1218.md` | - | deleted | not run | uncommitted |
| `qc/checks/check_ai_dispatch.py` | - | modified | not run | uncommitted |
| `qc/checks/check_direct_gate.py` | - | added | not run | uncommitted |
| `qc/checks/check_handoff_tidy.py` | - | added | not run | uncommitted |
| `qc/checks/check_owner_proof.py` | - | added | not run | uncommitted |
| `tools/codex_dispatch.py` | - | modified | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |
| `tools/handoff_tidy.py` | - | added | not run | uncommitted |
| `tools/limitwatch/brief.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | - | modified | not run | 281b2d27 |
| `tools/limitwatch/direct_gate.py` | - | added | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | 281b2d27 |
| `tools/limitwatch/owner_proof.py` | - | added | not run | uncommitted |
| `tools/limitwatch/pinger.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |

## Facts found
- `tools/limitwatch/owner_proof.py`: record in `.local/ai_watch/owners/<task>.json`; anything unclear means "not proven".
- `tools/limitwatch/direct_gate.py`: gate for `codex_dispatch.py` / `gemini_dispatch.py`; AI Watch launches pass through `MICE_DISPATCH_TASK`.
- `tools/limitwatch/pinger.py` `_unclear`: a ping without answer reads the quota, else status `unknown`.
- run_qc holds one lock per PC: give all check names to one command, parallel commands only wait.

## Done
- Code and new checks for items 1 to 4 written.
- Independent Gemini review: 5 findings, all confirmed in the code and fixed with new assertions.
- 44 merged task files closed (`docs/archive/tasks_done.md`).

## Next
1. Related checks, `--changed`, independent review, PR with auto-merge, follow to merge.

## Blocked
- nothing
