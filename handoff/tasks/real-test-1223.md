# Real run of the friend apps and MICE, leave pages open for the user to try

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: 
Conversation: 
Lease-until: 
Status: blocked
Waiting-for: person
Updated: 2026-12-23
Branch: claude/real-test-1223
Last commit: 066cf058
Plan: 

## Goal
User 2026-12-23: run and test everything for real, fix what breaks, open the web pages for the user to click through; finish everything that does not need the user first.

## Requirements and decisions
- 2026-12-23 (thread): the user is shutting the PC down to go to the lab; save the work, start no new installs or long jobs.
- Open question: may we download the Photobooth and Photobooth-APOE Python packages (PyPI, uv from GitHub) and the Reconize frontend npm packages? Not answered; nothing downloaded.

## Doing now
Paused.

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
- Tests: APOE 140/140, All-Jao 60/60, Reconize 1131/1133 before the camera-list fix, then the 32 camera tests passed (full suite not rerun).
- Merged: Face_Regonize PR 3 (stale camera list), APOE PR 4 (deploy Pages after auto-merge).
- Pages checked headless at 360/768/1440, no sideways scroll; local services started and pages opened for the user.

## Next
1. Start the services again (ports above) when the user is back, then collect what they clicked and fix what failed.
2. If the user allows the downloads: set up both Photobooths, run their tests, rebuild the Reconize frontend.

## Blocked
- The user's test results and their answer on the downloads.
