# Clean up finished handoff task files

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:task-files-cleanup-1210
Conversation: task-files-cleanup-1210
Lease-until: 2026-12-11 05:08 +0700
Status: doing
Updated: 2026-12-11 04:23 +0700
Branch: claude/task-files-cleanup-1210
Last commit: 1bcb22ac
Plan: -

## Goal
Clean up merged handoff task files and fix PR 421 `full-qc` failures (`handoff/tasks/lab-day.md` header and 150-line limit).

## Doing now
Committing `lab-day.md` fix, pushing to PR 421, releasing lease, and verifying `auto-merge` label.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c97d1ee4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/systems/agents.md` | Rebuilt via `tools/systems.py build` after merging `origin/main` | modified | `systems` PASS (265/0) | 4a623099 |
| `handoff/tasks/ai-calibration-1211.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/ai-model-tiers-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/ai-rules-gen-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/ai-status-page-1124.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/all-apps-together-1125.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/auto-headers-1211.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/automerge-team-1210.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/bug-hunt-1120.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/built-so-far-2026-10.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/camcaps-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/cameras-hub-1123.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/chat-panel-spike-1210.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/faq-strict-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/fast-lane-qc-1203.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/friend-ov-lane-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/friend-update-1201.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/hardware-auto-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/help-cute-1122.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/help-friend-apps-1124.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/help-friend-repos-1124.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/hub-reopen-page-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/install-1201.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/installer-e2e-1203.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/job-scheduler-1125.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/kv-cache-1127.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/lab-day.md` | Fixed header (`Updated`, `Last commit`) and trimmed stale merged-PR bullets (151 -> 118 lines) | modified | `--changed` 70/0, `handoff_first handoff_fields systems changelog` 265/0 | uncommitted |
| `handoff/tasks/lab-noncam-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/lag-diagnosis-1126.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/llm-runtimes-intel-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/llm-runtimes-nvidia-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/moe-round2-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/nong-ota-margin-1210.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/nuc-no-gpu-1201.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/person-tests.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/photobooth-tag-010.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/polite-job-mem-gate-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/qc-pc-isolation-1125.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/review-sonnet-work-2026-11-26.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/scale-ids-1121.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/security-questions-1204.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/shared-skills-1210.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/speed-up-code-1201.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/staged-pipeline-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/test-everything-1122.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/themes-1123.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/tier-fix-1202.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/uninstall-timeout-1205.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/usb-scan-release-1210.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/vm-shortcut-check-1205.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/voice-idle-unload-1126.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/voice-user-clips-1106.md` | - | deleted | not run | 4a623099 |
| `handoff/tasks/web-entries-1203.md` | - | deleted | not run | 4a623099 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- PR 421 `full-qc` failed on `linux (2)` (`check_handoff_first`: `lab-day.md` was 151 lines > 150 limit) and `linux (5)` (`check_handoff_fields`: `lab-day.md` had legacy `Updated: 2026-10-23 03:28 (Bangkok)` and `Last commit: see git log`).
- Merging `origin/main` (`c97d1ee4`) conflicted only in generated `docs/systems/agents.md`; resolved via `python tools/systems.py build`.

## Done
- Merged `origin/main` into `claude/task-files-cleanup-1210` (`1bcb22ac`) and rebuilt `docs/systems/agents.md`.
- Fixed `handoff/tasks/lab-day.md` header (`Updated: 2026-12-11 04:25 +0700`, `Last commit: -`) and trimmed stale merged-PR bullets from 151 to 118 lines while keeping genuine hardware/lab/PC/NUC items.
- Ran `python qc/run_qc.py --changed --quiet` (70 passed, 0 failed) and `python qc/run_qc.py --quiet handoff_first handoff_fields systems changelog` (265 passed, 0 failed).

## Next
1. Wait for GitHub `full-qc` and `quick-qc` on PR #421 (`auto-merge` will squash-merge when green).

## Blocked
- nothing
