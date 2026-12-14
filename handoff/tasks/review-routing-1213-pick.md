# Review goes to another vendor than the author

Owner: claude-cloud
Conversation: cloud-review-routing-1214
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 12:28 +0700
Branch: claude/review-routing-1213-pick
Last commit: -
Plan: -

## Goal
Part `pick` of `review-routing-1213` (plan in PR #482): send a reviewer task to an AI of a different vendor from the author, chosen from agents with quota left; when none is free, record that no independent review happened (never a pass) and say Claude Duet can be sent the brief by hand.

## Requirements and decisions
- 2026-12-14, user (Claude Duet chat): handle all review-routing work as the cloud session sees fit; cloud builds this part.
- 2026-12-11, user via PR #440: Claude takes queued work only for Role planner or reviewer. Kept: this part only removes a same-vendor reviewer, it adds no work for Claude.

## Doing now
Implemented and checked; PR open.

## File status
Baseline: ab9b602f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/limitwatch/agents.py` | `takes(..., written_by)` and `same_vendor` | committed | check_ai_failover | this checkpoint |
| `tools/limitwatch/lease_dispatch.py` | pass `Written-by` in 3 pick paths; NO_INDEPENDENT_REVIEW event | committed | check_ai_failover | this checkpoint |
| `tools/limitwatch/completion.py` | pass `Written-by` on hand-over to another AI | committed | QC --changed | this checkpoint |
| `config/handoff_fields.json` | allow `Written-by:` header | committed | QC --changed | this checkpoint |
| `qc/checks/check_ai_failover.py` | 5 mock-data dispatch cases + same_vendor | committed | sabotage: 3 failed when the vendor check was removed | this checkpoint |
| `docs/changelog/entries/2026-12-14-review-pick-other-vendor.md` | change-log entry | committed | changelog check | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt | committed | changelog check | this checkpoint |
| `handoff/tasks/review-routing-1213-pick.md` | this record | committed | - | this checkpoint |

## Facts found
- Pick paths: `lease_dispatch.py` reassign (`_try_reassign`), fresh resume, auto-dispatch; `completion.py` `_other`/`_start_next` hand-over. All now pass `Written-by`.
- `Written-by:` takes an agent id or owner string (`claude`, `codex:ai-watch`); `AgentRegistry.resolve` maps it, vendor comes from `config/ai_agents.json`.
- No `Written-by:` line means the old behaviour, so existing tasks are unchanged.

## Done
- Mock-data tests in `check_ai_failover`: Claude-written goes to gemini or codex; codex-written may go to Claude; all other vendors low -> no dispatch and the event.

## Next
1. After merge: whoever makes a reviewer task writes `Written-by: <author agent>`. Part `context` (minimal review brief) is next in PR #482's plan.

## Blocked
- Nothing. Not tried on the PC with real AI Watch and real quota.
