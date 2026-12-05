# Set up new dependencies after updating All-Jao and Reconize

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-05 12:34 +0700
Status: doing
Updated: 2026-12-05 11:49 +0700
Branch: codex/partner-update-1205
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Finish the Tools app updater for All-Jao and Reconize only.

## Doing now
Submit the scoped dependency setup change for GitHub Full QC. RL is last and is paused.

## File status
Baseline: 5e9d436e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/partners.json` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/CHANGELOG.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/changelog/entries/2026-12-05-partner-update-packages.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/experiments/experiment-records.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/systems.json` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/systems/agents.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/systems/build.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `docs/systems/hub-extensions.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `main_python/app_update.py` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `main_python/extensions.py` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `main_python/web/help.html` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `main_python/web/help/parts/hub.html` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `qc/checks/check_app_update.py` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `shared/web/lang/help/ja.json` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `shared/web/lang/help/th.json` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `shared/web/lang/help/zh.json` | App update and documentation | done | changed QC or manual diff | this checkpoint |
| `handoff/tasks/partner-update-1205.md` | App update and documentation | done | changed QC or manual diff | this checkpoint |

## Done
- Dependency-triggered setup and verified rollback through the existing Extensions update path.
- Windows changed QC 2135/0; sabotage 1/1; Help in four languages.

## Next
- Confirm GitHub Full QC and verify packaged Hub on the laptop. Live partner app update and the lifecycle of apps running during update are unverified.
