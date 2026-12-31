# Web pages: no more blank pages and console errors

Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-20261231184407
Lease-until: 2026-12-31 19:29 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 18:44 +0700
Branch: gemini/web-empty-states
Last commit:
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
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Before screenshots: taken by claude on 2026-12-31 on a demo hub (web_look.demo_hub).

## Done
- nothing yet

## Next
1. Read docs/web_style.md, then reproduce each page listed above.

## Blocked
- nothing
