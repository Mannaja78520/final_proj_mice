# Command room: one page for every app's state and what works together

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation: 9a8d7012
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-24 06:41 +0700
Branch: claude/command-room-1223
Last commit: a3999ed4
Plan: -

## Goal
One place that shows how every app and each thing in it is doing, and what works together
(user 2026-12-23, project chat: a "command room", in the Hub or separate).

## Requirements and decisions
- 2026-12-23, project thread, user accepted the proposal: (1) the page lives in the shared core,
  opens from the Hub, and in standalone mode shows when 2 or more apps run; (2) signed-in staff
  only; (3) view, open an app page, start a closed app; (4) this PC only first.
- 2026-12-23, user wants to look before it merges: draft PR, no auto-merge label.
- 2026-12-23, user, project thread (after looking): also show what is happening now: what is being done, what is answered, to whom, who is at which device.
- 2026-12-24, user via coordinator: finish all pending work and watch it until done. Read by claude as: round one is accepted, so mark PR 639 ready with auto-merge once checks are green.
- Open: cameras, shows and prizes were not tried on real hardware.

## Doing now
Right now section and web_look fix done; QC, push, then merge PR #639.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f34c2d23

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/README.md` | room row | modified | not run | 480e07a3 |
| `apps/room/README.md` | - | added | not run | 480e07a3 |
| `apps/room/app.json` | - | added | not run | 480e07a3 |
| `apps/room/help/en.html` | - | added | not run | 1dc860cc |
| `apps/room/help/help.json` | - | added | not run | 480e07a3 |
| `apps/room/help/img/en-dark-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/en-light-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/ja-dark-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/ja-light-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/th-dark-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/th-light-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/zh-dark-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/img/zh-light-room-list.webp` | - | added | not run | uncommitted |
| `apps/room/help/ja.html` | - | added | not run | uncommitted |
| `apps/room/help/shots.json` | - | added | not run | uncommitted |
| `apps/room/help/th.html` | - | added | not run | uncommitted |
| `apps/room/help/zh.html` | - | added | not run | uncommitted |
| `apps/room/index.html` | - | added | not run | uncommitted |
| `apps/room/lang/en.json` | - | added | not run | 1dc860cc |
| `apps/room/lang/ja.json` | - | added | not run | 1dc860cc |
| `apps/room/lang/th.json` | - | added | not run | 1dc860cc |
| `apps/room/lang/zh.json` | - | added | not run | 1dc860cc |
| `apps/room/room.js` | - | added | not run | uncommitted |
| `config/liveness.json` | room has no liveness | modified | QC changed | 480e07a3 |
| `config/room.json` | hidden apps and pairs | added | browser | 480e07a3 |
| `docs/CHANGELOG.md` | - | modified | not run | 480e07a3 |
| `docs/HUB_API.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-23-command-room.md` | - | added | not run | 480e07a3 |
| `docs/changelog/looks/command-room-1223.json` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | 480e07a3 |
| `docs/systems/hub-apps.md` | - | modified | not run | 480e07a3 |
| `main_python/alone.py` | room opens in a standalone window | modified | check_alone_apps | 480e07a3 |
| `main_python/api_index.json` | - | modified | not run | uncommitted |
| `main_python/command_room.py` | reads every app for /api/room | added | check_command_room | uncommitted |
| `main_python/hub_api_apps.py` | /api/room (sign-in), tile hidden when alone | modified | check_command_room | uncommitted |
| `main_python/main.py` | - | modified | not run | 1dc860cc |
| `qc/checks/check_command_room.py` | new check | added | 7 ok; QC --changed 3518 ok, 0 failed | uncommitted |
| `shared/web/lang/en.json` | - | modified | not run | 480e07a3 |
| `shared/web/lang/ja.json` | - | modified | not run | 480e07a3 |
| `shared/web/lang/th.json` | - | modified | not run | 480e07a3 |
| `shared/web/lang/zh.json` | - | modified | not run | 480e07a3 |
| `tools/web_look.py` | - | modified | not run | uncommitted |

## Facts found
- config/room.json - which apps are hidden and which pairs are listed; add a pair there.

## Done
- First version of the page, tried in a browser with a test Hub and with example data. Draft PR #639.

## Next
1. QC --changed green, push, mark PR #639 ready, add auto-merge, follow to merged.

## Blocked
- nothing

## Status check
- 2026-12-24 06:34 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 05:46 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 05:30 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 05:12 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 04:57 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 01:24 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 01:08 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-24 00:26 +0700 (claude): 1. Step: final QC run on `claude/command-room-1223` was stopped with no result; the log ends mid-run, so QC is not confirmed green. Next: rerun QC, then commit, push, and open the draft PR. / 2. Blocker: none, but nothing is committed or pu
