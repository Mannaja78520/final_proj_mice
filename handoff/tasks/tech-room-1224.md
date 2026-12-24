# Technician page

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: 2bb8a2b8
Lease-until: 2026-12-24 15:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 14:57 +0700
Branch: claude/tech-room-1224
Last commit: -
Plan: -

## Goal
A separate page for the technician side; the command room is for the organizer (user 2026-12-24: "ฝั่ง technician ควรมีแยกอีกอันไหม").

## Requirements and decisions
- 2026-12-24, project thread: Claude proposed boards/robots and IPs, camera and port holders, latest errors, buttons to Lab Test and AI work. Coordinator said to build it; no user message was attached, so the PR stays a draft until the user looks.

## Doing now
Page apps/room/tech.html + main_python/tech_room.py; checked by qc/checks/check_command_room.py and web_look.
Files: apps/room/README.md, apps/room/help/en.html, apps/room/help/ja.html, apps/room/help/th.html, apps/room/help/zh.html, apps/room/index.html, apps/room/lang/en.json, apps/room/lang/ja.json, apps/room/lang/th.json, apps/room/lang/zh.json, apps/room/room.css, apps/room/tech.html, apps/room/tech.js, docs/CHANGELOG.md, docs/changelog/entries/2026-12-24-tech-room.md, docs/systems.json, docs/systems/hub-apps.md, docs/systems/hub-usb.md, handoff/tasks/tech-room-1224.md, main_python/hub_api_apps.py, main_python/tech_room.py, qc/checks/check_command_room.py, docs/changelog/looks/tech-room-1224.json

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 73527c9d (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/room/README.md` | technician page | done | see Done | this checkpoint |
| `apps/room/help/en.html` | technician page | done | see Done | this checkpoint |
| `apps/room/help/ja.html` | technician page | done | see Done | this checkpoint |
| `apps/room/help/th.html` | technician page | done | see Done | this checkpoint |
| `apps/room/help/zh.html` | technician page | done | see Done | this checkpoint |
| `apps/room/index.html` | technician page | done | see Done | this checkpoint |
| `apps/room/lang/en.json` | technician page | done | see Done | this checkpoint |
| `apps/room/lang/ja.json` | technician page | done | see Done | this checkpoint |
| `apps/room/lang/th.json` | technician page | done | see Done | this checkpoint |
| `apps/room/lang/zh.json` | technician page | done | see Done | this checkpoint |
| `apps/room/room.css` | technician page | done | see Done | this checkpoint |
| `apps/room/tech.html` | technician page | done | see Done | this checkpoint |
| `apps/room/tech.js` | technician page | done | see Done | this checkpoint |
| `docs/CHANGELOG.md` | technician page | done | see Done | this checkpoint |
| `docs/changelog/entries/2026-12-24-tech-room.md` | technician page | done | see Done | this checkpoint |
| `docs/systems.json` | technician page | done | see Done | this checkpoint |
| `docs/systems/hub-apps.md` | technician page | done | see Done | this checkpoint |
| `docs/systems/hub-usb.md` | technician page | done | see Done | this checkpoint |
| `handoff/tasks/tech-room-1224.md` | technician page | done | see Done | this checkpoint |
| `main_python/hub_api_apps.py` | technician page | done | see Done | this checkpoint |
| `main_python/tech_room.py` | technician page | done | see Done | this checkpoint |
| `qc/checks/check_command_room.py` | technician page | done | see Done | this checkpoint |
| `docs/changelog/looks/tech-room-1224.json` | technician page | done | see Done | this checkpoint |

## Facts found
- apps/room/ is the organizer command room; the technician page is a separate page beside it.

## Done
- Page, API and links built; browser click-through and worst-case data tried (changelog Web proof).

## Next
1. Draft PR; the user looks before any merge (no auto-merge label).

## Blocked
- User's look at the page. Real boards and cameras not tried.

## Status check
- 2026-12-24 15:19 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
