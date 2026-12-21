# ai-rule-enforce-1220-pr-qc-rules

Owner: codex
Conversation: pr-qc-rules-20261221-fix
Lease-until: 2026-12-21 14:22 +0700
Status: doing
Queue:
Tier: normal
Updated: 2026-12-21 13:37 +0700
Branch: claude/ai-rule-enforce-1220-pr-qc-rules
Last commit: 9a54cf30

Plan: -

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
Commit and open the labeled PR following green scoped QC. Parent monitors merge and integration.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 088ef566

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/ci.yml` | quick gate | modified | changed QC 413/0 | f53ea3cd |
| `docs/CHANGELOG.md` | generated changelog | modified | changed QC 413/0 | f53ea3cd |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-21-pr-qc-rules.md` | change log | added | changed QC 413/0 | f53ea3cd |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems/app-faces.md` | generated check references | modified | changed QC 413/0 | f53ea3cd |
| `docs/systems/app-voice.md` | generated check references | modified | changed QC 413/0 | f53ea3cd |
| `docs/systems/motion-smooth.md` | generated check references | modified | changed QC 413/0 | f53ea3cd |
| `docs/systems/qc.md` | generated map | modified | changed QC 413/0 | f53ea3cd |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |
| `qc/checks/check_one_app_per_pr.py` | multi-app exception checks | added | changed QC 413/0 | f53ea3cd |
| `qc/checks/check_ui_needs_lang.py` | visible changes and 4-locale checks | added | changed QC 413/0 | f53ea3cd |
| `qc/data/scope.json` | always run branch guard | modified | changed QC 413/0 | f53ea3cd |

## Done
Focused fixture run 15 checks passed; changed QC 413 passed, 0 failed (95.8s). New checks recognized by quick CI and full QC's discovery, and always run in scoped branch QC.

## Facts found
The gate compares committed branch changes and avoids generated working-copy churn, as the existing web-skills check does. Visible markup/control/text and JS DOM/action diffs are detected; internal JS and explicitly reasoned unchanged UI are exempt. Locale checks require all 4 files in a relevant language or Help directory. Scope guard requires a nonempty substantive reason and batch label or parent task existence. These are conservative indicators and cannot prove semantic translation correctness.

## Blocked
None.
