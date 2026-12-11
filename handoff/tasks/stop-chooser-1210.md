# Stop chooser: pick what to stop, boards go safe

Owner:
Conversation: stop-chooser-1210
Lease-until:
Status: doing
Updated: 2026-12-11 03:35 +0700
Branch: claude/stop-chooser-1210
Last commit: 93cdc0b7
Plan: -

## Goal
User 2026-12-10 (translated): Stop must close every app and also put the boards in a safe state (nong lets its
servos go); warn first; a list to tick what stops, plus "stop everything"; the list follows what is connected.

## Doing now
Merged origin/main, fixed check_hub_lifecycle.py, running --changed QC and pushing PR 401.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4548dc25

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 9ea86324 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-10-stop-chooser.md` | - | added | not run | 9ea86324 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | 9ea86324 |
| `docs/systems/agents.md` | - | modified | not run | 9ea86324 |
| `docs/systems/hub-modules.md` | - | modified | not run | f55ead9b |
| `docs/systems/hub-themes.md` | - | modified | not run | 9ea86324 |
| `docs/systems/hub.md` | - | modified | not run | 9ea86324 |
| `docs/systems/qc.md` | - | modified | not run | 9ea86324 |
| `firmware/config/modules.json` | safeStop, stopSays per type | modified | check_stop_chooser | 9ea86324 |
| `main_python/children.py` | - | modified | not run | 9ea86324 |
| `main_python/hub_api_play.py` | - | modified | not run | 9ea86324 |
| `main_python/hub_api_support.py` | - | modified | not run | 9ea86324 |
| `main_python/main.py` | - | modified | not run | 9ea86324 |
| `main_python/partner_stop.py` | - | modified | not run | 9ea86324 |
| `main_python/stop_chooser.py` | - | added | not run | 9ea86324 |
| `main_python/web/help.html` | - | modified | not run | uncommitted |
| `main_python/web/help/parts/install.html` | - | modified | not run | 9ea86324 |
| `main_python/web/home/parts/dialogs.html` | - | modified | not run | 9ea86324 |
| `main_python/web/home/parts/hub_upkeep.js` | - | modified | not run | 9ea86324 |
| `main_python/web/home/parts/settings.html` | - | modified | not run | 9ea86324 |
| `main_python/web/home/style.css` | - | modified | not run | 9ea86324 |
| `main_python/web/hub.html` | - | modified | not run | 9ea86324 |
| `qc/checks/check_hub_lifecycle.py` | - | modified | not run | uncommitted |
| `qc/checks/check_hub_reach.py` | - | modified | not run | 9ea86324 |
| `qc/checks/check_stop_chooser.py` | - | added | not run | a53118a6 |
| `shared/web/lang/help/ja.json` | - | modified | not run | 9ea86324 |
| `shared/web/lang/help/th.json` | - | modified | not run | 9ea86324 |
| `shared/web/lang/help/zh.json` | - | modified | not run | 9ea86324 |
| `shared/web/lang/ja.json` | - | modified | not run | a53118a6 |
| `shared/web/lang/th.json` | - | modified | not run | a53118a6 |
| `shared/web/lang/zh.json` | - | modified | not run | a53118a6 |

## Facts found
- The header STOP button stays instant (safety, never asks). The window is on Settings > Stop MICE.
- No new firmware command: RELAX, STOP, MOVE STOP exist on old firmware too.
- PR 401 linux (8) failed because check_hub_lifecycle.py expected onclick="lifeAsk('stop')" on #stopMiceBtn, which stop-chooser-1210 changed to onclick="openStop()".

## Done
- Built and tested against fake boards.
- Merged origin/main into claude/stop-chooser-1210, rebuilt docs/systems/, and updated check_hub_lifecycle.py.

## Next
1. With the real nong (next lab): tick it in the window, hold the arms, check the servos let go.

## Blocked
- Nothing. The robot is out of the lab.
