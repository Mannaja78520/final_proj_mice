# Who is playing picker for booth and games

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2026-12-25 07:56 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 07:11 +0700
Branch: claude/pick-player
Last commit: 43744724
Plan: -

## Goal
While playing, show the faces on screen and let the player pick who is playing; the admin can switch this on and off.

## Requirements and decisions
- 2026-12-25 thread: the admin switches it on or off; test everything and finish.
- 2026-12-25 thread (design): closest face pre-selected; several can be picked; a "not me / skip" button; no tap before the admin's wait time = pre-selected, marked as a guess; codenames only; no extra pictures stored; if the face app does not answer, the game and booth start as usual.
- The switch and wait time are per place in the face app. No Hub pass-through (the Hub is reachable on the LAN and these are face pictures).

## Doing now
Watcher routes and game/booth screens done. Now the camera keep switch (user asleep; coordinator decision 2026-12-25: off by default):
- `apps/faces/friend_api.py`, `apps/faces/look.py`: send keep=false unless the camera is switched on; checked by `qc/checks/check_face_photos.py` / `check_photo_mode.py` and an end-to-end run with the friend server.
- `apps/faces/service.py` (/keep), `main_python/hub_api_faces.py`, `main_python/hub_auth.py`, `apps/faces/index.html`, lang and help files: the admin switch, checked in a browser.
- Earlier part: `apps/faces/service.py`, `config/partners.json`, `qc/lib/fake_friend.py`: players and plays routes, checked by `qc/checks/check_faces_codename.py`.

Also changing: `.gitignore`, `apps/faces/help/`, `apps/faces/lang/`, `apps/faces/index.html`, `apps/faces/service.py`, `apps/faces/look.py`, `apps/faces/friend_api.py`, `docs/friend/reconize_help_package/`, `main_python/hub_api_faces.py`, `main_python/hub_auth.py`, `docs/CHANGELOG.md`, `docs/changelog/`, `promote.py`, `qc/checks/check_friend_api.py`, `tools/face_photo_test.py`, `handoff/tasks/pick-player.md`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d0f01b7f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.gitignore` | - | modified | not run | uncommitted |
| `apps/faces/friend_api.py` | read players, send plays | modified | codename check | uncommitted |
| `apps/faces/help/en.html` | - | modified | not run | uncommitted |
| `apps/faces/help/ja.html` | - | modified | not run | uncommitted |
| `apps/faces/help/th.html` | - | modified | not run | uncommitted |
| `apps/faces/help/zh.html` | - | modified | not run | uncommitted |
| `apps/faces/index.html` | - | modified | not run | uncommitted |
| `apps/faces/lang/en.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/th.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/faces/look.py` | - | modified | not run | uncommitted |
| `apps/faces/service.py` | GET /players, POST /plays, CORS | modified | codename check | uncommitted |
| `config/partners.json` | zonePlayers, zonePlays asks | modified | codename check 27/0 | 643719ad |
| `docs/CHANGELOG.md` | generated | modified | changed QC | uncommitted |
| `docs/changelog/entries/2026-12-25-faces-keep-switch.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-25-who-is-playing.md` | entry | added | changed QC | 643719ad |
| `docs/friend/reconize_help_package/help/en.html` | - | modified | not run | uncommitted |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | uncommitted |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | uncommitted |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | 643719ad |
| `main_python/hub_api_faces.py` | - | modified | not run | uncommitted |
| `main_python/hub_auth.py` | - | modified | not run | uncommitted |
| `qc/checks/check_faces_codename.py` | picker tests | modified | codename check | 643719ad |
| `qc/lib/fake_friend.py` | fake players and plays | modified | codename check | 643719ad |

## Facts found
- The face app side of /api/zones/players and /api/zones/plays is built in Face_Regonize by another thread; until then the picker stays off.

## Done
- Watcher routes, tested against the fake face app.

## Next
1. Game screen in APOE `app/face-link.js`, then the booth screen in Photobooth-APOE.

## Blocked
- nothing

Progress 2026-12-25: PR 701 open with auto-merge (QC 2061/0). APOE PR 9 (Kittifirst/APOE). Next: browser test (rig _face_test_data/pick: face 8031, watcher 8779, game 4175), then booth picker in _wt/pbapoe-zone.

## Plan review
- Round 1, gemini: CHANGES
  - Missing tests (plan misstates coverage): `qc/checks/check_face_photos.py` never checks `form["keep"]`, `qc/checks/check_photo_mode.py` mocks `fake_look` without `keep`, `qc/lib/fake_friend.py` ignores `form["keep"]`, and no QC test covers `keep=true/false`, `GET/POST /keep`, or `hub_auth.GATED_POST` on `/api/faces/keep`.
  - Missed file risking local-setting overwrite: `apps/faces/service.py` stores per-PC `main_python/faces_keep.json` beside `faces_login.json` and `faces_fired.json`, but `promote.py` `SKIP_FILES` omits `faces_keep.json`.
  - Wrong assumption on recovery (`apps/faces/look.py`): once `Looker.step()` hits `got == "kept"`, `self.stopped = True` returns early before re-reading `kept_cameras()`, so ticking a stopped camera ON in the Faces page never resumes it without restarting the watcher.
  - Missed UI refresh (`apps/faces/index.html`): `loadKeep()` runs only once in `FacesApp.init()`, never in `pollWatcher()` or `startBoth()`, leaving `#kBox` hidden until reload if the watcher starts later or `look.sync` adds a camera.
  - Concurrent write race (`apps/faces/service.py`): `State.keep_settings()` does an unlocked read-modify-write through a shared `faces_keep.tmp` (unlike `save_rules` with `_rules_lock`), so rapid toggles on two cameras can drop a toggle or fail `os.replace` on Windows.
  - Test isolation leak: `qc/checks/check_friend_api.py` and `tools/face_photo_test.py` isolate `MICE_FACES_LOGIN` but not `MICE_FACES_KEEP`, so a real PC's `main_python/faces_keep.json` can silently disable the `kept: true` refusal assertions.
- Answer to round 1 (claude, 2026-12-25): all six checked against the code and fixed. Tests in `check_friend_api.py` `_keep` cover keep=false/true, the stop and resume, bad input, eight ticks at once and the admin gate. `check_photo_mode.py` is not changed: photo mode never passes keep, so it keeps the default false.
