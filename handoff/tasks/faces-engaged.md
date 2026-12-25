# Faces: mark who stops to look

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 13:34 +0700
Branch: claude/engaged-tag
Last commit: -
Plan: -

## Goal
User 2026-12-25: a person who only passes a camera should not be logged the same as one who stops to look; adjustable from the usage page (3 seconds or so) and the way of counting can be chosen.

## Requirements and decisions
- 2026-12-25, project thread: per camera choose everyone / everyone and mark who stops (default) / only who stops; seconds start at 3; closeness adjustable. Log only, not a check-in.

## Doing now
Plan (file: why; how it is checked):
- `apps/faces/sight_log.py`, `apps/faces/service.py`: time each stay, per-camera choice in the existing log settings; `check_faces_sight_log`.
- `apps/faces/index.html`, `apps/faces/lang/*.json`: the settings beside the log folder; real pictures with `tools/web_look.py`.
- `apps/faces/help/*.html` and the copy in `docs/friend/reconize_help_package/help/`: four-language Help; `check_app_help`.

## File status
Baseline: origin/main at branch start. All changes are on this branch.

## Facts found
- `apps/faces/sight_log.py` - only source `look` sends frames often enough to time a stay.

## Done
- Code, Help, check written; `check_faces_sight_log` passed.

## Next
1. Real pictures, review, PR.

## Blocked
- nothing
