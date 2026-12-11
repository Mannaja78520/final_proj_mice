# Lab 2026-12-11: real nong checks, low risk first

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:lab-1211
Conversation:
Lease-until: 2026-12-11 18:10 +0700
Status: doing
Updated: 2026-12-11 15:10 +0700
Branch: main
Last commit: -
Plan: -

## Goal
User 2026-12-11 (in the lab): continue the nong work. Real-robot items, lowest risk first.
Owner confirmation (area clear, e-stop) is needed before the first motion and each new kind of motion.

## Doing now
Waiting: the user confirms the area and runs .local/lab_1211/login_robot.py (main checkout).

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
- nong #67 at 192.168.137.75, fw 1.0.0, just powered on (up 23 s); WiFi ping 20/20, 6-173 ms.
- PACE NORMAL cap is 190 deg/s on the board (lab-day text and firmware default say 60; setting not changed): give every test move its own T, start slow, ramp slowly.
- /data/sequences is empty. Raw: .local/lab_1211/readonly_start.txt.
- RS485 adapter not plugged in; COM10 is the other project, do not touch.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Small single-joint moves (+-10 deg, 2 s) with .local/lab_1211/small_moves.py.
2. stop-chooser: RELAX while a person holds the arms.
3. Studio rig vs robot at 3 poses; palm flip; saved motions.
4. Dances, then RL songs at low speed. Fast music pace last.
5. Records in docs/experiments/experiment-records.md, PR.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
