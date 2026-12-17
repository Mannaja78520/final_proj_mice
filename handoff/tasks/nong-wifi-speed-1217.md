# Make nong #67 WiFi file transfer faster (SD clock + TCP window), measured on the real robot

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 10:23 +0700
Branch: claude/nong-wifi-speed-1217
Last commit: -
Plan: -

## Goal
User (2026-12-17, project thread): try a faster SD clock and a bigger TCP window on the real robot, make WiFi transfer faster than ~100 KB/s, keep going until done.

## Requirements and decisions
- 2026-12-17, user in project thread: flashing #67 for these tests is allowed. No servo motion was run.

## Doing now
Records, changelog, QC, PR.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `firmware/src/core/WebPortal.cpp` | upload answers 500 when the stored file is shorter than what arrived | done | hardware: 30 runs, 0 short files stored | this checkpoint |
| `firmware/COMMANDS.md` | document the 500 | done | not run | this checkpoint |
| `docs/experiments/experiment-records.md` | measurements | done | not run | this checkpoint |

## Facts found
- Stock firmware loses data on some SD uploads (4/30) and used to answer 200. Cause of the failed writes not found.
- TCP SND_BUF 23040 doubles download speed; a bigger TCP_WND breaks uploads. Both are compile-time in the prebuilt `liblwip.a`; recipe is in experiment-records.

## Done
- Measurements and the upload size check, verified on #67.

## Next
1. Find why SD writes fail mid-upload on #67 (card, power, or SPI), and add client retry on 500.
2. Decide how to ship a rebuilt `liblwip.a` if the download speedup should be in every build. Today only #67 has it, flashed by hand.

## Blocked
- nothing
