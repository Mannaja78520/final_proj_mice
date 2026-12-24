# Who is playing picker for booth and games

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2026-12-25 04:17 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 03:32 +0700
Branch: claude/pick-player
Last commit: d0f01b7f
Plan: -

## Goal
While playing, show the faces on screen and let the player pick who is playing; the admin can switch this on and off.

## Requirements and decisions
- 2026-12-25 thread: the admin switches it on or off; test everything and finish.
- 2026-12-25 thread (design): closest face pre-selected; several can be picked; a "not me / skip" button; no tap before the admin's wait time = pre-selected, marked as a guess; codenames only; no extra pictures stored; if the face app does not answer, the game and booth start as usual.
- The switch and wait time are per place in the face app. No Hub pass-through (the Hub is reachable on the LAN and these are face pictures).

## Doing now
Watcher routes done; next the game (APOE) and booth (Photobooth-APOE) screens.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d0f01b7f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/friend_api.py` | read players, send plays | modified | codename check | uncommitted |
| `apps/faces/service.py` | GET /players, POST /plays, CORS | modified | codename check | uncommitted |
| `config/partners.json` | zonePlayers, zonePlays asks | modified | codename check 27/0 | uncommitted |
| `docs/CHANGELOG.md` | generated | modified | changed QC | uncommitted |
| `docs/changelog/entries/2026-12-25-who-is-playing.md` | entry | added | changed QC | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `qc/checks/check_faces_codename.py` | picker tests | modified | codename check | uncommitted |
| `qc/lib/fake_friend.py` | fake players and plays | modified | codename check | uncommitted |

## Facts found
- The face app side of /api/zones/players and /api/zones/plays is built in Face_Regonize by another thread; until then the picker stays off.

## Done
- Watcher routes, tested against the fake face app.

## Next
1. Game screen in APOE `app/face-link.js`, then the booth screen in Photobooth-APOE.

## Blocked
- nothing

Progress 2026-12-25: PR 701 open with auto-merge (QC 2061/0). APOE PR 9 (Kittifirst/APOE). Next: browser test (rig _face_test_data/pick: face 8031, watcher 8779, game 4175), then booth picker in _wt/pbapoe-zone.
