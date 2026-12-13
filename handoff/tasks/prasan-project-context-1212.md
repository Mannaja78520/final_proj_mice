# Connect Prasan coordinator to project tasks and context

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: agy dispatch
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-12 19:32 +0700
Branch: codex/prasan-project-context-1212
Last commit: 1fa7854e
Plan: -

## Goal
User: Prasan showed no MICE project and seems unaware of ongoing and prior project work. Connect project, task context and safe handoffs; do not silently lose work.

## Requirements and decisions
- 2026-12-13 (user, project chat 07:57Z): resolve conflicts on PR #479 and PR #463, check the duplicated parts, keep Help and records complete.
- 2026-12-13 (user, project chat 02:30Z): read rules from the checkout's own paths, not E:/; report skills or tools that are missing here, never claim they ran.
- 2026-12-13 (Claude): merging, closing either PR or adding the auto-merge label were not asked; left to the user.
- Open: whether to merge both PRs or merge #479 and close #463 (they carry the same Help); user decides.

## Doing now
Done for this scoped PR: Prasan PR #9 merged (`8a4280be`); MICE `--changed` QC passed (`1831/0`, 80.8s). Pushing MICE Help/changelog/records PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Built change log | modified | MICE QC 1831/0 | d03679f2 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-project-conversations.md` | Change log | added | MICE QC 1831/0 | d03679f2 |
| `docs/experiments/experiment-records.md` | Project isolation test evidence | modified | not run after edit | d03679f2 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `main_python/web/help.html` | Built Help | modified | MICE QC 1831/0 | d03679f2 |
| `main_python/web/help/parts/hub.html` | Prasan project Help source | modified | MICE QC 1831/0 | d03679f2 |
| `shared/web/lang/help/ja.json` | Japanese Help | modified | MICE QC 1831/0 | d03679f2 |
| `shared/web/lang/help/th.json` | Thai Help | modified | MICE QC 1831/0 | d03679f2 |
| `shared/web/lang/help/zh.json` | Chinese Help | modified | MICE QC 1831/0 | d03679f2 |

## Facts found
- User settings contained zero projects. Backed up settings with checksum; added active MICE root E:/final_proj/mice/mice_system and handoff/tasks/*.md; read_queue returned 94 and real UI displayed MICE. Original checkout and data preserved.
- Prasan PR #8 merged local uncommitted coordinator changes on current code; 49 unit tests passed. Live Prasan is running from C:/Users/manma/.codex/worktrees/prasan-runtime-reconcile/prasan (PID 20116). Original E:/final_proj/prasan remains old and dirty.
- core/cleanup.py filters chats by the main project path only, excluding linked worktrees; discover linked worktree paths from Git once per chat list without including unrelated repos. core/orchestrator.py list_saved has no project field and core/server.py uses the currently selected project on every coordinator turn; switching projects mid-run can route later work to the wrong folder. core/server.py _orch_send uses selected project cwd but does not supply current tasks. core/tasks.py reads task files only in selected root, not all worktrees. A new coordinator has no automatic access to prior Codex chat. Never claim otherwise.
- core/orchestrator.py startup currently changes running plans to stopped and waiting/running tasks to skipped; automatic safe recovery remains unresolved and requires a distinct follow-up.

## Done
- 2026-12-13 Claude: merged origin/main 7390b168 to clear conflicts; kept every line of experiment-records.md from both sides; rebuilt CHANGELOG.md; carried PR #479's QC line so both PRs hold the same record block and either can merge second cleanly.
- Restored project selection and verified it in the real UI; settings backup remains outside repo.
- Prasan PR https://github.com/Mannaja78520/prasan/pull/9 merged (`8a4280be`, commits `38ba2dc`, `1e472f3`, `8787926`): project-scoped plans, linked-worktree chats (with Windows `os.path.samefile` + path resolution), evidence-based legacy grouping, idle plan move, verified status tags requiring task-specific proof (never trusting AI output), 4-language UI (`th`/`en`/`zh`/`ja`), and short CSS transitions honoring `prefers-reduced-motion`. Verified: unittest 61/0 local + GitHub Actions Windows green, headless Edge desktop-light + phone-dark-reduced-motion 0 errors, sabotage 3/3 (plus prior 4/4).
- MICE 4-language Help, changelog, and experiment records updated and verified with `python qc/run_qc.py --changed --quiet` (`1831 passed, 0 failed in 80.8s`).

## Next
1. Separate follow-up: interrupted-plan recovery without duplicating active agents; broader 4-language UI + shared Hub default with per-app overrides across remaining MICE/partner apps (Photobooth untouched while in use); reconcile old checkout and guards in checkout-guard-1212.

## Blocked
- Nothing for isolated implementation. Existing project and app changes must not be overwritten.
