# Web pages: stop Thai text showing when English is selected

Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-20270101131840
Lease-until: 2027-01-01 14:03 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 13:18 +0700
Branch: codex/web-lang-mix
Last commit:
Plan:
Kind: project

## Goal
The user wants every web page to look good and be free of bugs (user 2026-12-31). Found on a demo hub with
English selected: Thai text still shows on several pages. Every page must follow the selected language in all
four languages (th, en, zh, ja).

## Requirements and decisions
- 2026-12-31 user: fix bugs on every app page, modern look, work split across AIs.
- Not yours: shared/web/ (claude, shared look), apps/faces/enroll.html (another thread), the Hub-opens-guest
  bug and the Apps Script page (other threads), apps/voice, room, ai-status, all-jao, faces (task web-empty-states).
- Never open a real camera. No rewrite in React or Rust.

## Doing now
Seen: apps/lab-test (title status, "รีเฟรช", the whole test list), apps/gacha (quick event presets box),
Hub Home tools section (heading "เครื่องมือ", tool descriptions, "เปิดหน้ากิจกรรม"), Studio head button
"เปิดผลงานพร้อมเพลง". Find how other strings are translated (shared/web/MICE-lang.js and shared/web/lang),
use the same way, edit only sources (parts/, html_parts/, app_parts/), run python tools/build_web.py.
Check: screenshot each page on a demo hub (tools/web_look.py shoot) at 390 and 1280 px in en and th, then
python qc/run_qc.py --changed --quiet. One PR, change-log entry with the Web skills and Web proof lines.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Before screenshots: taken by claude on 2026-12-31 on a demo hub (web_look.demo_hub).

## Done
- nothing yet

## Next
1. Read docs/web_style.md, then find the hardcoded Thai strings in the pages listed above.

## Blocked
- nothing

## Status check
- 2026-12-31 19:05 +0700 (claude_agy): error: conversation "auto-20261231184407" not found
