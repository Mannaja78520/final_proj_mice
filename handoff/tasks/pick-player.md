# Who is playing picker for booth and games

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2026-12-25 09:00 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 08:15 +0700
Branch: claude/pick-player
Last commit: 876b9452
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

Also changing: `.gitignore`, `apps/faces/help/`, `apps/faces/lang/`, `apps/faces/index.html`, `apps/faces/service.py`, `apps/faces/look.py`, `apps/faces/friend_api.py`, `docs/friend/reconize_help_package/`, `main_python/hub_api_faces.py`, `main_python/hub_auth.py`, `docs/CHANGELOG.md`, `docs/changelog/`, `promote.py`, `qc/checks/check_friend_api.py`, `tools/face_photo_test.py`, `qc/checks/check_face_photos.py`, `qc/run_qc.py`, `handoff/tasks/pick-player.md`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 92b72b70

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.gitignore` | - | modified | not run | aad9be8e |
| `apps/faces/friend_api.py` | read players, send plays | modified | codename check | 70c4251e |
| `apps/faces/help/en.html` | - | modified | not run | 70c4251e |
| `apps/faces/help/ja.html` | - | modified | not run | 92dacc65 |
| `apps/faces/help/th.html` | - | modified | not run | 92dacc65 |
| `apps/faces/help/zh.html` | - | modified | not run | 92dacc65 |
| `apps/faces/index.html` | - | modified | not run | b74ffea8 |
| `apps/faces/lang/en.json` | - | modified | not run | 70c4251e |
| `apps/faces/lang/ja.json` | - | modified | not run | 70c4251e |
| `apps/faces/lang/th.json` | - | modified | not run | 70c4251e |
| `apps/faces/lang/zh.json` | - | modified | not run | 70c4251e |
| `apps/faces/look.py` | - | modified | not run | aad9be8e |
| `apps/faces/service.py` | GET /players, POST /plays, CORS | modified | codename check | b74ffea8 |
| `config/partners.json` | zonePlayers, zonePlays asks | modified | codename check 27/0 | 643719ad |
| `docs/CHANGELOG.md` | generated | modified | changed QC | 70c4251e |
| `docs/changelog/entries/2026-12-25-faces-keep-switch.md` | - | added | not run | 65b42b4b |
| `docs/changelog/entries/2026-12-25-who-is-playing.md` | entry | added | changed QC | 643719ad |
| `docs/changelog/looks/pick-player.json` | - | added | not run | b74ffea8 |
| `docs/friend/reconize_help_package/help/en.html` | - | modified | not run | 70c4251e |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | 92dacc65 |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | 92dacc65 |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | 92dacc65 |
| `docs/systems/hub-auth.md` | - | modified | not run | e4a5b1f0 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 643719ad |
| `main_python/hub_api_faces.py` | - | modified | not run | 70c4251e |
| `main_python/hub_auth.py` | - | modified | not run | 70c4251e |
| `promote.py` | - | modified | not run | aad9be8e |
| `qc/checks/check_face_photos.py` | - | modified | not run | b74ffea8 |
| `qc/checks/check_faces_codename.py` | picker tests | modified | codename check | 643719ad |
| `qc/checks/check_friend_api.py` | - | modified | not run | b74ffea8 |
| `qc/lib/fake_friend.py` | fake players and plays | modified | codename check | 643719ad |
| `qc/run_qc.py` | - | modified | not run | b74ffea8 |
| `tools/face_photo_test.py` | - | modified | not run | aad9be8e |

## Facts found
- The face app side of /api/zones/players and /api/zones/plays is built in Face_Regonize by another thread; until then the picker stays off.

## Done
- Watcher routes, tested against the fake face app.

## Next
1. Game screen in APOE `app/face-link.js`, then the booth screen in Photobooth-APOE.

## Blocked
- nothing

Progress 2026-12-25: PR 701 open with auto-merge (QC 2061/0). APOE PR 9 (Kittifirst/APOE). Next: browser test (rig _face_test_data/pick: face 8031, watcher 8779, game 4175), then booth picker in _wt/pbapoe-zone.

## Diff review (2026-12-25)
- Round 1, gemini: CHANGES. Fixed: DNS rebinding on /players, /plays, /keep; hub /api/faces/keep now needs the hub's Origin and JSON; keep is read again right before sending; seconds=nan / inf timeout no longer crashes.
- Kept on purpose: /players and /plays use presentCorsOrigins. That list names the game, and the game is what shows the pictures. The picker is off until an admin turns it on in the face app.
- Round 2, gemini, fresh chat: APPROVE.

## Plan review
- Round 1, gemini: CHANGES
  - Missing tests (plan misstates coverage): `qc/checks/check_face_photos.py` never checks `form["keep"]`, `qc/checks/check_photo_mode.py` mocks `fake_look` without `keep`, `qc/lib/fake_friend.py` ignores `form["keep"]`, and no QC test covers `keep=true/false`, `GET/POST /keep`, or `hub_auth.GATED_POST` on `/api/faces/keep`.
  - Missed file risking local-setting overwrite: `apps/faces/service.py` stores per-PC `main_python/faces_keep.json` beside `faces_login.json` and `faces_fired.json`, but `promote.py` `SKIP_FILES` omits `faces_keep.json`.
  - Wrong assumption on recovery (`apps/faces/look.py`): once `Looker.step()` hits `got == "kept"`, `self.stopped = True` returns early before re-reading `kept_cameras()`, so ticking a stopped camera ON in the Faces page never resumes it without restarting the watcher.
  - Missed UI refresh (`apps/faces/index.html`): `loadKeep()` runs only once in `FacesApp.init()`, never in `pollWatcher()` or `startBoth()`, leaving `#kBox` hidden until reload if the watcher starts later or `look.sync` adds a camera.
  - Concurrent write race (`apps/faces/service.py`): `State.keep_settings()` does an unlocked read-modify-write through a shared `faces_keep.tmp` (unlike `save_rules` with `_rules_lock`), so rapid toggles on two cameras can drop a toggle or fail `os.replace` on Windows.
  - Test isolation leak: `qc/checks/check_friend_api.py` and `tools/face_photo_test.py` isolate `MICE_FACES_LOGIN` but not `MICE_FACES_KEEP`, so a real PC's `main_python/faces_keep.json` can silently disable the `kept: true` refusal assertions.
- Answer to round 1 (claude, 2026-12-25): all six checked against the code and fixed. Tests in `check_friend_api.py` `_keep` cover keep=false/true, the stop and resume, bad input, eight ticks at once and the admin gate. `check_photo_mode.py` is not changed: photo mode never passes keep, so it keeps the default false.
- Round 2, gemini: CHANGES
  - Windows replace race in [service.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/apps/faces/service.py#L1051-L1069): `kept_cameras()` reads `faces_keep.json` unlocked at 4 Hz (`Looker.step()`) and every 3 s (`GET /keep`), which can make `os.replace` fail on Windows (same race guarded in [check_translate.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/qc/checks/check_translate.py#L211-L215)) with an uncaught `OSError`; guard reads and writes under one lock (or cache in memory) and handle `OSError`.
  - Missing HTTP/gate tests in [check_friend_api.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/qc/checks/check_friend_api.py#L105-L140): `_keep()` only calls `st.keep_settings()` in-process and checks `GATED_POST` membership; nothing exercises `service.Handler` (`GET/POST /keep` + `Origin` refusal) or [hub_api_faces.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/main_python/hub_api_faces.py#L234-L242) (`GET/POST /api/faces/keep`, unauth 401 vs auth 200) over HTTP.
  - Env leak from the round-1 fix in [check_face_photos.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/qc/checks/check_face_photos.py#L31-L41): `tool.fake_rig(tmp)` now sets `os.environ["MICE_FACES_KEEP"]` ([face_photo_test.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/tools/face_photo_test.py#L268)), but `check_face_photos.py` only restores `MICE_FACES_LOGIN`, leaking `MICE_FACES_KEEP` after the check.
  - UI poll race and focus loss in [index.html](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/apps/faces/index.html#L473-L508): `pollWatcher()` ([L323](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/apps/faces/index.html#L323)) calls `loadKeep()` every 3 s (re-fetching `/api/faces/state` a second time), and `saveKeep()` never updates `keepDrawn`, so the next poll wipes and rebuilds `#kList` right after a toggle (stealing focus) and an in-flight poll can overwrite an active toggle.
  - Missed runtime skip in [run_qc.py](file:///E:/final_proj/MICE/mice_system/.staging/pick-player/qc/run_qc.py#L74-L78): `tree_fingerprint()` skips `faces_login.json` and `settings_shared.json` but omits `faces_keep.json`, so toggling a camera switch invalidates `.qc-receipt.json`.
- Answer to round 2 (claude, 2026-12-25): all five checked and fixed (one lock for read and write, save errors answered; env restored; ticks move without a redraw; receipt skips `faces_keep.json`; HTTP test of `/keep` with the origin refusal). The hub route is a plain pass-through behind `GATED_POST`, checked by membership only. No third round (limit is 2).
Plan decision: claude - follow gemini: all findings of both rounds were real and are fixed; no third review (limit is 2).
