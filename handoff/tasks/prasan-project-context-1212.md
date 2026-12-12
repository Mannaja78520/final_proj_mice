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
Complete project separation: infer legacy plan ownership only with reliable evidence and allow a person to move plans; implement verified status tags. User also requested Thai/English/Chinese/Japanese UI across all MICE and partner apps, shared Hub default with per-app overrides, and short responsive motion respecting reduced-motion. Keep this broad work tracked after this scoped PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453; Prasan baseline 0a127e4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-project-context-1212.md` | Task handoff | modified | not run after edit | uncommitted |
| `docs/experiments/experiment-records.md` | Project isolation test evidence | modified | not run after edit | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-project-conversations.md` | Change log | added | MICE QC 1831/0 | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | MICE QC 1831/0 | uncommitted |
| `prasan:core/tasks.py` | Build bounded project/task context | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:core/cleanup.py` | Include linked worktrees in selected project chat history | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:core/providers.py` | Match chat paths against project worktrees | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:core/server.py` | Supply selected project context and prevent cross-project switching mid-run | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:core/orchestrator.py` | Associate plans with projects and preserve legacy plans | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:web/app.js` | Distinguish plans without a recorded project | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:config/tiers.json` | Configure context size | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:tests/test_app.py` | Verify project context and project separation | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `prasan:README.md` | Project separation and legacy plan Help in four languages | committed | tests 55/0; Edge desktop + phone | 47593e3 |
| `main_python/web/help/parts/hub.html` | Prasan project Help source | modified | MICE QC 1831/0 | uncommitted |
| `main_python/web/help.html` | Built Help | modified | MICE QC 1831/0 | uncommitted |
| `shared/web/lang/help/th.json` | Thai Help | modified | MICE QC 1831/0 | uncommitted |
| `shared/web/lang/help/zh.json` | Chinese Help | modified | MICE QC 1831/0 | uncommitted |
| `shared/web/lang/help/ja.json` | Japanese Help | modified | MICE QC 1831/0 | uncommitted |

## Facts found
- User settings contained zero projects. Backed up settings with checksum; added active MICE root E:/final_proj/mice/mice_system and handoff/tasks/*.md; read_queue returned 94 and real UI displayed MICE. Original checkout and data preserved.
- Prasan PR #8 merged local uncommitted coordinator changes on current code; 49 unit tests passed. Live Prasan is running from C:/Users/manma/.codex/worktrees/prasan-runtime-reconcile/prasan (PID 20116). Original E:/final_proj/prasan remains old and dirty.
- core/cleanup.py filters chats by the main project path only, excluding linked worktrees; discover linked worktree paths from Git once per chat list without including unrelated repos. core/orchestrator.py list_saved has no project field and core/server.py uses the currently selected project on every coordinator turn; switching projects mid-run can route later work to the wrong folder. core/server.py _orch_send uses selected project cwd but does not supply current tasks. core/tasks.py reads task files only in selected root, not all worktrees. A new coordinator has no automatic access to prior Codex chat. Never claim otherwise.
- core/orchestrator.py startup currently changes running plans to stopped and waiting/running tasks to skipped; automatic safe recovery remains unresolved and requires a distinct follow-up.

## Done
- Restored project selection and verified it in the real UI; settings backup remains outside repo.
- Prasan draft PR https://github.com/Mannaja78520/prasan/pull/9 contains project-scoped plans, linked-worktree chats, fresh coordinator task snapshot, switch guard, tests and Help. Unit 55/0; simulated Edge desktop/phone and sabotage 4/4. Real history metadata showed 166 worktree chats excluded by the old filter.
- User decided a shared Hub language with per-app overrides; all relevant apps including partner apps need Thai/English/Chinese/Japanese UI, not only Help. Use short useful animation, reduced-motion support and no speed loss; Photobooth stays untouched while in use. User approved unassigned legacy plans, evidence-based ownership, user-controlled moves, and resolved only with task-specific proof.

## Next
1. Add evidence-based legacy plan grouping and a user-controlled move; add proven statuses without treating AI claims as completion. Finish four-language UI, not just Help, and safe motion. Draft PR #9 is not ready.
2. Follow up interrupted-plan recovery without duplicating active agents; reconcile old checkout and guards in checkout-guard-1212.

## Blocked
- Nothing for isolated implementation. Existing project and app changes must not be overwritten.
