# Connect Prasan coordinator to project tasks and context

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: 01a268a1-ac84-7a90-a42c-1003a45cc576
Lease-until: 2026-12-12 19:31 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 18:46 +0700
Branch: codex/prasan-project-context-1212
Last commit: -
Plan: -

## Goal
User: Prasan showed no MICE project and seems unaware of ongoing and prior project work. Connect project, task context and safe handoffs; do not silently lose work.

## Doing now
User additionally requests conversations and plans separated within each project. Inspect existing chat filtering and plan storage; prevent project switching mid-run and preserve legacy plans without falsely assigning them. Provide bounded selected-project context for new coordinator sessions.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453; Prasan baseline 0a127e4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-project-context-1212.md` | Task handoff | added | not run | uncommitted |
| `prasan:core/tasks.py` | Build bounded project/task context | pending | not run | uncommitted |
| `prasan:core/server.py` | Supply selected project context and prevent cross-project switching mid-run | pending | not run | uncommitted |
| `prasan:core/orchestrator.py` | Associate plans with projects and preserve legacy plans | pending | not run | uncommitted |
| `prasan:web/app.js` | Distinguish plans without a recorded project | pending | not run | uncommitted |
| `prasan:config/tiers.json` | Configure context size | pending | not run | uncommitted |
| `prasan:tests/test_app.py` | Verify project context and project separation | pending | not run | uncommitted |
| `prasan:README.md` | Project separation and legacy plan Help in four languages | pending | not run | uncommitted |
| `main_python/web/help/parts/hub.html` | Prasan project Help source | pending | not run | uncommitted |
| `main_python/web/help.html` | Built Help | pending | not run | uncommitted |
| `shared/web/lang/help/th.json` | Thai Help | pending | not run | uncommitted |
| `shared/web/lang/help/zh.json` | Chinese Help | pending | not run | uncommitted |
| `shared/web/lang/help/ja.json` | Japanese Help | pending | not run | uncommitted |

## Facts found
- User settings contained zero projects. Backed up settings with checksum; added active MICE root E:/final_proj/mice/mice_system and handoff/tasks/*.md; read_queue returned 94 and real UI displayed MICE. Original checkout and data preserved.
- Prasan PR #8 merged local uncommitted coordinator changes on current code; 49 unit tests passed. Live Prasan is running from C:/Users/manma/.codex/worktrees/prasan-runtime-reconcile/prasan (PID 20116). Original E:/final_proj/prasan remains old and dirty.
- core/cleanup.py filters chats by project path, but core/orchestrator.py list_saved has no project field and core/server.py uses the currently selected project on every coordinator turn; switching projects mid-run can route later work to the wrong folder. core/server.py _orch_send uses selected project cwd but does not supply current tasks. core/tasks.py reads task files only in selected root, not all worktrees. A new coordinator has no automatic access to prior Codex chat. Never claim otherwise.
- core/orchestrator.py startup currently changes running plans to stopped and waiting/running tasks to skipped; automatic safe recovery remains unresolved and requires a distinct follow-up.

## Done
- Restored project selection and verified it in the real UI; settings backup remains outside repo.

## Next
1. Finish project-scoped plan history, bounded context and four-language Help; prove isolation and switching tests catch regressions.
2. Follow up interrupted-plan recovery without duplicating active agents; reconcile old checkout and guards in checkout-guard-1212.

## Blocked
- Nothing for isolated implementation. Existing project and app changes must not be overwritten.
