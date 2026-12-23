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
Make the board's stream part delimiter match the header boundary (firmware WebPortal.cpp, fake boards, check_cam_viewers), and report a registered virtual camera driver whose DLL is gone as unavailable (apps/camera/virtual_cam.py, check_virtual_cam). Checked by those checks, check_friend_api and run_qc --changed. Files: `qc/lib/fake_wifi.py` and `qc/checks/check_friend_api.py` (fake board stream bytes), `qc/checks/check_cam_viewers.py`, `qc/checks/check_virtual_cam.py`, `apps/camera/virtual_cam.py`, `firmware/src/core/WebPortal.cpp`, `docs/CHANGELOG.md`, `docs/changelog/entries/2026-12-24-cam-board-stream-boundary.md`, `docs/systems/fw-core.md`, `apps/camera/lang/th.json`, `apps/camera/lang/ja.json`, `apps/camera/lang/zh.json` (translate the new reason). Also `tools/installer/virtual_cam_driver.py` (same file-exists test), `apps/camera/cam_stream.py` (hub stream says MICE, as the friend doc says), `qc/checks/check_mice_ids.py` (scan apps too), `tools/installer/steps.py` (a repeat install reinstalls a missing driver).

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
| `tools/installer/virtual_cam_driver.py` | driver counts only with its DLL | done | check_virtual_cam, check_installer | this checkpoint |
| `apps/camera/cam_stream.py` | boundary MICE | done | check_cam_viewers, check_mice_ids | this checkpoint |
| `qc/checks/check_mice_ids.py` | scan apps | done | check_mice_ids | this checkpoint |
| `tools/installer/steps.py` | stamped add-on with a missing driver installs again | done | check_virtual_cam, check_installer | this checkpoint |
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
2. LAB case FW-039: after flashing a camera board, open its live view in Chrome (not run: no board connected).

## Blocked
- nothing

## Plan review
- Round 1, claude: CHANGES
  - 1. **Missed caller:** `tools/installer/virtual_cam_driver.py:34` `clsid_registered()` still counts a bare registry key as a driver. After this change, its `status` command prints "installed" for UnityCapture while the camera page says the file is missing. `install()` (line 108) also returns "already installed" if its own DLL exists but the key points to a deleted path, so the page's advice to install the add-on repairs nothing. Use one shared file-exists test in both places, and add a check for it.
  - 2. **Missed file:** `docs/friend/hub_cameras_for_apps.md:11` tells friend apps the hub stream uses `boundary=MICE`, but `apps/camera/cam_stream.py:67,79` sends `mice`. A case-sensitive client that hard-codes the documented value gets no frames, which is the same bug this task fixes. Correct the doc, or make the hub send `MICE`.
  - 3. **Missing guard:** `qc/checks/check_mice_ids.py:53` bans `boundary=mice` but scans only `firmware/src`, `main_python/*.py` and `qc/lib`, so it misses `apps/camera/cam_stream.py`. Its comment (lines 50-51) that no reader depends on the boundary text is also false, because browsers do. Fix the comment and the scan along with point 2.
  - 4. **Missing firmware test:** `firmware/CLAUDE.md` requires `pio run -e mice_cam` and the QEMU checks before lab work. The plan lists neither, and the firmware proof in `check_cam_viewers.py:200-206` only matches source text. Run them, or record them as not run.
  - 5. **Overclaim:** the change-log title says the board view is "no longer black", but no board was flashed. Boards on old firmware still send mismatched delimiters on their own page. Say "after a firmware update", and put the real-board view test in Next (`FW-039` is already the LAB case).
  - 6. **Possible loss of others' work:** the starting git status shows 8 modified files the plan never names, including `apps/voice/index.html`, `main_python/web/hub.html` and `nong/main_python_set_nong/web/app.js`. Find out whose they are before committing, and stage only the listed files.
  - (a fresh chat of the writer's own AI: no other one was free)

- Answer to round 1: 1, 2, 3 fixed; 4 mice_cam build passed here; check_qemu_firmware only reports a skip on this PC (not run), no hardware; 5 title says "after a firmware update", Next has the board test; 6 the other modified files are line endings written by QC runs, discarded and never committed.
- Round 2, claude: CHANGES
  - 1. **Wrong assumption, the repair still does nothing on a repeat install:** `tools/installer/steps.py:355` skips a group when its stamp is in `.local/install_optional.json` and `imports_ok(g)` passes. That test only imports `pyvirtualcam`. If the add-on was installed once and its DLL is now gone, `virtual_cam_driver.install()` is never called. The new page text ("install the Virtual Camera add-on") and the `check_virtual_cam.py:217` label ("so the installer registers it again") are then false. Fix: for a group with `driver: virtual_cam`, also require `clsid_registered()` before the skip.
  - 2. **Broken caller in a file this task edits:** `tools/installer/virtual_cam_driver.py:179` calls `install(..., ask_consent=...)`, but `install()` (line 94) takes `ask`. The `install` command raises `TypeError` every time, with or without `--yes`. The bug looks older than this task, but it is the other way to repair the driver. Pass `ask=None` for `--yes`, otherwise a real question with a time limit.
  - 3. **Missing tests:** no check covers either path. `check_virtual_cam.py` calls `clsid_registered()` and `install()` directly, so it stays green with both bugs. Add (a) a stamped group whose DLL is gone must reach the driver install, and (b) `main(["install", "--yes"])` with a fake `install` that keeps the real signature.
  - 4. The boundary part holds: the firmware, hub, fake boards and friend doc all say `MICE`, and I found no reader in the repo that still expects `--mice`.
  - (a fresh chat of the writer's own AI: no other one was free)
- Answer to round 2: 1, 2, 3 fixed with tests in check_virtual_cam; 4 no change needed. The two rounds are used up.
Plan decision: claude - go ahead: every finding of both rounds is fixed and tested; only the real camera board test (FW-039) stays open.
