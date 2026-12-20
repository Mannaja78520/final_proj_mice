# ai-rule-enforce-1220-gemini-permissions

Owner: codex
Queue-reason: failover
Conversation: auto-202612201946
Lease-until: 2026-12-21 03:33 +0700
Status: doing
Queue: auto
Tier: simple
Updated: 2026-12-21 02:48 +0700
Branch: claude/ai-rule-enforce-1220-gemini-permissions
Last commit: 9c345075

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

## Requirements and decisions
- 2026-12-21, task goal/user-authorized existing task: enable `--skip-permissions` for managed headless Gemini jobs; preserve explicit settings, guards and hidden-window execution.
- 2026-12-21, `handoff/memory/gemini-skip-permissions.md`: user authorized `agy --dangerously-skip-permissions` on every Gemini task. Preserve scope to Gemini.
- Open questions: none.

## Doing now
- Cover every managed dispatch/start/resume config entry, clarify CLI docs, and run mutation proof. Integrate main once generated QC changes are reconciled.

## Done
- Focused QC on 8d3a44b5: 161 passed, 0 failed in 74.4s (ai_dispatch ai_completion ai_watch).
- Repaired stdin check: capture command count immediately before stdin invocation and require exactly one additional invocation plus normalized prompt. Verification pending.
- Added opt-in wrapper flag mapped to agy `--dangerously-skip-permissions`; enabled it in managed agent and watcher dispatch. Explicit settings and hidden-window behavior remain in the existing flow.
- Added mock coverage for default-off, flag mapping, settings compatibility and watcher callers. Existing completion check covers permission denial.
- Added changelog.
- QC: broad changed run 727 passed / 2 failed; focused run before latest assertions 66/0; latest focused run 69 passed / 1 failed. Failure repeats at `stdin prompt mode reads and normalizes whitespace`: captured-command count assertion must tolerate added settings dispatch. Per stall rule, stopping after repeated same error.

## Blocked
- Resolved repeated count assertion; focused QC green.
- Fetched `origin/main` has a newer watcher parse fix not yet integrated.
- Help and locale files were not changed; assess whether operational flag merits user-facing Help text.
- Unrelated shared-worktree edits appeared in app/web/generated files; not staged or committed.



## Facts found
- `tools/gemini_dispatch.py:9` documents least-permission behavior; existing dispatch currently reports denied headless permissions.
- `handoff/memory/gemini-skip-permissions.md:8` records user authorization for Gemini only.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | enable managed dispatch | modified | QC pending final | b365d3d4 |
| `config/ai_watch.json` | enable watcher dispatch | modified | QC pending final; newer main not integrated | b365d3d4 |
| `docs/CHANGELOG.md` | generated changelog | modified | generated | b365d3d4 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-21-gemini-permissions.md` | changelog entry | added | generated | b365d3d4 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `handoff/tasks/ai-rule-enforce-1220.md` | - | added | not run | aeab3db5 |
| `qc/checks/check_ai_completion.py` | configured watcher bypass assertion | modified | QC 69 passed | b365d3d4 |
| `qc/checks/check_ai_dispatch.py` | mock flag/settings compatibility | modified | failing repeated count assertion | b365d3d4 |
| `tools/gemini_dispatch.py` | add opt-in agy permission flag | modified | focused QC 69/1; blocked assertion | b365d3d4 |

## Next
1. Verify corrected assertion after active QC finishes.
2. Integrate fetched `origin/main` safely, rerun focused QC, then decide Help/locale scope and finish remaining verification.
