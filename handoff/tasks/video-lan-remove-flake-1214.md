# Video page: Remove on the allowed-device list stays removed (flaky Full QC linux (8))

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 05:39 +0000
Branch: claude/video-lan-remove-flake-1214
Last commit: c08f0c67
Plan: -

## Goal
Full QC check `check_video_page` / "Remove takes the device off the list" fails at random on CI linux (8) (seen in #458, #485, split-sync-safe-1214 on 2026-12-14). Make it stable. User 2026-12-14 (chat, Thai): handle every open job as seen fit.

## Requirements and decisions
- 2026-12-14 (user, chat): handle all open work as seen fit; this task = make the flaky Video page test stable, narrow change.
- 2026-12-14 (claude): fix the race in the page, not only the test, because a person can hit it too.

## Doing now
Fix vidLanLoad/vidLanChange so an older answer never redraws the list; test also checks the device stays gone.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c08f0c67

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-video-lan-remove-stays.md` | - | added | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/app.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/app.legacy.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/app_parts/video_page.js` | - | modified | not run | uncommitted |
| `qc/checks/check_video_page.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- CI log run 49218720064 job linux (8): v = {listed: true, hasRemove: true, removed: false, end: 1}: Remove was pressed, the list never showed "No device" within 8 s.
- qc/checks/check_video_page.py LAN_DRIVER: sets `det.open = true` AND dispatches `toggle` -> `vidLanLoad()` runs twice (native toggle is async); the list is already drawn by the Allow answer, so Remove is pressed while both GETs are in flight.
- nong/main_python_set_nong/web/app_parts/video_page.js vidLanLoad/vidLanChange: every answer redraws `#vidLanItems`; the hub is a ThreadingHTTPServer, so a GET answered (or delivered) after the POST remove redraws the removed device. Same race for a person who opens the list and presses Remove at once.

- First fix (number each ask, newest draws) was NOT enough: CI run 49221770649 linux (8) showed list '192.168.77.5 Remove' and status unchanged after Remove, so the POST answer was dropped because the native toggle's list read started AFTER the click (higher number) and was answered with the old list. Second fix: a list read waits for a change in flight. Node simulation of the race (random server delays, 400 runs): old code 69/400 brought the device back, fixed 0/400.

## Done
- Page fix + stronger check + changelog. Local `run_qc.py --changed`: 1218 passed; the 19 failures are all "no headless browser in this cloud session" (no Chrome here), so the browser half is verified on GitHub CI only.

## Next
1. Open the PR, wait for quick-qc + full-qc, mark ready, add label auto-merge.

## Blocked
- nothing (no hardware involved)
