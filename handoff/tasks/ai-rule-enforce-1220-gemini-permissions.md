# ai-rule-enforce-1220-gemini-permissions

Owner: gemini
Queue-reason: ai_watch gave up after 3 round(s), 3 without progress
Conversation: auto-202612201930
Lease-until: 2026-12-21 03:15 +0700
Status: doing
Queue:
Tier: simple
Updated: 2026-12-21 02:30 +0700
Branch: claude/ai-rule-enforce-1220-gemini-permissions
Last commit: 4034622d

## Goal
Add --skip-permissions to Gemini dispatch and enable it for authorized managed headless jobs. Preserve explicit settings support, existing guards and hidden-window execution.

Part of `ai-rule-enforce-1220`. Done when: Mock dispatch tests confirm the correct agy argument, configured headless callers, settings compatibility and permission failure handling. Scoped QC passes.

Only these files:
- `tools/gemini_dispatch.py`
- `config/ai_agents.json`
- `config/ai_watch.json`
- `qc/checks/check_ai_dispatch.py`
- `qc/checks/check_ai_completion.py`
- `docs/changelog/entries/*-gemini-permissions.md`
- `docs/CHANGELOG.md`
- `main_python/web/help/parts/qc.html`
- `main_python/web/help.html`
- `shared/web/lang/help/*.json`

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |

## Next
1. Add --skip-permissions to Gemini dispatch and enable it for authorized managed headless jobs. Preserve explicit settings support, existing guards and hidden-window execution.
