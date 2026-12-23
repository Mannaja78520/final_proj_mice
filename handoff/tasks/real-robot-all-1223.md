# Run every remaining real-robot test on nong 67

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: project thread try-all-poses
Lease-until: 2026-12-23 22:02 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 20:02 +0700
Branch: claude/real-robot-all-1223
Last commit: daab359c
Plan: -

## Goal
"ถ้าทีงานใช้น้องใช้น้องได้หมดเลยนะลองทุกท่าอะไรหมดแล้วหรอ" (run every remaining real-robot test on nong 67, every pose and show).

## Requirements and decisions
- 2026-12-23, user, project thread: use the robot for all work that needs it; try every pose and everything not tried yet.
- 2026-12-17, user, project chat: standing permission to run the real nong robot including arm motion; camera on, start slow for a new motion file, STOP + HOME at the end.

## Doing now
Non-motion tests done and recorded. Motion tests wait for a camera that shows both arms.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5d786b05

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | OTA, netdrop, RS485, listing, SD, audio results | modified | hardware, recorded values | uncommitted |

## Facts found
- Do not play LhongMarePing.show.yaml: it collides in Studio.
- Camera index 0 is the laptop camera (black on 2026-12-23); index 1 shows a phone-camera placeholder.

## Done
- OTA, network drop, RS485, paged listing, SD read-back 8/8, /moves integrity (see experiment records 2026-12-23).

## Next
1. When the camera shows both arms: single joints slowly, then show_{lp,en,mc,fcw}_s.yaml, the wc/fc/D4 sets, Studio saved sequences and the motion list in handoff/tasks/lab-day.md. Collision-check first, STOP + HOME at the end.

## Blocked
- A camera view of the robot (user). Without extra hardware or a person: TV by-eye items, ESP-NOW mesh (second board), far BRIO camera, gachapon board, speaker sound by ear.
