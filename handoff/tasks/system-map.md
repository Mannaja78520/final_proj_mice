# System map: what connects to what, impact of a change, why an app will not open

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2027-01-01 18:49 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 18:29 +0700
Branch: claude/system-map
Last commit: 5100100b
Plan: -

## Goal
User 2027-01-01 (project chat): a map of the system: which app links to which, by which API, what a change affects, why an app does not open; AI reads it before editing; a buyer can click through what the system does.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
tools/system_map.py + config/system_map.json generate apps/room/map.json from code and configs; apps/room/map.html shows it (buyer view, technician view); `tools/systems.py which` prints what a file affects; qc/checks/check_system_map.py fails when map.json is stale.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5100100b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/room/help/en.html` | - | modified | not run | uncommitted |
| `apps/room/help/ja.html` | - | modified | not run | uncommitted |
| `apps/room/help/th.html` | - | modified | not run | uncommitted |
| `apps/room/help/zh.html` | - | modified | not run | uncommitted |
| `apps/room/index.html` | - | modified | not run | uncommitted |
| `apps/room/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/room/lang/th.json` | - | modified | not run | uncommitted |
| `apps/room/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/room/map.html` | - | added | not run | uncommitted |
| `apps/room/map.js` | - | added | not run | uncommitted |
| `apps/room/map.json` | - | added | not run | uncommitted |
| `apps/room/room.css` | - | modified | not run | uncommitted |
| `config/system_map.json` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-01-system-map.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/app-gacha.md` | - | modified | not run | uncommitted |
| `docs/systems/bench.md` | - | modified | not run | uncommitted |
| `docs/systems/fw-core.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-apps.md` | - | modified | not run | uncommitted |
| `docs/systems/installer.md` | - | modified | not run | uncommitted |
| `qc/checks/check_system_map.py` | - | added | not run | uncommitted |
| `tools/system_map.py` | - | added | not run | uncommitted |
| `tools/systems.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- The map is generated: tools/system_map.py build -> apps/room/map.json; hand-written words only in config/system_map.json.
- Screenshots 2027-01-01 (QC hub, headless Edge): 1280 and 390 px, console errors 0, no sideways scroll.
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
