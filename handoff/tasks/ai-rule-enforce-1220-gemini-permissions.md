# ai-rule-enforce-1220-gemini-permissions

Owner: codex
Queue-reason: failover
Conversation: auto-202612201931
Lease-until: 2026-12-21 03:17 +0700
Status: doing
Queue: auto
Tier: simple
Updated: 2026-12-21 02:32 +0700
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

## Doing now
Reconcile task branch with fetched `origin/main`, then implement the dispatch flag and managed caller config in the scoped files. Verify mocked args, settings precedence, permission failure and run scoped QC.

## Facts found
- `tools/gemini_dispatch.py:9` documents least-permission behavior; existing dispatch currently reports denied headless permissions.
- `handoff/memory/gemini-skip-permissions.md:8` records user authorization for Gemini only.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/gemini_dispatch.py` | add authorized flag | pending | not run | - |
| `config/ai_agents.json` | enable managed callers | pending | not run | - |
| `config/ai_watch.json` | enable managed callers | pending | not run | - |
| `qc/checks/check_ai_dispatch.py` | mock flag/settings | pending | not run | - |
| `qc/checks/check_ai_completion.py` | permission failure regression | pending | not run | - |
| `docs/changelog/entries/*-gemini-permissions.md` | changelog entry | pending | not run | - |
| `docs/CHANGELOG.md` | generated changelog | pending | not run | - |
| `main_python/web/help/parts/qc.html` | Help update | pending | not run | - |
| `main_python/web/help.html` | generated Help | pending | not run | - |
| `shared/web/lang/help/*.json` | translated Help | pending | not run | - |

## Next
1. Add --skip-permissions to Gemini dispatch and enable it for authorized managed headless jobs. Preserve explicit settings support, existing guards and hidden-window execution.
