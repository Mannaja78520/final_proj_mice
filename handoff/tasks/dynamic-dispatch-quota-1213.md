# Bound dispatch concurrency by quota

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:dispatch
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 09:13 +0700
Branch: codex/dynamic-dispatch-quota-1213
Last commit: -
Plan: -

## Goal
Reduce MICE-managed parallel work when provider quota is low; do not interpret a request to finish everything as permission to start everything simultaneously. Never start the stopped AI Watch.

## Doing now
Map launch paths and active-job counts; implement one configurable quota cap shared by managed dispatch paths with tests, preserving explicit overrides.

## File status
Baseline: 4e1a9a72; investigation only.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/dynamic-dispatch-quota-1213.md` | Task handoff | added | not run | uncommitted |
| `config/ai_agents.json` | Quota thresholds | pending | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Capacity enforcement | pending | not run | uncommitted |
| `tools/handoff.py` | Manual dispatch capacity | pending | not run | uncommitted |
| `qc/checks/check_auto_dispatch.py` | Quota capacity regression | pending | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Test evidence | pending | not run | uncommitted |

## Facts found
- `auto_dispatch` uses fixed `max_parallel`; send, failover, return, fresh resume and completion can launch separately. Live task leases and tracked process counts are available, but unrelated sessions are not fully observable.
- Quota unknown or stale must not result in unrestricted dispatch. Do not stop running sessions merely because capacity shrinks.
- User previously stopped AI Watch: do not claim via code path that starts it; use take and renew only.

## Done
- Created isolated worktree from origin/main and took task.

## Next
1. Decide shared cap and safe launch boundaries; add tests with fake quota and processes.

## Blocked
- None.
