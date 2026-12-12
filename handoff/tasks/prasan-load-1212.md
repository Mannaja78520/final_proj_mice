# Balance AI workload including active tasks

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: 01a268a1-ac84-7a90-a42c-1003a45cc576
Lease-until: 2026-12-12 15:38 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 14:53 +0700
Branch: codex/prasan-load-1212
Last commit: -
Plan: -

## Goal
Balance AI work using both queued and already-running tasks; preserve live leases and avoid duplicate assignment.

## Doing now
Count independently leased live tasks alongside tracked jobs without double counting; test capacity and select the least occupied eligible agent.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 07e66e97

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-load-1212.md` | Task handoff | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Account for active leases and balance eligible agents | pending | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | Verify live lease, deduplication and dispatch selection | pending | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Record checks | pending | not run | uncommitted |

## Facts found
- tools/limitwatch/lease_dispatch.py:571 counts only live auto_jobs; auto_dispatch applies those counts against per-agent max_parallel at lines 612-625. Investigate external live leases and deduplication.

## Done
- MICE PR #450 and Prasan PR #5 merged; PR #432 delivered initial splitting and burn-rate handoff.

## Next
1. Check task discovery and test coverage; count independent live leases without counting a tracked task twice.

## Blocked
- Nothing for workload accounting. The separate prasan-full proposal changes safety guards and requires explicit guard-specific authorization.
