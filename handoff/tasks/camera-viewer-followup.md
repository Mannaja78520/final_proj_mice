# Camera viewer list: fixes from the late review

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2027-01-01 18:24 +0700
Branch: claude/camera-viewer-followup
Last commit: -
Plan: -

## Goal
Fix what the late independent review (Codex, 2027-01-01) found in the merged camera viewer list (PR 783).

## Requirements and decisions
- User 2027-01-01 (chat): finish the "who is using the camera" task.
- Not fixed: a one-shot picture from a Wi-Fi camera is not listed (it lasts under a second). A thread that cannot start is not handled (the process is already out of resources).

## Doing now
1. `apps/camera/app.js` (rebuild `apps/camera/index.html`): open list refreshes every 3 s; logout or failed refresh removes addresses. Check: `check_camera_viewers`, headless browser with demo data at 390 and 1280 px.
2. `apps/camera/cam_relay.py`: leaving twice counts once. Check: `check_camera_viewers`.
3. `apps/camera/virtual_cam.py`: probe setup inside the cleanup guard. Check: `check_camera_viewers`.
4. `qc/checks/check_camera_viewers.py`: tests for 1 and 2.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d6f3aeea

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | live list, forget addresses | done | agent-browser, check_camera_viewers | this checkpoint |

## Facts found
- The first review of PR 783 could not read the files; it merged without a readable independent verdict.

## Done
- 2027-01-01: agent-browser pass at 390/1280 with demo data, console errors 0.

## Next
1. Picture review, changed QC, independent review, PR.

## Blocked
nothing

## Tried
- Tried 2027-01-01 18:50:12 claude (normal): #783 added the open viewer list, fetched once per opening - failed: the open list never refreshed and kept viewer addresses after logout
