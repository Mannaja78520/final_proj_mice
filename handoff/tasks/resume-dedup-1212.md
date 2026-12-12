# Prevent stale duplicate AI Watch resumes

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-12 23:09 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:24 +0700
Branch: codex/resume-dedup-1212
Last commit: -
Plan: -

## Goal
Stop obsolete or duplicate AI Watch resumptions while preserving legitimate pending work.

## Doing now
Verify and deliver the legacy resume guard. Prasan dispatch is a separate remaining scope.

## File status
Baseline: e0459006

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/resume-dedup-1212.md` | Record investigation | added | changed QC running | uncommitted |
| `tools/limitwatch/watcher.py` | Skip legacy resumes while board dispatcher is enabled | modified | changed QC 493/0 | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | Regression for legacy resume guard | modified | changed QC 493/0 | uncommitted |
| `docs/changelog/entries/2026-12-12-board-resume-guard.md` | Change log entry | added | changed QC 493/0 | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | changed QC 493/0 | uncommitted |

## Facts found
- 24 Codex sessions received the same resume prompt around 22:07; their original instructions all referenced lab-day.md.
- lab-day remains a hardware-day checklist; its local checkout also has unrelated uncommitted changes. Preserve them.
- AI Watch is running from work-reconcile-1212; inspect live state without overwriting it.

## Done
- Created isolated worktree from fetched origin/main; read ai-watch system header.

## Next
1. Commit and push guard, open PR with auto-merge after checks.
2. Review Prasan dispatch separately against the live board.
3. Locate Gemini decisions before asking further Inkling questions.

## Blocked
- Nothing.
