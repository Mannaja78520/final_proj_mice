# Games and photobooths pick a place: hub asks who is there

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude-opus
Kind: project
Conversation: face-zones-thread
Lease-until: 2026-12-25 01:18 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 00:33 +0700
Branch: claude/face-zones
Last commit: a60fbf1c
Plan: -

## Goal
One camera and place can serve Photobooth and games together; each app also works alone; each app only picks its place; place setup lives in Face_Regonize.

## Requirements and decisions
- 2026-12-24, user (project thread): pair only, apps must work apart too; setup in the face app, not the camera app; views stay separated by place.
- 2026-12-24, coordinator: cameras of the Hub camera app log into the same places (done on the face app side); do not rebuild the camera app's people count (another thread).
- 2026-12-24, user: continue until finished.

## Doing now
A place is asked for by name; only the face app knows which camera is where. Face app side is ChocolateOwO/Face_Regonize PR 7; nothing is asked until their /openapi.json lists the route.
- config/partners.json: the two new routes (zonePresent, zoneNames). Checked by check_faces_codename.
- apps/faces/friend_api.py, apps/faces/service.py: `zone=` on `/present` (no fallback to another place) and `GET /zones`. Checked by check_faces_codename and a simulated end-to-end run.
- main_python/hub_api_faces.py: `GET /api/faces/zones` passes to the watcher. Same end-to-end run.
- qc/lib/fake_friend.py, qc/checks/check_faces_codename.py: place cases.
- apps/faces/help/{en,th,ja,zh}.html and the same four under docs/friend/reconize_help_package/help/: one paragraph. Checked by app_help and real pictures.
- docs/changelog/entries/2026-12-24-face-zones.md, docs/CHANGELOG.md: change log.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a60fbf1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/friend_api.py` | ask who is at a place | modified | check_faces_codename, simulated end to end | uncommitted |
| `apps/faces/help/en.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `apps/faces/help/ja.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `apps/faces/help/th.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `apps/faces/help/zh.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `apps/faces/service.py` | ask who is at a place | modified | check_faces_codename, simulated end to end | uncommitted |
| `config/partners.json` | ask who is at a place | modified | check_faces_codename, simulated end to end | uncommitted |
| `docs/CHANGELOG.md` | change log entry | modified | changed QC | uncommitted |
| `docs/changelog/entries/2026-12-24-face-zones.md` | change log entry | added | changed QC | uncommitted |
| `docs/friend/reconize_help_package/help/en.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `docs/friend/reconize_help_package/help/ja.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `docs/friend/reconize_help_package/help/th.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `docs/friend/reconize_help_package/help/zh.html` | place note in Help | modified | app_help quick QC pass | uncommitted |
| `main_python/hub_api_faces.py` | GET /api/faces/zones | modified | simulated end to end | uncommitted |
| `qc/checks/check_faces_codename.py` | place cases in fake friend and check | modified | check_faces_codename pass | uncommitted |
| `qc/lib/fake_friend.py` | place cases in fake friend and check | modified | check_faces_codename pass | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- apps/faces/service.py State.place - a place answer carries "from": "zone"; a client that asked for a place must reject a reply without it.
- main_python/hub_api_faces.py - /api/faces/present passes the query to the watcher; /api/faces/zones reaches watcher /zones.

## Done
- Place lookup in watcher and hub; fake friend and check_faces_codename cover it.
- Simulated end to end (2026-12-24, stored pictures, real face server, watcher and hub routes, booth service and game client): both apps on one place at once and each alone give the same person; another place, no place and unknown place give nobody; two places give two different people; one person on two cameras of one place counts once. No real camera, no browser click-through of the two real apps.

## Next
1. Follow the mice PR to merge. Friend PRs wait for their owners: ChocolateOwO/Face_Regonize PR 7 (draft), Kittifirst/Photobooth-APOE and Kittifirst/APOE branches claude/face-zone.

## Blocked
- Real-camera test: needs the FHD camera plugged in and a person in front of it.
