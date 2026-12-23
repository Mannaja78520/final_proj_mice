# Command room: one page for every app's state and what works together

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: 9a8d7012
Lease-until: 2026-12-24 01:33 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:48 +0700
Branch: claude/command-room-1223
Last commit: -
Plan: -

## Goal
One place that shows how every app and each thing in it is doing, and what works together
(user 2026-12-23, project chat: a "command room", in the Hub or separate).

## Requirements and decisions
- 2026-12-23, project thread, user accepted the proposal: (1) the page lives in the shared core,
  opens from the Hub, and in standalone mode shows when 2 or more apps run; (2) signed-in staff
  only; (3) view, open an app page, start a closed app; (4) this PC only first.
- 2026-12-23, user wants to look before it merges: draft PR, no auto-merge label.
- Open: nothing.

## Doing now
Draft PR #639 is open; waiting for the user to look.

## File status
Baseline: 4739ece4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/command_room.py` | reads every app for /api/room | done | check_command_room | this checkpoint |
| `main_python/hub_api_apps.py` | /api/room (sign-in), tile hidden when alone | done | check_command_room | this checkpoint |
| `main_python/alone.py` | room opens in a standalone window | done | check_alone_apps | this checkpoint |
| `apps/room/` | page, 4 languages, Help, Help pictures | done | browser at 390/1280 | this checkpoint |
| `apps/README.md` | room row | done | not run | this checkpoint |
| `config/room.json` | hidden apps and pairs | done | browser | this checkpoint |
| `config/liveness.json` | room has no liveness | done | QC changed | this checkpoint |
| `shared/web/lang/en.json`, `th.json`, `zh.json`, `ja.json` | tile name and text | done | check_language | this checkpoint |
| `qc/checks/check_command_room.py` | new check | done | 7 ok; QC --changed 3518 ok, 0 failed | this checkpoint |
| `docs/systems.json`, `docs/systems/hub-apps.md` | ownership | done | QC changed | this checkpoint |
| `docs/changelog/entries/2026-12-23-command-room.md`, `docs/CHANGELOG.md` | entry | done | QC changed | this checkpoint |

## Facts found
- config/room.json - which apps are hidden and which pairs are listed; add a pair there.

## Done
- First version of the page, tried in a browser with a test Hub and with example data. Draft PR #639.

## Next
1. User looks at the draft PR; then add the auto-merge label if they say so.

## Blocked
- nothing

## Status check
- 2026-12-24 00:26 +0700 (claude): 1. Step: final QC run on `claude/command-room-1223` was stopped with no result; the log ends mid-run, so QC is not confirmed green. Next: rerun QC, then commit, push, and open the draft PR. / 2. Blocker: none, but nothing is committed or pu
