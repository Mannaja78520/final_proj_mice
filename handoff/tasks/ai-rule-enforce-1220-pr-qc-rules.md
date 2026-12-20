# ai-rule-enforce-1220-pr-qc-rules

Owner: codex
Conversation: pr-qc-rules-20261221
Lease-until: 2026-12-21 03:39 +0700
Status: doing
Queue:
Tier: normal
Updated: 2026-12-21 02:54 +0700
Branch: claude/ai-rule-enforce-1220-pr-qc-rules
Last commit: -

## Goal
Implement check_ui_needs_lang and check_one_app_per_pr. Enforce language or Help updates for UI changes and require a batch label or valid parent task for multi-app PRs. Integrate both checks into scoped QC and CI.

Part of `ai-rule-enforce-1220`. Done when: Both checks pass positive and negative fixtures, handle PR labels and parent tasks correctly, and pass scoped QC.

Only these files:
- `qc/checks/check_ui_needs_lang.py`
- `qc/checks/check_one_app_per_pr.py`
- `qc/data/scope.json`
- `.github/workflows/ci.yml`
- `.github/workflows/full-qc.yml`
- `docs/systems.json`
- `docs/systems/qc.md`
- `docs/changelog/entries/*-pr-qc-rules.md`
- `docs/CHANGELOG.md`
- `main_python/web/help/parts/qc.html`
- `main_python/web/help.html`
- `shared/web/lang/help/*.json`

## Next
1. Implement check_ui_needs_lang and check_one_app_per_pr. Enforce language or Help updates for UI changes and require a batch label or valid parent task for multi-app PRs. Integrate both checks into scoped QC and CI.
