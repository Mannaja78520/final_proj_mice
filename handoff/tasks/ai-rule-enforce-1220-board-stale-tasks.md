# ai-rule-enforce-1220-board-stale-tasks

Owner:
Conversation:
Lease-until:
Status: doing
Queue: auto
Tier: normal
Updated: 2026-12-20 22:12 +0700
Branch: claude/ai-rule-enforce-1220-board-stale-tasks
Last commit: -

## Goal
Report merged PRs with leftover task files and leases expired more than three days ago in board PROBLEMS. Preserve detection of newer work and active leases.

Part of `ai-rule-enforce-1220`. Done when: Mock board tests detect both problems, preserve existing lease alarms and avoid falsely flagging reopened tasks or renewed leases. Scoped QC passes.

Only these files:
- `tools/handoff_live.py`
- `qc/checks/check_handoff_live.py`
- `docs/changelog/entries/*-board-stale-tasks.md`
- `docs/CHANGELOG.md`
- `main_python/web/help/parts/qc.html`
- `main_python/web/help.html`
- `shared/web/lang/help/*.json`

## Next
1. Report merged PRs with leftover task files and leases expired more than three days ago in board PROBLEMS. Preserve detection of newer work and active leases.
