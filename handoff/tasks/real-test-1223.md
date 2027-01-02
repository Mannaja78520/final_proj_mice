# Real run of the friend apps and MICE, leave pages open for the user to try

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: 
Conversation: 
Lease-until: 
Status: blocked
Waiting-for: person
Updated: 2026-12-23 19:28 +0700
Branch: claude/real-test-1223
Last commit: 066cf058
Plan: 

## Goal
User 2026-12-23: run and test everything for real, fix what breaks, open the web pages for the user to click through; finish everything that does not need the user first.

## Requirements and decisions
- 2026-12-23 (thread): the user is shutting the PC down to go to the lab; save the work, start no new installs or long jobs.
- 2026-12-23 (thread): user said "มาแล้วทำต่อเลยยย" after that question; taken as approval for uv (GitHub), Python packages (PyPI) and Reconize npm packages only.

## Doing now
Waiting for the user to try the open pages.

## File status
Baseline: 066cf058

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/real-test-1223.md` | this note | done | not run | this checkpoint |

## Facts found
- Ports: hub 8642, faces 8769, voice 8767, Reconize 8000 (`uvicorn app.main:app --port 8000` from `Face_Regonize/backend/.venv`), All-Jao 4173 (`PORT=4173 node server.cjs`), APOE demo 4175 (`PORT=4175 node backend/server.cjs`). APOE and All-Jao both default to 4173.
- Node 24 and Python 3.13 (`py -3.13`) are installed. Photobooth and Photobooth-APOE have frontend packages and dist, but no `backend/.venv`.
- `Face_Regonize/frontend/node_modules` is empty; the served dist is older than main.
- The public APOE page reads face presence only after the user allows Chrome local network access.

## Done
- Tests: APOE 140/140, All-Jao 60/60, Reconize 1131/1133 before the camera-list fix then 32 camera tests (full suite not rerun).
- Booth tests: Photobooth 827 backend + 427 frontend passed; Photobooth-APOE 830 + 429 passed.
- Merged: Face_Regonize PR 3, APOE PR 4.
- Booth environments installed; Reconize frontend rebuilt (old dist kept in its storage/backup-before-trial-20261223/frontend-dist-old).
- Photobooth on 8121; Photobooth-APOE on 8131 after the MICE adapter `tools/installer/apoe.py` (local edits in that clone, not committed; the adapter's default password file was removed so a random one was generated).
- Pages checked headless at 360/768/1440, no sideways scroll; pages opened for the user.

## Next
1. Collect what the user clicked and fix what failed.
2. Hub tile "Photobooth" looks for `Photobooth/Main/app`, which this PC does not have; decide whether to run their install-main.

## Blocked
- The user's test results.
