# Watcher looks at one camera once

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Queue-reason: wake
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612250152
Lease-until: 2026-12-25 09:37 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 08:52 +0700
Branch: claude/cam-look-once
Last commit: -
Plan: -

## Goal
The face watcher looks at one physical camera only once.

## Requirements and decisions
- 2026-12-25, user (project thread): restart the Hub on the newest version and test everything on the real laptop until the work is complete; no reboot; FHD Camera only, never a phone camera.

## Doing now
Deliver by PR, then check on the laptop that only one camera is watched.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/look.py` | skip the first local camera when "pc:" is already watched | done | qc --changed | this checkpoint |
| `qc/checks/check_camera_hub.py` | test for it | done | camera_hub 35/0 | this checkpoint |
| `docs/changelog/, docs/CHANGELOG.md` | change log | done | qc --changed | this checkpoint |

## Facts found
- config/faces.json look.cameras holds "PC camera" with dev "pc:" (the default camera).

## Done
- Code and test on claude/cam-look-once.

## Next
1. After merge: restart the Hub and check the watcher list.

## Blocked
- nothing

## Status check
- 2026-12-25 05:23 +0700 (claude_agy): error: conversation "dispatch" not found
