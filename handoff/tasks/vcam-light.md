# Virtual camera: lighter and survives unplug, restart and sleep

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: 49d1bb94-f304-4329-be0f-cda5fd6d108e
Lease-until: 2026-12-31 23:30 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 22:45 +0700
Branch: claude/vcam-light-1231
Last commit: -
Plan: -

## Goal
Owner 2026-12-31, project thread: "ถ้าเราทำให้กล้องมันไวแล้วก็ไม่ค่อยกินทรัพยากรแล้วก็ทำงานได้แบบถึกทนทำได้ไหม". Make the virtual camera output cheaper on the CPU and able to recover by itself.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Measure decode, resize and send cost per frame with generated JPEGs (no real camera), then change `apps/camera/virtual_cam.py` and check with `qc/checks/check_virtual_cam.py`. Keep the output size from `config/virtual_camera.json`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
