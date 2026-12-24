# Camera page shows registered and unknown faces

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:57 +0700
Branch: claude/cam-people
Last commit: 647c5849
Plan: -

## Goal
The camera page shows, per camera, how many registered and unregistered people are there now, with names or codenames ("ทำได้ไหมเอาดึงมาด้วย แล้วก็โค้ดเนมอะไรชื่ออะไร", user 2026-12-24).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Deliver by PR. Files: main_python/hub_api_faces.py, main_python/hub_api_cameras.py, apps/camera/app.js, apps/camera/style.css, apps/camera/index.html, apps/camera/lang/th.json, apps/camera/lang/ja.json, apps/camera/lang/zh.json, apps/camera/help/en.html, apps/camera/help/th.html, apps/camera/help/ja.html, apps/camera/help/zh.html, qc/checks/check_camera_people.py, docs/systems/ (rebuilt), docs/experiments/experiment-records.md, docs/CHANGELOG.md.
How it is checked: qc/checks/check_camera_people.py, qc --changed, pictures in docs/changelog/looks/cam-people.json.
Approach: the hub asks the face app's own /present for that camera; names only for logged-in staff.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `/api/faces/present` (main_python/hub_api_faces.py) proxies the face watcher `/present` and shows no login check there; names must be filtered on the server for people who are not logged in.
- apps/faces/service.py `present()` returns facesNow, unknownNow, people (who, callAs); `?codename=1` adds visitors with codename.
- `/api/room` (main_python/hub_api_apps.py) is the login rule to copy: self.logged_in().
- Camera page card and face switch: apps/camera/index.html around the "Recognise faces with this camera" checkbox. Map camera dev id to the watcher camera name before asking.

## Done
- Code, Help, four languages, check and pictures done on claude/cam-people (2026-12-24/25). Not yet seen with the real face app and a real person.

## Next
1. Add a hub answer for one camera: counts for everyone, names and codenames only when logged in (same source as Command room, no scanning of its own).
2. Show it on the camera card; facereg off leaves the picture as it is. Four languages, Help, change log, QC, PR.

## Blocked
- Nothing.

## Requirements and decisions
- 2026-12-24, user (project thread): the camera view shows registered and not registered people for that camera, with names or codenames, pulled from face recognition. The user agreed it does no scanning of its own and the picture still shows when face recognition is off.
- 2026-12-24, coordinator: names and codenames for logged-in staff only.
