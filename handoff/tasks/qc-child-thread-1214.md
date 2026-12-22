# Isolate QC fake child processes

Owner: gemini
Queue: auto
Kind: project
Tier: normal
Conversation: send-202612222035
Lease-until: 2026-12-22 21:20 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 20:35 +0700
Branch: codex/qc-child-thread-1214
Last commit: -
Plan: -

## Goal
Fix the repeated QC background-thread exception and make such failures visible to QC.

## Requirements and decisions
- User 2026-12-14: continue cloud-board-1213; its handoff requires this separate narrow task and session.
- Never assign a fake PID that Windows cleanup could target. Preserve existing experiment records.

## Doing now
Task prepared for a fresh session; inspect the subsystem and reproduce safely before editing.

## File status
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/qc-child-thread-1214.md` | Separate QC task | added | not run | this checkpoint |

## Facts found
- Cloud-board PR #485: three changed-QC runs reported 936/0 but printed AttributeError for a fake Process with no pid in main_python/children.py:94. Original traceback unavailable.
- qc/checks/check_voice_helper.py:_check_expired_start leaves a fake process adopted by global children.CHILDREN through VoiceHelper.start. Inspect and confirm in this branch.
- Cloud-board branch has unrelated dirty generated files; leave that worktree untouched.

## Done
- Created separate branch from fetched origin/main and this task.

## Next
1. Claim task in a fresh session, inspect subsystem rules and isolate fake child registration.
2. Make background-thread failures observable without weakening assertions; verify with scoped checks and record evidence.
3. Deliver fix separately, then resume cloud-board-1213 after it is available.

## Blocked
- Nothing known.
