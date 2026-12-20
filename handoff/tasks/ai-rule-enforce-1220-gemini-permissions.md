# ai-rule-enforce-1220-gemini-permissions

Owner: codex
Queue-reason: failover
Conversation: auto-202612201931
Lease-until: 2026-12-21 03:17 +0700
Status: doing
Queue: auto
Tier: simple
Updated: 2026-12-21 02:44 +0700
Branch: claude/ai-rule-enforce-1220-gemini-permissions
Last commit: f1c42ce5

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

## Done
- Added opt-in wrapper flag mapped to agy `--dangerously-skip-permissions`; enabled it in managed agent and watcher dispatch. Explicit settings and hidden-window behavior remain in the existing flow.
- Added mock coverage for default-off, flag mapping, settings compatibility and watcher callers. Existing completion check covers permission denial.
- Scoped QC first run: 727 passed, 2 failed (stale prompt-count assertion and missing changelog); fixed both causes. Focused rerun before latest assertions: 66 passed, 0 failed.

## Doing now
Add changelog and complete Help/locale decision; then run final scoped QC and checkpoint. `origin/main` has an unrelated newer watcher parse fix; reconcile it before push.


## Facts found
- `tools/gemini_dispatch.py:9` documents least-permission behavior; existing dispatch currently reports denied headless permissions.
- `handoff/memory/gemini-skip-permissions.md:8` records user authorization for Gemini only.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/gemini_dispatch.py` | add opt-in agy permission flag | done | focused QC pending latest edits | uncommitted |
| `config/ai_agents.json` | enable managed dispatch | done | QC pending | uncommitted |
| `config/ai_watch.json` | enable watcher dispatch | done | QC pending | uncommitted |
| `qc/checks/check_ai_dispatch.py` | mock flag/settings compatibility | done | QC pending latest edits | uncommitted |
| `qc/checks/check_ai_completion.py` | configured watcher bypass assertion | done | QC pending | uncommitted |
| `docs/changelog/entries/2026-12-21-gemini-permissions.md` | changelog entry | done | generated | uncommitted |
| `docs/CHANGELOG.md` | generated changelog | done | generated | uncommitted |
| `main_python/web/help/parts/qc.html` | Help update | pending | not run | - |
| `main_python/web/help.html` | generated Help | pending | not run | - |
| `shared/web/lang/help/*.json` | translated Help | pending | not run | - |

## Next
1. Add --skip-permissions to Gemini dispatch and enable it for authorized managed headless jobs. Preserve explicit settings support, existing guards and hidden-window execution.
