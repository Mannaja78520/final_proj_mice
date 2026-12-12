# Use current Codex quota and ignore stale limit notices

Owner: gemini:ai-watch
Updated: 2026-12-12 10:33 +0700
Conversation: agy dispatch
Lease-until: 2026-12-12 11:18 +0700
Status: doing
Branch: codex/ai-watch-quota-1212
Last commit: -
Plan: -

## Goal
Fix AI Watch displaying stale Codex quota and treating old or quoted limit text as a fresh limit. Keep live watcher state and other agents' edits untouched.

## Doing now
Prove quota selection and stale-error hypotheses with timestamped rollout evidence; write targeted regression tests, then fix quota and limit parsing in this worktree. Coordinate QC with other workers.

## File status
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/ai-watch-quota-1212.md` | Evidence and plan | uncommitted | not run | uncommitted |
| `tools/limitwatch/quota.py` | Select quota using observation time | pending | not run | uncommitted |
| `tools/limitwatch/sources.py` | Check event provenance and age | pending | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | Cross-session quota regression | pending | not run | uncommitted |
| `qc/checks/check_ai_watch.py` | Stale and quoted limit regression | pending | not run | uncommitted |

## Facts found
- 2026-12-12 10:25 board showed Codex 39% and limited; user reports 42% at 10:24 while board showed 8%.
- tools/limitwatch/quota.py sorts session files by mtime and returns the first record instead of newest record timestamp across sessions. A modified 09:47 file contained a 09:48 8% record while 10:24+ events had newer quota.
- ai_watch events at 10:18 reprocessed a task_complete error with actual timestamp 09:52 and reset 10:12, resulting in an erroneous reset next day; investigate exact scan and time parsing before fixing.

## Done
- Read-only cross-session timestamp comparison. Existing watchdog state was not modified.

## Next
1. Verify event provenance and reset parsing, add regressions, implement smallest fix.

## Blocked
- Nothing.
