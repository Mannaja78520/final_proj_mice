# Use current Codex quota and ignore stale limit notices

Owner: codex
Updated: 2026-12-12 12:06 +0700
Conversation: codex dispatch
Lease-until: 2026-12-12 12:51 +0700
Status: doing
Branch: codex/ai-watch-quota-1212
Last commit: aeb7061f
Plan: -

## Goal
Fix AI Watch displaying stale Codex quota and treating old or quoted limit text as a fresh limit. Keep live watcher state and other agents' edits untouched.

## Doing now
Checkpoint the six owned files. Verify in a clean worktree to exclude unrelated dirty files. Run scoped QC and one sabotage per regression family.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt via `tools/changelog.py build` | modified | `changelog.py check` ok | aeb7061f |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-codex-quota-freshness.md` | Updated Problem/Method and added Gemini `By:` line | added | `changelog.py check` ok | aeb7061f |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | Cross-session Codex quota freshness regression | modified | `check_ai_failover`+`check_ai_watch` 133/0 (fakes) | aeb7061f |
| `qc/checks/check_ai_watch.py` | Quoted tool output, forked-rollout replay, and superseded-hit regressions | modified | `check_ai_failover`+`check_ai_watch` 133/0 (fakes) | aeb7061f |
| `tools/limitwatch/quota.py` | Select newest `rate_limits` observation time across recent sessions; stop at latest per file | modified | `check_ai_failover`+`check_ai_watch` 133/0 (fakes) | aeb7061f |
| `tools/limitwatch/sources.py` | Require `event_msg` (`error`/`task_complete`), ignore replayed forked-turn `turn_id`s and superseded hits before `task_started` | modified | `check_ai_failover`+`check_ai_watch` 133/0 (fakes) | aeb7061f |

## Facts found
- 2026-12-12 10:25 board showed Codex 39% and limited; user reports 42% at 10:24 while board showed 8%.
- `tools/limitwatch/quota.py:278-312`: sorted session files by `mtime` and returned the first record instead of newest observation timestamp across sessions. A modified 09:47 file contained a 09:48 8% record while 10:24+ events had newer quota.
- `tools/limitwatch/sources.py:113-155` & live rollouts (`rollout-2026-12-12T10-27-56-...`, `rollout-2026-12-12T10-31-19-...`): Codex forked subagent rollouts replay parent history at line 726 with `timestamp` rewritten to fork creation time (`03:27:56Z`/`03:31:19Z`) while keeping the old `turn_id` (UUIDv7 `01a26816-...` = `02:30:39Z`) and `"try again at 10:12 AM"`, followed immediately by `task_started` on line 727. `ResetClock` rolled `10:12 AM` to next day (`2026-12-13T03:12:00Z`), poisoning `state["limited"]["codex"]`.
- Forked rollouts do NOT replay `rate_limits` events; only their own live turns emit `rate_limits`.

## Done
- Read-only cross-session timestamp comparison and forked-rollout provenance analysis (`_out/ai_watch` untouched).
- Fixed `tools/limitwatch/quota.py` and `tools/limitwatch/sources.py`.
- Added regressions in `qc/checks/check_ai_failover.py` and `qc/checks/check_ai_watch.py` (`133 passed, 0 failed` on fakes).
- Updated `docs/changelog/entries/2026-12-12-codex-quota-freshness.md` and rebuilt `docs/CHANGELOG.md` (`changelog ok`).

## Next
1. Finish `--changed --quiet` QC and run `tools/sabotage.py` proofs for `check_ai_failover` and `check_ai_watch`.
2. Commit owned files, push `codex/ai-watch-quota-1212`, open PR with `auto-merge` label, release lease.

## Blocked
- Nothing.
