# ai-rule-enforce-1220-board-stale-tasks

Owner: codex
Conversation: board-hygiene
Lease-until: 2026-12-21 03:41 +0700
Status: doing
Queue:
Tier: normal
Updated: 2026-12-21 02:56 +0700
Branch: claude/ai-rule-enforce-1220-board-stale-tasks
Last commit: c74dd114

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

## Requirements and decisions
- User 2026-12-20/21: merged task leftovers and leases expired over three days are board problems; preserve existing recent alarms, reopened work and active leases.
- User 2026-12-21 approved full audit: quota displays identify remaining percent, observation/reset timestamps with timezone, source and stale readings.
- Scope: board diagnostics and quota display only; no changes to dispatcher, task ownership or merge policy.

## Doing now
Changed QC green; publishing branch and PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Board diagnostics and verified changes | modified | changed QC 692/0 | uncommitted |
| `docs/changelog/entries/2026-12-21-board-stale-tasks.md` | Changelog entry | added | changed QC 692/0 | uncommitted |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |
| `qc/checks/check_ai_failover.py` | Board diagnostics and verified changes | modified | changed QC 692/0 | uncommitted |
| `qc/checks/check_handoff_live.py` | Board diagnostics and verified changes | modified | changed QC 692/0 | uncommitted |
| `tools/handoff_live.py` | Board diagnostics and verified changes | modified | changed QC 692/0 | uncommitted |
| `tools/limitwatch/quota.py` | Board diagnostics and verified changes | modified | changed QC 692/0 | uncommitted |

## Done
- Board digest and quota display implemented; fake regressions cover old leases, merged leftovers, reopened tasks and quota provenance. First changed QC: 690 passed, 2 failed (changelog placeholders and new entry not staged), 52.8s. Corrected; final changed QC 692 passed, 0 failed, 54.3s.

## Next
1. Push verified changes, release lease, remove completed task file in the merging PR, open PR with auto-merge.
