# Hub pages must not freeze when the browser has just started

Owner: claude:4nyj2b
Conversation: project thread "Review and fix Gemini's web changes"
Lease-until:
Status: doing
Updated: 2026-12-04 11:55 +0700
Branch: claude/project-thread-4nyj2b
Last commit: this checkpoint
Plan: -

## Goal
User 2026-12-04: "make it work and not slow" (a page froze 9-13 s now and then right after the browser started).

## Doing now
Paused: the user is shutting the laptop down. PR #359 holds this WIP, NOT ready, no auto-merge label.

## Facts found
- Four traces of a freeze: the page waits in the browser's own font service for a FALLBACK font ("Segoe UI Emoji" once, "Tahoma" = Thai three times), never for Segoe UI.
- Emoji alone was not enough: 3 freezes in 123 cold starts (7.9, 7.9, 10.1 s) with our emoji but Windows' Thai.
- A web font by address, preload or data: URL still asks Windows while loading. A FontFace made from bytes in a script in the head does not.
- With Thai, emoji and signs of our own, most pages ask for "Segoe UI" only. Still asking for "Segoe UI Symbol": /, /app/photobooth/, /app/all-jao/, /studio/, /help (character not found yet; maybe a system-font spot outside --sans).

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| tools/build_page_font.py, shared/web/mice-font.js | builder and its output | done | traced on 14 pages | this checkpoint |
| main_python/main.py, alone.py, hub_api_apps.py | fonts first in --sans, script in generated pages | done | not run in QC | this checkpoint |
| 17 page sources + 6 built pages | script after mice.css | done | no script error on 14 pages | this checkpoint |
| qc/checks/check_page_font.py | new check | written | NOT RUN | this checkpoint |

## Next
1. Compare looks: Thai is about 3 % narrower than before and the toolbar buttons "หยุดทันที" / "ปุ่มลัด" are 2-3 px taller and not level (signs font's line box). Give "MICE Signs" the same ascent/descent override as Thai, raise Thai sizeAdjust.
2. Find the last "Segoe UI Symbol" character.
3. 250+ cold starts with docs/experiments/2026-12-04_page_font/catch.py: 0 freezes expected, about 6 without the fix.
4. check_page_font + sabotage, records in experiment-records.md, then ready + auto-merge, pull on laptop and NUC.

## Blocked
- nothing
