# nong: retry a rejected SD write

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 15:56 +0700
Branch: claude/nong-sd-retry-1217
Last commit: ffb9a7f0
Plan: -

## Goal
Fix SD card writes failing. User 2026-12-17: "แก้เรื่อง wifi รึยังที่ช้า sd card ด้วย", "ไม่น่าเกี่ยวกับการ์ดอย่างเดียวนะ".

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
QC --changed, then PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ffb9a7f0

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-17-nong-sd-retry.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `firmware/COMMANDS.md` | - | modified | not run | uncommitted |
| `firmware/lib/SD/README.md` | - | added | not run | uncommitted |
| `firmware/lib/SD/library.properties` | - | added | not run | uncommitted |
| `firmware/lib/SD/src/SD.cpp` | - | added | not run | uncommitted |
| `firmware/lib/SD/src/SD.h` | - | added | not run | uncommitted |
| `firmware/lib/SD/src/sd_defines.h` | - | added | not run | uncommitted |
| `firmware/lib/SD/src/sd_diskio.cpp` | - | added | not run | uncommitted |
| `firmware/lib/SD/src/sd_diskio.h` | - | added | not run | uncommitted |
| `firmware/lib/SD/src/sd_diskio_crc.c` | - | added | not run | uncommitted |
| `firmware/src/core/Perf.cpp` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- firmware/lib/SD is arduino-esp32 SD 2.0.0 with sdWriteSector/sdWriteSectors patched; stock code tested data responses 0x0A/0x0C (real: 0x0B CRC, 0x0D write error).

## Done
- nong 67: 16/16 uploads ok with 23 retries (before: 7/16 ok).

## Next
1. PR with auto-merge.

## Blocked
- nothing
