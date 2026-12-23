# Camera board stream boundary and broken virtual camera driver report

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 04:53 +0700
Branch: claude/cam-board-boundary
Last commit: -
Plan: -

## Goal
Finish the leftover camera work: the camera board's black live view and the untested virtual camera (user, 2026-12-24, project thread).

## Requirements and decisions
- 2026-12-24 (user, project thread): finish all leftover work and test it.
- Open: the OBS virtual camera driver on the PC is half removed; repairing it needs a reinstall the user approves. Firmware is not flashed to a board (no board connected).

## Doing now
Make the board's stream part delimiter match the header boundary (firmware WebPortal.cpp, fake boards, check_cam_viewers), and report a registered virtual camera driver whose DLL is gone as unavailable (apps/camera/virtual_cam.py, check_virtual_cam). Checked by those checks, check_friend_api and run_qc --changed. Files: `qc/lib/fake_wifi.py` and `qc/checks/check_friend_api.py` (fake board stream bytes), `qc/checks/check_cam_viewers.py`, `qc/checks/check_virtual_cam.py`, `apps/camera/virtual_cam.py`, `firmware/src/core/WebPortal.cpp`, `docs/CHANGELOG.md`, `docs/changelog/entries/2026-12-24-cam-board-stream-boundary.md`, `docs/systems/fw-core.md`, `apps/camera/lang/th.json`, `apps/camera/lang/ja.json`, `apps/camera/lang/zh.json` (translate the new reason).

## File status
Baseline: 82167b8a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `firmware/src/core/WebPortal.cpp` | part delimiter `--MICE` | done | check_cam_viewers; not flashed to hardware | e4a2b265 |
| `apps/camera/virtual_cam.py` | missing driver DLL reads as unavailable | done | check_virtual_cam | e4a2b265 |
| `qc/lib/fake_wifi.py` | same delimiter | done | check_friend_api | e4a2b265 |
| `qc/checks/check_friend_api.py` | same delimiter | done | check_friend_api | e4a2b265 |
| `qc/checks/check_cam_viewers.py` | exact boundary check | done | check_cam_viewers | e4a2b265 |
| `qc/checks/check_virtual_cam.py` | missing DLL test | done | check_virtual_cam | e4a2b265 |
| `docs/changelog/entries/2026-12-24-cam-board-stream-boundary.md` | entry | done | run_qc --changed | e4a2b265 |
| `docs/CHANGELOG.md` | built | done | run_qc --changed | e4a2b265 |
| `docs/systems/fw-core.md` | rebuilt header | done | run_qc --changed | fe6319b3 |
| `apps/camera/lang/th.json` | new reason text | done | run_qc --changed | this checkpoint |
| `apps/camera/lang/ja.json` | new reason text | done | run_qc --changed | this checkpoint |
| `apps/camera/lang/zh.json` | new reason text | done | run_qc --changed | this checkpoint |

## Facts found
- `HKCR/CLSID/<OBS>/InprocServer32` on the PC points to a DLL that no longer exists.

## Done
- Not merged yet.
- check_plan_first failed twice: the plan alone was not enough (first error: no plan; second: plan came after the size limit). The change-log entry now carries `Late plan:`.

## Next
1. run_qc --changed green, push, PR, follow CI until merged.

## Blocked
- nothing
