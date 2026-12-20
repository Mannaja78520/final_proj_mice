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

## Requirements and decisions
2026-12-21 user approved all 103 decisions: UI checks apply to visible behavior/workflow/labels, not arbitrary JS edits; four-language parity; tightly coupled cross-app PRs allowed with explicit justification and batch label or parent task. Internal checks are not UI changes. Use existing branch and checks only.

## Doing now
Implement conservative diff-based user-facing change detection, PR scope guard, fixture tests, changed QC and CI integration.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| qc/checks/check_ui_needs_lang.py | visible changes and 4-locale checks | pending | not run | uncommitted |
| qc/checks/check_one_app_per_pr.py | multi-app exception checks | pending | not run | uncommitted |
| qc/data/scope.json | always run branch guard | pending | not run | uncommitted |
| .github/workflows/ci.yml | quick gate | pending | not run | uncommitted |
