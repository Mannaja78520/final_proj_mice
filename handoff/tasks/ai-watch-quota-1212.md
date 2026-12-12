# Use current Codex quota and ignore stale limit notices

Owner:
Updated: 2026-12-12 12:15 +0700
Conversation: codex dispatch
Lease-until:
Status: done
Branch: codex/ai-watch-quota-1212
Last commit: 7dc4736c
Plan: -

## Goal
Fix AI Watch displaying stale Codex quota and treating old or quoted limit text as a fresh limit. Keep live watcher state and other agents' edits untouched.

## Doing now

- None. Local verification is complete.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e75d23b4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt with the latest upstream entries | modified | changelog check passed | 7dc4736c |
| `docs/changelog/entries/2026-12-12-codex-quota-freshness.md` | Updated Problem/Method and added Gemini `By:` line | added | `changelog.py check` ok | aeb7061f |
| `qc/checks/check_ai_failover.py` | Cross-session Codex quota freshness regression | modified | Scoped QC 572/0 and sabotage caught (fakes) | aeb7061f |
| `qc/checks/check_ai_watch.py` | Quoted tool output, forked-rollout replay, and superseded-hit regressions | modified | Scoped QC 572/0 and sabotage caught (fakes) | aeb7061f |
| `tools/limitwatch/quota.py` | Select newest `rate_limits` observation time across recent sessions; stop at latest per file | modified | Scoped QC 572/0 and sabotage caught (fakes) | aeb7061f |
| `tools/limitwatch/sources.py` | Require `event_msg` (`error`/`task_complete`), ignore replayed forked-turn `turn_id`s and superseded hits before `task_started` | modified | Scoped QC 572/0 and sabotage caught (fakes) | aeb7061f |

| `docs/experiments/experiment-records.md` | Recorded QC, sabotage, and CI evidence | modified | Results transcribed from QC output | this checkpoint |
| `handoff/tasks/ai-watch-quota-1212.md` | Recorded delivery and released lease | added | Reviewed against branch diff | this checkpoint |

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

- Pushed the fix and opened PR #453. Merged upstream documentation changes twice and regenerated the changelog.
- Changed QC on f628987e passed 572 assertions in 123.4 s. Latest upstream merge changed no QC checks or limitwatch code.
- Both sabotage checks detected reverted behavior and passed again after restoration.
- GitHub Windows CI had three Studio assertions fail on an earlier checkpoint after passing with identical task code. Final checkpoint CI will determine merge eligibility.

## Next

- GitHub auto-merge after required checks pass.

## Blocked

- None for local delivery. GitHub checks govern merge.
