# Web pages: no more blank pages and console errors

Owner: gemini
Queue-reason: token limit, turn 2
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-20261231185617
Lease-until: 2026-12-31 19:41 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 18:56 +0700
Branch: gemini/web-empty-states
Last commit: f4ed1117
Plan:
Kind: project

## Goal
The user wants every web page to look good and be free of bugs (user 2026-12-31). A person who is not a
programmer must never see a blank page: every page says in plain words what it is, why it is empty and what
to press next, in four languages.

## Requirements and decisions
- 2026-12-31 user: fix bugs on every app page, modern and friendly look, work split across AIs.
- Not yours: shared/web/ (claude, shared look: use its classes, do not edit), apps/faces/enroll.html (another
  thread), the Hub-opens-guest bug and the Apps Script page, apps/lab-test, apps/gacha, Home, Studio
  (task web-lang-mix).
- Never open a real camera. No rewrite in React or Rust.

## Doing now
Seen on a demo hub, logged out: apps/voice shows tabs and nothing under them; apps/room is one line and a log
in box; apps/ai-status is two bare links; apps/all-jao gets a 404 in the console; apps/faces gets 503 errors
in the console when the partner app is not installed. Find each cause in the code before changing it, give
each state a friendly card with one clear action, stop requests that can only fail. Edit sources only
(templates), run python tools/build_web.py. Check: tools/web_look.py shoot at 390 and 1280 px, no console
errors, python qc/run_qc.py --changed --quiet. One PR per app or one small PR with the reason, change-log entry
with the Web skills and Web proof lines.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 08b3d186

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/ai-status/index.html` | - | modified | not run | uncommitted |
| `apps/ai-status/lang/en.json` | - | modified | not run | uncommitted |
| `apps/ai-status/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/ai-status/lang/th.json` | - | modified | not run | uncommitted |
| `apps/ai-status/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/ai-status/status.js` | - | modified | not run | uncommitted |
| `apps/all-jao/index.html` | - | modified | not run | uncommitted |
| `apps/all-jao/lang/en.json` | - | modified | not run | uncommitted |
| `apps/all-jao/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/all-jao/lang/th.json` | - | modified | not run | uncommitted |
| `apps/all-jao/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/faces/index.html` | - | modified | not run | uncommitted |
| `apps/room/index.html` | - | modified | not run | uncommitted |
| `apps/room/lang/en.json` | - | modified | not run | uncommitted |
| `apps/room/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/room/lang/th.json` | - | modified | not run | uncommitted |
| `apps/room/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/room/room.css` | - | modified | not run | uncommitted |
| `apps/room/room.js` | - | modified | not run | uncommitted |
| `apps/room/tech.html` | - | modified | not run | uncommitted |
| `apps/room/tech.js` | - | modified | not run | uncommitted |
| `apps/voice/app.js` | - | modified | not run | uncommitted |
| `apps/voice/index.html` | - | modified | not run | uncommitted |
| `apps/voice/index.legacy.html` | - | modified | not run | uncommitted |
| `apps/voice/index.template.html` | - | modified | not run | uncommitted |
| `apps/voice/lang/en.json` | - | modified | not run | uncommitted |
| `apps/voice/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/voice/lang/th.json` | - | modified | not run | uncommitted |
| `apps/voice/lang/zh.json` | - | modified | not run | uncommitted |

## Facts found
- Before screenshots: taken by claude on 2026-12-31 on a demo hub (web_look.demo_hub).
- Reproduced logged-out errors before fix: Voice 3x 503 (`/api/voice/health`, `/api/voice/camera`, `/api/voice/face`) + empty tabs; Room 1x 401 (`/api/room`); AI work 1x 401 (`/api/ai-status`); Faces 6x 503 (`/api/faces/{log-store,keep,backup,state,rules,state}`).
- After fix (logged-out Edge 390px + 1280px): 0 console errors, 0 HTTP >= 400, overflow=False across all 6 pages.
- Unrelated `apps/camera/index.html`, Home, and Studio files touched by `build_web.py` had zero diff and were restored with `git checkout --`.

## Done
- Fixed empty/signed-out states and eliminated 401/503 console spam across all 5 apps (`ai-status`, `room`, `voice`, `all-jao`, `faces`).
- Updated 4-language packs (`en`, `th`, `ja`, `zh`) for all new user-visible strings.
- Rebuilt Voice web bundle (`python tools/build_web.py`) and `docs/CHANGELOG.md` (`python tools/changelog.py build`).
- Ran `tools/web_look.py shoot` (12 pictures, 0 errors, 0 overflow, 0 blank).

## Next
1. Wait for `tools/web_look.py review --author gemini` and address any findings.
2. Run `python qc/run_qc.py --changed --quiet` and fix any issues.
3. Commit, push `gemini/web-empty-states`, open PR labeled `auto-merge`, track CI to merge.

## Blocked
- nothing
