# Who is playing picker for booth and games

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2026-12-25 03:58 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 03:13 +0700
Branch: claude/pick-player
Last commit: -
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
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/partners.json` | zonePlayers, zonePlays asks | done | codename check 27/0 | this checkpoint |
| `apps/faces/friend_api.py` | read players, send plays | done | codename check | this checkpoint |
| `apps/faces/service.py` | GET /players, POST /plays, CORS | done | codename check | this checkpoint |
| `qc/lib/fake_friend.py` | fake players and plays | done | codename check | this checkpoint |
| `qc/checks/check_faces_codename.py` | picker tests | done | codename check | this checkpoint |
| `docs/changelog/entries/2026-12-25-who-is-playing.md` | entry | done | changed QC | this checkpoint |
| `docs/CHANGELOG.md` | generated | done | changed QC | this checkpoint |

## Facts found
- The face app side of /api/zones/players and /api/zones/plays is built in Face_Regonize by another thread; until then the picker stays off.

## Done
- Watcher routes, tested against the fake face app.

## Next
1. Game screen in APOE `app/face-link.js`, then the booth screen in Photobooth-APOE.

## Blocked
- nothing
