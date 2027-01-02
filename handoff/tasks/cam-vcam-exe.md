# Virtual camera works from MiceHub.exe

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: resend
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20270102130001
Lease-until: 2027-01-02 13:45 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 13:00 +0700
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
- Code and test merged in PR #704 (`c4b2c4a84`).
- `E:\final_proj\MICE\mice_system\dist\MiceHub.exe` (45,478,788 bytes, built 2026-12-31 20:53:49) already rebuilt after PR #704; `apps/camera/virtual_cam.py` has `_find_pyvirtualcam` and `_load_pyvirtualcam`.
- `python qc/run_qc.py --no-build check_virtual_cam`: 54 ok, 0 failed, 9.9s.
- End-to-end test from frozen `dist/MiceHub.exe` on port 8642:
  - `GET /api/cameras/virtual`: HTTP 200, `pyvirtualcam_installed: true`, `driver_installed: true`, `available: true`, `preferred_backend: "unitycapture"`.
  - Logged in via `tools/board_login.py` (`board_login.login('hub')`), started `POST /api/cameras/virtual` with `{"dev": "pc:FHD Camera", "on": true}`: HTTP 200, `active: true`, `device: "Unity Video Capture"`, `frames_sent: 21`, `error: ""`.
  - Read `"Unity Video Capture"` by name via `ffmpeg -f dshow -video_size 1280x720 -i "video=Unity Video Capture"`: RC 0, 12 frames saved; `f_01..f_04` black warmup (`mean=0.0`), `f_05..f_12` non-black live frames (`mean=123.99..124.36`, `std=109.66..112.21`).
  - Stopped sharing (`{on: false}`) and stopped test `MiceHub.exe`.

## Next
- none (PR #704 merged and verified on frozen `dist/MiceHub.exe` with real FHD Camera -> `"Unity Video Capture"`).

## Blocked
- nothing

## Status check
- 2027-01-02 12:34 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 12:18 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-25 07:10 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-25 04:11 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2026-12-25 03:56 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
