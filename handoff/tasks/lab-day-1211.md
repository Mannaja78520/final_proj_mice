# Lab 2026-12-11: real nong checks, low risk first

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:lab-1211
Conversation: dc5495ab-21f4-43f1-8d93-df2614ae43c6
Lease-until: 2026-12-11 19:21 +0700
Status: doing
Updated: 2026-12-11 18:36 +0700
Branch: claude/lab-day-1211
Last commit: 38f1bfd4
Plan: -

## Goal
User 2026-12-11 (in the lab): continue the nong work. Real-robot items, lowest risk first.
Owner confirmation (area clear, e-stop) is needed before the first motion and each new kind of motion.

## Doing now
Joint test, bench-check and the four-view dance at caps 60-270 are run and recorded.
Waiting: the person reports knocks, noise or wrong moves; then the next item of queue B in lab-day.md.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ba3eb89c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 916fabbd |
| `docs/changelog/entries/2026-12-11-lab-nong-results.md` | - | added | not run | 916fabbd |
| `docs/experiments/experiment-records.md` | lab results 2026-12-11 | modified | changed QC | 916fabbd |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `handoff/tasks/lab-day.md` | experiment queue by safety | modified | changed QC | uncommitted |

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
- Single-joint +-10 deg checks, `bench-check`, no-motion MOVE scan timing (2/8/16 KB), four-view dance at 60-270 deg/s, and 190 deg/s with music recorded in `docs/experiments/experiment-records.md` (`916fabbd`, PR #438, `quick-qc` pass; real robot nong #67).

## Next
1. Person reports knocks, noise, or wrong moves from the 60-270 deg/s and 190+music runs.
2. Queue B (person at robot + area-clear/e-stop): RELAX while a person holds the arms (A26-92), Studio rig vs robot at 3 poses (A48-6), palm flip (A45-11), saved motions (A46-2), RL songs starting at cap 60 (split > 8 KB).
3. Record new results in `docs/experiments/experiment-records.md` and update PR.

## Blocked
- Waiting on the person at the robot (nong #67): (1) report knocks, noise, or wrong moves from the 60-270 deg/s and 190+music runs; (2) give area-clear and e-stop confirmation before any Queue B arm motion, RELAX, or firmware flash. Unattended AI cannot run Queue B motion.
