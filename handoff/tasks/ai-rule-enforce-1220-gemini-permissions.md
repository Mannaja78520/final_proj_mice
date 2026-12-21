# ai-rule-enforce-1220-gemini-permissions

Owner: codex
Queue-reason: wake
Conversation: gemini-permissions-ci-repair
Lease-until: 2026-12-21 14:22 +0700
Status: doing
Queue:
Waiting-for:
Tier: simple
Updated: 2026-12-21 13:37 +0700
Branch: claude/ai-rule-enforce-1220-gemini-permissions
Last commit: 6e83c613
Plan: -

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
- Reopened on the user's restart: prior task status was done but PR #587 remains open and full QC failed on missing Plan field. Add missing metadata, merge latest main, regenerate changelog and run changed QC before re-enabling auto-merge.

## Done
- 2026-12-21 13:39: PR #587 prior Linux (8) failed 1963/1, sole failure missing Plan field. Restored metadata and merged main d59c108b; regenerated shared changelog. Changed QC 825 passed, 0 failed in 73.3s.
- Opened ready PR #587: https://github.com/Mannaja78520/final_proj_mice/pull/587
- Final changed QC at a8e1f2c2: 740 passed, 0 failed, 104.5s. Required PyInstaller clean build passed (38,657,927 bytes; SHA256 8ba6c8d62396ae89d230243671141b11d5bb28b7b3661ea2b103266faedf2e57). Artifact and log in `.local/gemini-permissions-build/`; tracked dist unchanged.
- Changed QC at 326e08df: 739 passed / 1 failed, 92.2s. Only stale generated subsystem headers; rebuilt both with `tools/systems.py build`.
- Main 088ef566 merged in b57b919f, preserving the newer QC status marker and new main plan row. Autostash c14cbc05 remains as backup.
- All six managed start/resume/dispatch routes now asserted; CLI docstring matches opt-in behavior. Mutation proof 1/1 caught and restored green.
- Focused QC on 8d3a44b5: 161 passed, 0 failed in 74.4s (ai_dispatch ai_completion ai_watch).
- Repaired stdin check: capture command count immediately before stdin invocation and require exactly one additional invocation plus normalized prompt. Verified in final 740/0 QC.
- Added opt-in wrapper flag mapped to agy `--dangerously-skip-permissions`; enabled it in managed agent and watcher dispatch. Explicit settings and hidden-window behavior remain in the existing flow.
- Added mock coverage for default-off, flag mapping, settings compatibility and watcher callers. Existing completion check covers permission denial.
- Added changelog.
- QC: broad changed run 727 passed / 2 failed; focused run before latest assertions 66/0; latest focused run 69 passed / 1 failed. Failure repeats at `stdin prompt mode reads and normalizes whitespace`: captured-command count assertion must tolerate added settings dispatch. Per stall rule, stopping after repeated same error.

## Blocked
- None. GitHub full QC/auto-merge remains the delivery gate.
- Generated QC status changes are local and excluded from the PR; internal CLI change has changelog and wrapper documentation.

## Facts found
- `tools/gemini_dispatch.py:9` documents least-permission behavior; existing dispatch currently reports denied headless permissions.
- `handoff/memory/gemini-skip-permissions.md:8` records user authorization for Gemini only.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 088ef566

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | enable managed dispatch | done | final QC 740/0 | b365d3d4 |
| `config/ai_watch.json` | enable watcher dispatch | done | final QC 740/0; main merged | b365d3d4 |
| `tools/gemini_dispatch.py` | opt-in agy permission flag and CLI documentation | done | final QC 740/0; mutation 1/1 | a4174e7a |
| `qc/checks/check_ai_dispatch.py` | mock flag/settings and per-call counts; agent dispatch | done | final QC 740/0 | a4174e7a |
| `qc/checks/check_ai_completion.py` | watcher start/resume checks | done | final QC 740/0 | a4174e7a |
| `docs/changelog/entries/2026-12-21-gemini-permissions.md` | changelog entry | done | final QC 740/0 | b365d3d4 |
| `docs/CHANGELOG.md` | generated changelog | done | final QC 740/0 | b57b919f |
| `docs/systems/ai-watch.md` | generated dependency map | done | final QC 740/0 | a8e1f2c2 |
| `docs/systems/hub-web.md` | generated dependency map | done | final QC 740/0 | a8e1f2c2 |
| `docs/experiments/experiment-records.md` | append verification evidence | done | raw QC and build results | this checkpoint |
| `handoff/tasks/ai-rule-enforce-1220.md` | inherited split parent task | inherited | unchanged by this session | aeab3db5 |
| `handoff/tasks/ai-rule-enforce-1220-gemini-permissions.md` | handoff and evidence | done | final diff reviewed | this checkpoint |
| `docs/PLAN.html` | generated QC marker only | local | excluded from PR | uncommitted |
| `docs/plan_state.js` | generated QC marker only | local | excluded from PR | uncommitted |

## Next
1. Commit the repaired merge, close task file in PR, enable auto-merge and monitor full QC.
