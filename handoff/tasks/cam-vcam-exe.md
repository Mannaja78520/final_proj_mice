# Virtual camera works from MiceHub.exe

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20270102124231
Lease-until: 2027-01-02 13:27 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 12:42 +0700
Branch: claude/cam-vcam-exe
Last commit: -
Plan: -

## Goal
Share as virtual camera works when the Hub runs from MiceHub.exe.

## Requirements and decisions
- 2026-12-25, user (project thread): restart the Hub on the newest version and test everything on the real laptop until the work is complete; no reboot; FHD Camera only, never a phone camera.
- 2026-12-25, claude (reversible choice): do not bundle pyvirtualcam (GPL); load only that package from the PC.

## Doing now
Deliver by PR, then rebuild the Hub and share the FHD Camera for real.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/virtual_cam.py` | find and load pyvirtualcam from the PC when frozen | done | qc --changed | this checkpoint |
| `qc/checks/check_virtual_cam.py` | frozen loading test with a fake package | done | qc --changed | this checkpoint |
| `docs/changelog/, docs/CHANGELOG.md` | change log | done | qc --changed | this checkpoint |

## Facts found
- The exe has numpy and PIL but no pyvirtualcam; apps/ is imported from disk even in the exe.

## Done
- Code and test on claude/cam-vcam-exe.

## Next
1. After merge: rebuild dist/MiceHub.exe, share FHD Camera, read "Unity Video Capture" by name.

## Blocked
- nothing

## Status check
- 2027-01-02 12:34 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 12:18 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-25 07:10 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-25 04:11 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-25 03:56 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
