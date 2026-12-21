# ai-rule-enforce-1220-drive-root-hygiene

Owner: codex
Conversation: drive-root-hygiene-final
Lease-until: 2026-12-21 20:05 +0700
Status: doing
Queue:
Tier: normal
Updated: 2026-12-21 19:20 +0700
Branch: claude/ai-rule-enforce-1220-drive-root-hygiene
Last commit: 12a175d3

Plan: -

## Goal
Add a Windows drive-root QC guard using a task-start baseline to detect new loose entries on C: and E:. Route managed AI scratch files into repo .local and report unexpected additions without deleting existing files.

Part of `ai-rule-enforce-1220`. Done when: Temporary fake-drive tests detect new entries, allow pre-existing entries, handle missing drives and verify .local scratch routing. Scoped QC passes.

Only these files:
- `tools/drive_root_guard.py`
- `tools/pc_assistant_ensure.py`
- `tools/limitwatch/jobs.py`
- `qc/checks/check_drive_root_guard.py`
- `qc/data/scope.json`
- `docs/systems.json`
- `docs/systems/agents.md`
- `docs/systems/qc.md`
- `docs/changelog/entries/*-drive-root-hygiene.md`
- `docs/CHANGELOG.md`
- `main_python/web/help/parts/qc.html`
- `main_python/web/help.html`
- `shared/web/lang/help/*.json`

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 088ef566

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-21-drive-root-hygiene.md` | - | added | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/full-test.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |
| `qc/checks/check_drive_root_guard.py` | - | added | not run | uncommitted |
| `qc/data/scope.json` | - | modified | not run | uncommitted |
| `tools/drive_root_guard.py` | - | added | not run | uncommitted |
| `tools/limitwatch/jobs.py` | - | modified | not run | uncommitted |
| `tools/pc_assistant_ensure.py` | - | modified | not run | uncommitted |

## Next
1. Reconcile latest main after #584, verify changed QC, push and open auto-merge PR.

## Requirements and decisions
2026-12-21 user approved task-start detection and safe scratch routing. Never delete or modify existing drive-root entries, never claim every new entry was created by AI, preserve baseline per worktree. Parent owns LeaseDispatcher; integrate through shared helper after PR availability.

## Doing now
Wait for #584 to land, then reconcile latest main; run final changed QC and publish this narrow PR.

## Done
- Captured immutable immediate-entry baseline per worktree, Windows drives only; fixture 11 passed, 0 failed.
- Scoped QC 2026-12-21 after main d59c108b: 1081 passed, 0 failed in 62.7s. Earlier broad selection was corrected by naming the exact implementation path in its check; unrelated unbuilt firmware was excluded by normal scope resolution, no checks weakened. Previous watcher duplicate failure did not repeat under normal QC mutex.
- No actual drive-root files modified or deleted.
