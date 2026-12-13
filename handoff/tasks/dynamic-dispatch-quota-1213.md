# Bound dispatch concurrency by quota

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Tier: hard
Queue-reason: Repeated fresh-resume QC failure; WIP local and uncommitted
Queue: auto
Conversation: auto-202612130643
Lease-until: 2026-12-13 14:37 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 13:52 +0700
Branch: codex/dynamic-dispatch-quota-1213
Last commit: 784ff058
Plan: A53-2

## Goal
Reduce MICE-managed parallel work when provider quota is low; do not interpret a request to finish everything as permission to start everything simultaneously. Never start the stopped AI Watch.

## Doing now
Run changed QC and targeted sabotage checks on the final policy. Verify the isolated MiceHub build, then open and follow the PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 901e8cf3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | Quota bands and estimated tier weights | modified | QC red | uncommitted |
| `docs/CHANGELOG.md` | Built changelog | modified | QC red | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-quota-aware-dispatch.md` | Changelog | added | QC red | uncommitted |
| `docs/experiments/experiment-records.md` | Prior QC failure evidence | modified | raw log in Facts found | 784ff058 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | Explicit high-quota fixture | modified | QC red | uncommitted |
| `qc/checks/check_auto_dispatch.py` | Fake quota and weighted examples | modified | QC red | uncommitted |
| `qc/checks/check_fresh_resume.py` | High-quota fixture | modified | repeated failure | 784ff058 |
| `tools/handoff.py` | Weighted capacity on send | modified | QC red | uncommitted |
| `tools/limitwatch/agents.py` | Weight and quota calculation | modified | QC red | ed0147cd |
| `tools/limitwatch/completion.py` | Weighted capacity on retry | modified | QC red | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Weighted capacity on dispatcher paths | modified | QC red | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/worktrees.py` | - | modified | not run | uncommitted |

QC generated other working-tree changes: apps/camera/index.html, apps/voice/index.html, apps/voice/index.legacy.html, main_python/web/help.html, main_python/web/hub.html, nong/main_python_set_nong/web/app.js, nong/main_python_set_nong/web/app.legacy.js, nong/main_python_set_nong/web/index.html. These are not owned and must not be staged or overwritten.

## Facts found
- Changed QC on b892eb34: 1191 assertions passed, one broken check in 94.9 s. `patch.dict(os.environ)` clears and restores the entire environment, dropping an inherited empty Git config value on Windows. Restore only MICE_NO_AUTO_WATCH.
- `Watcher._fire_due` still launches legacy handoff jobs in `state["jobs"]`; account for those workers in capacity and gate their admission using the latest board.
- Fresh-resume trace on bcd8430a: 29 pass / 1 fail. Missing Tier was charged weight 3 despite effective simple tier; with an existing simple lease Codex rejected 1 + 3 against budget 3. Raw `.local/quota-policy-evidence/fresh-resume-trace.log`.
- Changed QC: first run failed (summary unavailable); next 998/1 (unrelated watcher fixture failure); latest 1003/1. The `check_fresh_resume` assertion `codex must use codex_dispatch.py` failed twice (first and latest). Latest raw log `.local/quota-policy-evidence/changed-qc-red.log`. No root cause confirmed.
- `fresh_resume_board` selects another provider when current capacity is full. Fixture includes an active Codex task and a later Codex task. Inspect `qc/checks/check_fresh_resume.py` and actual choices before deciding whether expected routing or implementation is wrong; preserve conservative accounting and do not suppress the check.
- Weighted capacity uses estimated tier weights, not measured tokens. Unknown tier is highest weight; stale/unknown quota uses conservative budget. Existing running tasks must never be stopped just because capacity shrank.
- MICE-managed tracked processes and live leases are observable; external sessions may not be counted. Watcher and manual send share a local lock within one repository checkout family. Separate PCs/clones and external sessions are outside that lock. An explicit provider or tier still obeys quota bounds.
- AI Watch was explicitly stopped by user. `MICE_NO_AUTO_WATCH=1` suppresses `_maybe_start_watcher` for handoff commands; do not start watcher.

## Done
- Made the fake watcher-start check restore only its own environment key. Added quota admission and accounting for legacy handoff jobs.
- Added a shared local dispatch lock and accounted for launched manual jobs until adoption. Added fake checks for contention and effective request tier.
- Fixed effective launch-tier admission and verified the original Codex route. Scoped QC 235/2 in 42.9 s; both failures were fake watcher-start assertions masked by MICE_NO_AUTO_WATCH=1.
- Merged origin/main 901e8cf3 at bcd8430a, including the wait-for-worker-stop changes. Preserved both sets of experiment records and regenerated changelog.
- Built separate branch from fetched origin/main and pushed task-only checkpoint 88be79c8.
- Implemented initial weighted quota policy and simulated tests locally. Work is not ready for delivery.

## Next
1. Run changed QC on the pushed source. Rebuild MiceHub from its spec in an isolated output folder. Open the PR and wait for GitHub checks.

## Blocked
- Awaiting final verification. No real AI Watch was started by this task.
