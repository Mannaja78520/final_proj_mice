# ai-rule-enforce-1220-merge-conflict-timeout

Owner: codex
Conversation: merge-conflict-timeout-1221
Lease-until: 2026-12-21 03:42 +0700
Status: doing
Queue:
Tier: normal
Updated: 2026-12-21 02:57 +0700
Branch: claude/ai-rule-enforce-1220-merge-conflict-timeout
Last commit: 55196f5f

## Goal
Track when an auto-merge PR is first observed conflicting with main. After one hour of ongoing conflict, remove its auto-merge label and post one explanatory comment. Preserve existing merge safeguards.

Part of `ai-rule-enforce-1220`. Done when: Mock GitHub tests cover fresh conflicts, expired conflicts, resolved conflicts, unknown mergeability, repeated sweeps and normal merges. Scoped QC passes.

Only these files:
- `.github/workflows/auto-merge.yml`
- `qc/checks/check_auto_merge_rules.py`
- `qc/checks/check_auto_merge_sweep.py`
- `docs/changelog/entries/*-merge-conflict-timeout.md`
- `docs/CHANGELOG.md`
- `main_python/web/help/parts/qc.html`
- `main_python/web/help.html`
- `shared/web/lang/help/*.json`

## Requirements and decisions
- User 2026-12-20/21: track conflicts for one hour, remove auto-merge after unresolved conflict and leave one explanatory comment. Parent agent coordinates retry/ownership and integration; no arbitrary code checkout from privileged workflow.
- Use a trusted bot comment as durable tracking state, matching latest label event. Unknown mergeability cannot trigger removal. Re-read PR and label event immediately before removal. Keep existing QC, label provenance and SHA guards.

## Doing now
Integrate latest origin/main, regenerate changelog, rerun scoped QC, then open PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/auto-merge.yml` | conflict tracking and timeout | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-21-merge-conflict-timeout.md` | - | added | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |
| `qc/checks/check_auto_merge_rules.py` | fake GitHub state and regression assertions | modified | not run | uncommitted |
| `qc/checks/check_auto_merge_sweep.py` | serialization assertion | modified | not run | uncommitted |

## Next
1. Track when an auto-merge PR is first observed conflicting with main. After one hour of ongoing conflict, remove its auto-merge label and post one explanatory comment. Preserve existing merge safeguards.

## Done
- Implemented single trusted bot tracker and serialized sweep/CI runs; label event resets timer, null/unknown skips, timeout rechecks live head/labels and preserves branch.
- Fake GitHub regression checks 121/0; changed QC 415/0 in 36.3s. First changed run 414/1 because new changelog entry was untracked; staged it and repeated successfully.

## Facts found
- Existing merge workflow checks label provenance/CI only after fresh PR fetch, making conflict detection possible before check gating. Existing workflow already uses PR comment API.
- Bot comment marker status is durable across timer runs; parent dispatcher can identify conflict from live GitHub and route repair respecting leases.
