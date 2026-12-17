# nong: keep the sequence file open while a show plays

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 15:41 +0700
Branch: claude/nong-show-stall-1217
Last commit: cdcb6f3e
Plan: -

## Goal
nong stops mid show: sound and dance freeze for a moment. User: "ทำไมมี กระตุกแบบหยุดค้างไปเลยบางช่วงเสียงหยุดหุ่นหยุดเต้นแก้ตรงนี้ด้วย".

## Requirements and decisions
- 2026-12-17, project thread: fix the freezes where sound and dance stop.
- 2026-12-17: jerky servo motion (NongModule::startMove, NongMath.h carrySpeed) belongs to branch claude/nong-jerk-1217, not this task.

## Doing now
QC --changed and QEMU checks, then PR. Fix: SDStore::readAt keeps one handle per playing sequence.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: cdcb6f3e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-17-nong-show-stall.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `firmware/src/core/SDStore.cpp` | - | modified | not run | uncommitted |
| `firmware/src/core/SDStore.h` | - | modified | not run | uncommitted |
| `firmware/src/core/SequencePlayer.cpp` | - | modified | not run | uncommitted |
| `firmware/src/core/SequencePlayer.h` | - | modified | not run | uncommitted |
| `firmware/src/core/WebPortal.cpp` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- SequencePlayer refilled 512 bytes through SDStore::readChunk, which opens the file by name each time; an open in a large /moves takes over 100 ms under the SD mutex.

## Done
- nong 67, mc_clean.mp3 playing, no-motion sequence: loop_max 259-271 ms before (2057 ms at start, one CRASH reboot), 39-56 ms after (210 ms at start, no reboot).

## Next
1. Full-length dance per song on nong 67 with camera and mic (needs the user to allow the motion run).

## Blocked
- dance run on hardware: waits on the user (auto mode blocked the run).
