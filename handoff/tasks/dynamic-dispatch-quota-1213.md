# Bound dispatch concurrency by quota

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Tier: hard
Queue-reason: Repeated fresh-resume QC failure; WIP local and uncommitted
Queue: auto
Conversation: auto-202612130643
Lease-until: 2026-12-13 14:32 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 13:47 +0700
Branch: codex/dynamic-dispatch-quota-1213
Last commit: bcd8430a
Plan: -

## Goal
Reduce MICE-managed parallel work when provider quota is low; do not interpret a request to finish everything as permission to start everything simultaneously. Never start the stopped AI Watch.

## Doing now
Serialize local watcher and manual admission, count inbox jobs until adoption, and make the fake watcher-start check independent of the stopped-watcher environment.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 901e8cf3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | Quota bands and estimated tier weights | modified | QC red | ed0147cd |
| `docs/CHANGELOG.md` | Built changelog | modified | QC red | ed0147cd |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-quota-aware-dispatch.md` | Changelog | added | QC red | ed0147cd |
| `docs/experiments/experiment-records.md` | Prior QC failure evidence | modified | raw log in Facts found | 8b6e57e1 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | Explicit high-quota fixture | modified | QC red | ed0147cd |
| `qc/checks/check_auto_dispatch.py` | Fake quota and weighted examples | modified | QC red | ed0147cd |
| `qc/checks/check_fresh_resume.py` | High-quota fixture | modified | repeated failure | ed0147cd |
| `tools/handoff.py` | Weighted capacity on send | modified | QC red | ed0147cd |
| `tools/limitwatch/agents.py` | Weight and quota calculation | modified | QC red | ed0147cd |
| `tools/limitwatch/completion.py` | Weighted capacity on retry | modified | QC red | ed0147cd |
| `tools/limitwatch/lease_dispatch.py` | Weighted capacity on dispatcher paths | modified | QC red | ed0147cd |

QC generated other working-tree changes: apps/camera/index.html, apps/voice/index.html, apps/voice/index.legacy.html, docs/PLAN.html, docs/plan_state.js, main_python/web/help.html, main_python/web/hub.html, nong/main_python_set_nong/web/app.js, nong/main_python_set_nong/web/app.legacy.js, nong/main_python_set_nong/web/index.html. These are not owned and must not be staged or overwritten.

## Facts found
- Fresh-resume trace on bcd8430a: 29 pass / 1 fail. Missing Tier was charged weight 3 despite effective simple tier; with an existing simple lease Codex rejected 1 + 3 against budget 3. Raw `.local/quota-policy-evidence/fresh-resume-trace.log`.
- Changed QC: first run failed (summary unavailable); next 998/1 (unrelated watcher fixture failure); latest 1003/1. The `check_fresh_resume` assertion `codex must use codex_dispatch.py` failed twice (first and latest). Latest raw log `.local/quota-policy-evidence/changed-qc-red.log`. No root cause confirmed.
- `fresh_resume_board` selects another provider when current capacity is full. Fixture includes an active Codex task and a later Codex task. Inspect `qc/checks/check_fresh_resume.py` and actual choices before deciding whether expected routing or implementation is wrong; preserve conservative accounting and do not suppress the check.
- Weighted capacity uses estimated tier weights, not measured tokens. Unknown tier is highest weight; stale/unknown quota uses conservative budget. Existing running tasks must never be stopped just because capacity shrank.
- MICE-managed tracked processes and live leases are observable; external sessions may not be counted. Concurrent independent dispatchers do not yet share an atomic capacity reservation. Manual explicit increase has no implemented channel.
- AI Watch was explicitly stopped by user. `MICE_NO_AUTO_WATCH=1` suppresses `_maybe_start_watcher` for handoff commands; do not start watcher.

## Done
- Fixed effective launch-tier admission and verified the original Codex route. Scoped QC 235/2 in 42.9 s; both failures were fake watcher-start assertions masked by MICE_NO_AUTO_WATCH=1.
- Merged origin/main 901e8cf3 at bcd8430a, including the wait-for-worker-stop changes. Preserved both sets of experiment records and regenerated changelog.
- Built separate branch from fetched origin/main and pushed task-only checkpoint 88be79c8.
- Implemented initial weighted quota policy and simulated tests locally. Work is not ready for delivery.

## Next
1. Use the effective tier for launch admission and legacy leases. Count pending manual launches before watcher adoption; assess cross-process coordination.
2. Ensure concurrency across all launch paths, high/low/unknown quota and mixed tiers with fakes; account for race and explicit override limitation.
3. Run changed QC green, complete change log, rebuild exe if config requires, commit/push and open PR.

## Blocked
- Scoped QC red only on two fake watcher-start checks. Keep real watcher off.
