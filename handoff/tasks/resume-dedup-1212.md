# Prevent stale duplicate AI Watch resumes

Owner: codex
Conversation: 01a26ad1-7f37-7b91-a5ed-672e7581565b
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-12 22:20 +0700
Branch: codex/resume-dedup-1212
Last commit: -
Plan: -

## Goal
Stop obsolete or duplicate AI Watch resumptions while preserving legitimate pending work.

## Doing now
Inspect queued resume jobs and current task/lease state, then design a narrow guard and verify it.

## File status
Baseline: e0459006

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/resume-dedup-1212.md` | Record investigation | added | changed QC running | uncommitted |
| `tools/limitwatch/watcher.py` | Guard stale duplicate resumes if supported by evidence | pending | not run | uncommitted |

## Facts found
- 24 Codex sessions received the same resume prompt around 22:07; their original instructions all referenced lab-day.md.
- lab-day remains a hardware-day checklist; its local checkout also has unrelated uncommitted changes. Preserve them.
- AI Watch is running from work-reconcile-1212; inspect live state without overwriting it.

## Done
- Created isolated worktree from fetched origin/main; read ai-watch system header.

## Next
1. Inspect scheduler implementation and queued state, distinguish old duplicated sessions from active work.
2. Add a safe guard and focused regression, run changed QC, push and open PR.

## Blocked
- Nothing.
