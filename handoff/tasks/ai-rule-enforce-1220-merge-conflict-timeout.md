# ai-rule-enforce-1220-merge-conflict-timeout

Owner:
Conversation: merge-conflict-timeout-1221
Lease-until:
Status: doing
Waiting-for:
Queue:
Tier: normal
Updated: 2026-12-21 13:38 +0700
Branch: claude/ai-rule-enforce-1220-merge-conflict-timeout
Last commit: 9185b076
Plan: -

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
PR #585 CI fix ready; monitor full QC and auto-merge. Parent tracks merge and conflict repair if needed.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/auto-merge.yml` | conflict tracking and timeout | modified | changed QC 415/0 | 2436ffb4 |
| `docs/CHANGELOG.md` | - | modified | changed QC 415/0 | 2436ffb4 |
| `docs/PLAN.html` | - | modified | changed QC 415/0 | 2436ffb4 |
| `docs/changelog/entries/2026-12-21-merge-conflict-timeout.md` | - | added | changed QC 415/0 | 2436ffb4 |
| `docs/plan_state.js` | - | modified | changed QC 415/0 | 2436ffb4 |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |
| `qc/checks/check_auto_merge_rules.py` | fake GitHub state and regression assertions | modified | changed QC 415/0 | 2436ffb4 |
| `qc/checks/check_auto_merge_sweep.py` | serialization assertion | modified | changed QC 415/0 | 2436ffb4 |

## Next
1. Confirm PR #585 merged through the parent integration task. Local changed QC green, GitHub full QC pending.

## Done
- Implemented single trusted bot tracker and serialized sweep/CI runs; label event resets timer, null/unknown skips, timeout rechecks live head/labels and preserves branch.
- Fake GitHub regression checks 121/0; changed QC 415/0 in 36.3s. First changed run 414/1 because new changelog entry was untracked; staged it and repeated successfully.

- Merged latest origin/main (088ef566), rebuilt changelog, and reran changed QC: 415 passed / 0 failed in 37.3s. No local full QC; GitHub will run it.

## Facts found
- Existing merge workflow checks label provenance/CI only after fresh PR fetch, making conflict detection possible before check gating. Existing workflow already uses PR comment API.
- Bot comment marker status is durable across timer runs; parent dispatcher can identify conflict from live GitHub and route repair respecting leases.

- 2026-12-21 03:05 GitHub full QC linux (8) failed 1963/1: inherited child task lacked Plan header. Added Plan: - and optional Waiting-for header; no code regression.
- Retest: changed QC 415/0 in 35.0s; check_handoff_first 249/0.

- 2026-12-21 13:37: integrated origin/main d59c108b, rebuilt conflicting generated CHANGELOG from both entry sets; changed QC 793/0 (71.6s). Next: GitHub full QC and auto-merge.
