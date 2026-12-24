# Lab 2026-12-24: fix the show-crash and finish the Nong tests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 13:26 +0700
Branch: claude/lab-nong-1224
Last commit: 0925eb0b
Plan: -

## Goal
User 2026-12-24 (lab, project chat): test everything on the real Nong (id 67) and fix what breaks. First: the 2026-12-23 show crash.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Fix the reboot on an unreadable sequence step: firmware/src/core/YamlSafe.h, SDStore.cpp, SequencePlayer.cpp. Checked by check_seq_steps, check_qemu_firmware (boots the image, plays a broken step), then OTA and the same broken file on the real robot. Then the remaining robot tests; raw numbers go to docs/experiments/experiment-records.md.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bae858f0

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 0925eb0b |
| `docs/changelog/entries/2026-12-24-seq-bad-step.md` | - | added | not run | 0925eb0b |
| `docs/systems/fw-core.md` | - | modified | not run | 0925eb0b |
| `firmware/src/core/SDStore.cpp` | - | modified | not run | 0925eb0b |
| `firmware/src/core/SequencePlayer.cpp` | - | modified | not run | 0925eb0b |
| `firmware/src/core/YamlSafe.h` | - | added | not run | 0925eb0b |
| `qc/checks/check_qemu_firmware.py` | - | modified | not run | uncommitted |
| `qc/checks/check_seq_steps.py` | - | modified | not run | 0925eb0b |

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
