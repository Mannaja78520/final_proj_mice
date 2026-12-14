# Prasan: recover interrupted plans without duplicating active agents

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 08:37 +0000
Branch: main
Last commit: -
Plan: -

## Goal
Moved from handoff/tasks/prasan-project-context-1212.md (PR #463, done) so the follow-up is not lost when that file is deleted. Prasan app only.
On Prasan startup, running plans become stopped and waiting/running tasks become skipped. Recover interrupted plans safely, without starting a second agent on work that is still running.

## Requirements and decisions
- 2026-12-12 (prasan-project-context-1212, Next): interrupted-plan recovery without duplicating active agents is separate follow-up work.
- 2026-12-13 (user, project chat 08:36Z): handle the task-file cleanup fully; this file was split out so the follow-up stays open.
- Open: how a restart decides a plan's agent is really gone (process check, lease, heartbeat); not yet decided.

## Doing now
Not started.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: -

No edits yet.

## Facts found
- From prasan-project-context-1212 (not re-checked): Prasan core/orchestrator.py startup changes running plans to stopped and waiting/running tasks to skipped; automatic safe recovery is unresolved.
- core/server.py uses the currently selected project on every coordinator turn; switching projects mid-run can route later work to the wrong folder.

## Done
- Nothing yet.

## Next
1. In the Prasan repo, read core/orchestrator.py startup and write the recovery design (what proves an agent is gone) under Requirements and decisions.

## Blocked
- Nothing.
