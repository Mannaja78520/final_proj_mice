# Who was seen, at which camera, when: a folder log on this PC

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 10:12 +0700
Branch: claude/sighting-log
Last commit: 0387a6cc
Plan: -

## Goal
User (thread, 2026-12-25): "แล้วเซฟ log ไว้ไหมว่าใครเจอเมื่อไหร่ เอาเซฟไว้ด้วยในไฟล์ของ cctv/activity/camera/person(code_name หรือ ชื่อ)/time เผื่อเข้าไปดูว่าถูกคนไหมเซฟแยกไว้ให้ดูง่าย" and "เอาแบบสามารถอัพขึ้น drive ได้ด้วยได้ไหม ... ตั้งได้ว่าจะเอาเข้า local หรือ drive".

## Requirements and decisions
- 2026-12-25 user: one folder per camera and person, easy to check by eye.
- 2026-12-25 user: keeping pictures from cameras is ON (switch it on after deploy). No auto-delete until the user sets a date.
- 2026-12-25 user: setting for local only, or also a Google Drive folder. Decided: local always first; optional second folder; never delete local; never upload real faces while testing; no keys in git.

## Doing now
Commit, run `python qc/run_qc.py --changed --quiet`, independent review, push, PR with auto-merge. Files: apps/faces (sight_log.py, service.py, index.html, lang, help), main_python/hub_api_faces.py, hub_auth.py, qc/checks/check_faces_sight_log.py.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 837c9596

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.gitignore` | - | modified | not run | 0387a6cc |
| `apps/faces/friend_api.py` | - | modified | not run | 0387a6cc |
| `apps/faces/help/en.html` | - | modified | not run | uncommitted |
| `apps/faces/help/ja.html` | - | modified | not run | uncommitted |
| `apps/faces/help/th.html` | - | modified | not run | uncommitted |
| `apps/faces/help/zh.html` | - | modified | not run | uncommitted |
| `apps/faces/index.html` | - | modified | not run | uncommitted |
| `apps/faces/lang/en.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/th.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/faces/look.py` | - | modified | not run | 0387a6cc |
| `apps/faces/service.py` | - | modified | not run | uncommitted |
| `apps/faces/sight_log.py` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/HUB_API.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-25-sighting-log.md` | - | added | not run | uncommitted |
| `docs/changelog/looks/sighting-log.json` | - | added | not run | uncommitted |
| `docs/friend/reconize_help_package/help/en.html` | - | modified | not run | uncommitted |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | uncommitted |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | uncommitted |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | uncommitted |
| `docs/systems/app-faces.md` | - | modified | not run | 0387a6cc |
| `docs/systems/qc.md` | - | modified | not run | 0387a6cc |
| `main_python/api_index.json` | - | modified | not run | uncommitted |
| `main_python/hub_api_faces.py` | - | modified | not run | uncommitted |
| `main_python/hub_auth.py` | - | modified | not run | uncommitted |
| `qc/checks/check_faces_sight_log.py` | - | added | not run | uncommitted |
| `qc/checks/check_friend_api.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- apps/faces/sight_log.py - writes the log and the second copy; setting in .local/faces_log.json.

## Done
- Web pictures reviewed twice, remaining findings answered (docs/changelog/looks/sighting-log.json).

## Next
1. After merge: main checkout git pull, restart watcher port 8769, rebuild MiceHub.exe, turn keep-picture on per camera (/api/faces/keep).

## Blocked
- Google Drive for desktop is not installed on this PC; the user installs and signs in to use the second copy.
