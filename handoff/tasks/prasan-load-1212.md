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
Baseline: 07e66e97

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-load-1212.md` | Task handoff | modified | changed QC pending final | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Count live leases and favor least occupied eligible agent | modified | simulated QC 584/0; sabotage 2/2 caught | uncommitted |
| `qc/checks/check_ai_failover.py` | Live, expired and deduplicated leases | modified | simulated QC 584/0 | uncommitted |
| `qc/checks/check_auto_dispatch.py` | Dispatch with external active work | modified | simulated QC 584/0; sabotage 2/2 caught | uncommitted |
| `docs/changelog/entries/2026-12-12-balance-active-ai-work.md` | Change log | added | simulated QC 584/0 | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | simulated QC 584/0 | uncommitted |
| `docs/experiments/experiment-records.md` | Record results | modified | simulated QC 584/0 | uncommitted |

## Facts found
- tools/limitwatch/lease_dispatch.py:571 counts only live auto_jobs; auto_dispatch applies those counts against per-agent max_parallel at lines 612-625. Investigate external live leases and deduplication.

## Done
- MICE PR #450 and Prasan PR #5 merged; PR #432 delivered initial splitting and burn-rate handoff.
- Active leases and tracked processes now count once each; least occupied eligible agent wins with preference order as tie-breaker. Simulated QC 584/0 and sabotage 2/2 caught; live dispatch not tested.

## Next
1. Run final changed QC, commit and push, open PR and label auto-merge. Full QC runs on GitHub.

## Blocked
- Nothing for workload accounting. The separate prasan-full proposal changes safety guards and requires explicit guard-specific authorization.
