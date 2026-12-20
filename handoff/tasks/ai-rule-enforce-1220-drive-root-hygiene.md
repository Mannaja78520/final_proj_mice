# ai-rule-enforce-1220-drive-root-hygiene

Owner: codex
Conversation: drive-root-hygiene-1221
Lease-until: 2026-12-21 03:45 +0700
Status: doing
Queue:
Tier: normal
Updated: 2026-12-21 03:00 +0700
Branch: claude/ai-rule-enforce-1220-drive-root-hygiene
Last commit: -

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

## Next
1. Add a Windows drive-root QC guard using a task-start baseline to detect new loose entries on C: and E:. Route managed AI scratch files into repo .local and report unexpected additions without deleting existing files.

## Requirements and decisions
2026-12-21 user approved task-start detection and safe scratch routing. Never delete or modify existing drive-root entries, never claim every new entry was created by AI, preserve baseline per worktree. Parent owns LeaseDispatcher; integrate through shared helper after PR availability.

## Doing now
Build read-only immediate-entry inventory and compare it with immutable worktree baseline; route managed temporary paths under .local; fixture test absent drives and unrelated entries.
