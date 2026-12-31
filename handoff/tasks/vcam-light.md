# Virtual camera: lighter and survives unplug, restart and sleep

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: 49d1bb94-f304-4329-be0f-cda5fd6d108e
Lease-until: 2027-01-01 01:24 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 23:06 +0700
Branch: claude/vcam-light-1231
Last commit: 83cda011
Plan: -

## Goal
Owner 2026-12-31, project thread: "ถ้าเราทำให้กล้องมันไวแล้วก็ไม่ค่อยกินทรัพยากรแล้วก็ทำงานได้แบบถึกทนทำได้ไหม". Make the virtual camera output cheaper on the CPU and able to recover by itself.

## Requirements and decisions
- 2026-12-31, owner, project thread: camera fast, light on the PC and robust. Tests use a made-up source only (another thread uses the real camera).

## Doing now
Idle pump is done and measured. QC, then PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 528364d9

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/virtual_cam.py` | 2 fps while no program reads; own pacing | modified | virtual_cam checks 63/0, end-to-end measurement | uncommitted |
| `docs/CHANGELOG.md` | built | modified | build ran | uncommitted |
| `docs/changelog/entries/2026-12-31-vcam-idle.md` | change log entry | added | build ran | uncommitted |
| `docs/experiments/experiment-records.md` | before/after numbers | modified | not run | uncommitted |
| `qc/checks/check_virtual_cam.py` | idle, reader and probe checks | modified | 63/0 | uncommitted |

## Facts found
- `apps/camera/virtual_cam.py` ReaderWatch: UnityCapture signals `UnityCapture_Want` before each frame it reads.
- `main_python/hub_api_cameras.py` keep_once restarts a stopped virtual camera every 10 s.

## Done
- Unread 1080p camera: 94-99% of a core before, 10-21% after (docs/experiments/experiment-records.md).

## Next
1. `python qc/run_qc.py --changed`, push, open the PR.
2. After merge: rebuild MiceHub on the PC when the user's hub is not in use; try with the real camera.

## Blocked
- nothing
