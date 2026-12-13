# Bound dispatch concurrency by quota

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Tier: hard
Queue-reason: Repeated fresh-resume QC failure; WIP local and uncommitted
Queue: auto
Conversation: auto-202612130643
Lease-until: 2026-12-13 14:28 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 13:43 +0700
Branch: codex/dynamic-dispatch-quota-1213
Last commit: 88be79c8
Plan: -

## Goal
Reduce MICE-managed parallel work when provider quota is low; do not interpret a request to finish everything as permission to start everything simultaneously. Never start the stopped AI Watch.

## Doing now
Stopped: changed QC failed the same fresh-resume assertion twice; do not push red or start AI Watch.

## File status
Baseline: 4e1a9a72; branch checkpoint 88be79c8. All listed WIP below is staged or modified locally and UNCOMMITTED; preserve it.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/dynamic-dispatch-quota-1213.md` | Task and blocker | modified | not run after edit | uncommitted |
| `config/ai_agents.json` | Quota bands and estimated tier weights | modified | QC red | uncommitted |
| `tools/limitwatch/agents.py` | Weight and quota calculation | modified | QC red | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Weighted capacity on dispatcher paths | modified | QC red | uncommitted |
| `tools/limitwatch/completion.py` | Weighted capacity on retry | modified | QC red | uncommitted |
| `tools/handoff.py` | Weighted capacity on send | modified | QC red | uncommitted |
| `qc/checks/check_auto_dispatch.py` | Fake quota and weighted examples | modified | QC red | uncommitted |
| `qc/checks/check_ai_failover.py` | Explicit high-quota fixture | modified | QC red | uncommitted |
| `qc/checks/check_fresh_resume.py` | High-quota fixture | modified | repeated failure | uncommitted |
| `docs/changelog/entries/2026-12-13-quota-aware-dispatch.md` | Changelog | added | QC red | uncommitted |
| `docs/CHANGELOG.md` | Built changelog | modified | QC red | uncommitted |
| `docs/experiments/experiment-records.md` | QC failure evidence | modified | not run after edit | uncommitted |

QC generated other working-tree changes: apps/camera/index.html, apps/voice/index.html, apps/voice/index.legacy.html, docs/PLAN.html, docs/plan_state.js, main_python/web/help.html, main_python/web/hub.html, nong/main_python_set_nong/web/app.js, nong/main_python_set_nong/web/app.legacy.js, nong/main_python_set_nong/web/index.html. These are not owned and must not be staged or overwritten.

## Facts found
- Changed QC: first run failed (summary unavailable); next 998/1 (unrelated watcher fixture failure); latest 1003/1. The `check_fresh_resume` assertion `codex must use codex_dispatch.py` failed twice (first and latest). Latest raw log `.local/quota-policy-evidence/changed-qc-red.log`. No root cause confirmed.
- `fresh_resume_board` selects another provider when current capacity is full. Fixture includes an active Codex task and a later Codex task. Inspect `qc/checks/check_fresh_resume.py` and actual choices before deciding whether expected routing or implementation is wrong; preserve conservative accounting and do not suppress the check.
- Weighted capacity uses estimated tier weights, not measured tokens. Unknown tier is highest weight; stale/unknown quota uses conservative budget. Existing running tasks must never be stopped just because capacity shrank.
- MICE-managed tracked processes and live leases are observable; external sessions may not be counted. Concurrent independent dispatchers do not yet share an atomic capacity reservation. Manual explicit increase has no implemented channel.
- AI Watch was explicitly stopped by user. `MICE_NO_AUTO_WATCH=1` suppresses `_maybe_start_watcher` for handoff commands; do not start watcher.

## Done
- Built separate branch from fetched origin/main and pushed task-only checkpoint 88be79c8.
- Implemented initial weighted quota policy and simulated tests locally. Work is not ready for delivery.

## Next
1. Resume with lease check; investigate repeated failed check without bypassing it. Reconcile atomic claim dependency and `origin/main`; retain staged WIP and unrelated generated edits.
2. Ensure concurrency across all launch paths, high/low/unknown quota and mixed tiers with fakes; account for race and explicit override limitation.
3. Run changed QC green, complete change log, rebuild exe if config requires, commit/push and open PR.

## Blocked
- QC RED: `check_fresh_resume` repeated failure. No code was pushed.
