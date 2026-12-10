# Stop chooser: pick what to stop, boards go safe

Owner: claude
Conversation: project thread "lab tests + Stop" (claude)
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: doing
Updated: 2026-12-10 22:31 +0700
Branch: claude/stop-chooser-1210
Last commit: this checkpoint
Plan: -

## Goal
User 2026-12-10 (translated): Stop must close every app and also put the boards in a safe state (nong lets its
servos go); warn first; a list to tick what stops, plus "stop everything"; the list follows what is connected.

## Doing now
PR open, auto-merge when GitHub checks are green.

## File status
Baseline: origin/main (after PR 389)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/stop_chooser.py`, `partner_stop.py`, `children.py`, `main.py`, `hub_api_support.py`, `hub_api_play.py` | list, partial stop, shared board stopper | done | check_stop_chooser + sabotage 2/2, check_hub_stop; fakes only | this checkpoint |
| `firmware/config/modules.json` | safeStop, stopSays per type | done | check_stop_chooser | this checkpoint |
| web parts, hub.html, help, 4 languages | Stop window | done | --changed QC | this checkpoint |
| `qc/checks/check_stop_chooser.py`, `check_hub_reach.py`, systems docs, changelog | checks and docs | done | --changed QC | this checkpoint |

## Facts found
- The header STOP button stays instant (safety, never asks). The window is on Settings > Stop MICE.
- No new firmware command: RELAX, STOP, MOVE STOP exist on old firmware too.

## Done
- Built and tested against fake boards.

## Next
1. With the real nong (next lab): tick it in the window, hold the arms, check the servos let go.

## Blocked
- Nothing. The robot is out of the lab.
