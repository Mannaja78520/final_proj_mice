# Watcher must not wake finished or held tasks on its first start

Owner: gemini:safestart-1211
Conversation: 211d55be-dc22-45cd-b927-275aac76deca
Lease-until: 2026-12-11 01:11 +0700
Status: doing
Updated: 2026-12-11 00:26 +0700
Branch: claude/watcher-safe-start-1211
Last commit: -
Plan: -

## Goal
User 2026-12-10: the watcher starts by itself and work goes on, without starting work that is done or already held.

## Doing now
Committing final changes, running `--changed` QC, pushing `claude/watcher-safe-start-1211`, and opening PR with label `auto-merge`.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/handoff_live.py` | Add `origin_slug`, `merged_prs`, `branch_merged_in_git`, `resolve_copy`, worktree `gone` filter, `done` cancels live lease | done | `check_ai_watch_lease` + sabotage 5/5 + `check_handoff_live` PASS | pending |
| `tools/limitwatch/lease_dispatch.py` | Merged branch/PR & on-main done in `is_done`; newest copy + `unsure` skip; live-lease guard; `observe_only` first-start baseline | done | `check_ai_watch_lease` + sabotage 5/5 + `check_ai_failover` PASS | pending |
| `tools/limitwatch/watcher.py` | First-start `observe_only` baseline tick (records only, no reassign/auto_dispatch) | done | `check_ai_watch_lease` + sabotage 5/5 + `check_ai_watch` PASS | pending |
| `qc/checks/check_ai_watch_lease.py` | Add `_check_safe_start` (merged PR/branch, stale worktree, newest copy, unsure skip, first-start baseline) | done | `check_ai_watch_lease` 37/37 PASS, sabotage 5/5 caught | pending |
| `docs/changelog/entries/2026-12-11-watcher-safe-start-1211.md` + `docs/CHANGELOG.md` | Changelog entry + rebuilt index | done | `check_changelog` PASS | pending |
| `docs/systems/agents.md` | Rebuilt system map for task file | done | `check_systems` PASS | pending |
| `handoff/tasks/watcher-safe-start-1211.md` | Updated facts, file status, done | done | `check_systems` PASS | pending |

## Facts found
- Reassign code: `tools/limitwatch/lease_dispatch.py` (`tick`, `_in_flight`, `discover_tasks`, `is_done`, `_try_reassign`).
- `automerge-team-1210`: PR #395 (`gemini/automerge-team-1210`) merged; file is on `origin/main` with `Status: done` and `Last commit: this checkpoint`. `L.on_origin("this checkpoint", ...)` returned False so `is_done` was False, and `Lease-until` was within `reassign_max_age_hours` (6h).
- `live-board-1210`: PR #402 (`claude/live-board-1210`) merged and file deleted on `origin/main`. `handoff_live.task_copies()` filtered `gone` on git refs but NOT on worktree checkouts, so stale worktrees (`wt_board1210`, `wt_mice_ids`, `wt_prclean1210`) resurrected it with `Status: doing`.
- `rl-video-1203`: live lease by `gemini` on `task/rl-video-1203` (`Updated: 00:18`, `Lease-until: 01:03`). `_in_flight` returned True (`now - end <= 6h`), `_try_reassign` did not guard live leases against non-limit / post-ping updates, `discover_tasks` ignored `fetch` errors and used `live_copies` over `newest`, and `Watcher.tick` had no first-start observe-only baseline.

## Done
- Diagnosed all 3 false-reassign cases (`automerge-team-1210`, `live-board-1210`, `rl-video-1203`).
- Implemented merged branch/PR detection, stale worktree `gone` filtering, newest-copy resolution with unsure-skip guards, live-lease protection, and first-start observe-only baseline.
- Added `_check_safe_start` in `qc/checks/check_ai_watch_lease.py` and proved 5/5 sabotages caught via `tools/sabotage.py`.
- Added changelog entry and rebuilt `docs/CHANGELOG.md` and `docs/systems/agents.md`.

## Next
1. Push branch and open PR with label `auto-merge` (GitHub `full-qc` merges when green). Real watcher not started.

## Blocked
- nothing
