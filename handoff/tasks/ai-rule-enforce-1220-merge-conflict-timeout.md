# ai-rule-enforce-1220-merge-conflict-timeout

Owner:
Conversation:
Lease-until:
Status: doing
Queue: auto
Tier: normal
Updated: 2026-12-20 22:12 +0700
Branch: claude/ai-rule-enforce-1220-merge-conflict-timeout
Last commit: -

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

## Next
1. Track when an auto-merge PR is first observed conflicting with main. After one hour of ongoing conflict, remove its auto-merge label and post one explanatory comment. Preserve existing merge safeguards.
