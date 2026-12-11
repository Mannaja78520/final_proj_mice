# Check Nong head/hand direction in SolidWorks (read-only) and finish shoulder screw notes

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: 286dbb8c-e0f1-4423-ac38-ab2af56ca641
Lease-until: 2026-12-11 22:04 +0700
Status: doing
Updated: 2026-12-11 21:19 +0700
Branch: claude/handoff-shoulder-screw-head-1211
Last commit: -
Plan: -
Queue: auto
Tier: normal

## Goal
User (2026-12-11): "หัวมันกลับด้านอยู่นะกับมืออะ" (head and hands look reversed in the model). Earlier: can the shoulder hex screws of `nong_shoulder_assembly_head_A1201` be driven. SolidWorks is read-only: never save or edit originals.

## Doing now
Nothing. Thread stopped on the user's order ("ปิดทั้งหมดให้หน่อยจะย้ายที่", 2026-12-11).

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/shoulder-screw-head-check-1211.md` | handoff notes | done | not run | this checkpoint |

## Facts found
- Model: `E:\final_proj\mice\model\01_12_2026_nangrum_full_head_by_Assembly\02_Shoulder_Robot\`, top `nong_assembly_one_piece_M4_shoulder_A1201.SLDASM` (SolidWorks shows it as having unsaved changes; the checks did not edit or save it).
- Method: win32com `GetActiveObject("SldWorks.Application")`, face tessellation, component Transform2 (p' = p @ R + T, metres), ray checks. CAD only, current pose, never tried on real parts.
- M3x25 `socket head cap screw_am-9` (shoulder upright): straight tool axis clear >= 180 mm; 2.5 mm L-key (long arm 56-80, short 18-20, assumed) inserts from above and turns 360 deg. Height needed up to ~80 mm (long arm down) or ~20 mm (short arm down).
- M3x25 head (dia 5.5) sits on the 673ZZ bearing (OD 6, inner ring ~3.8, approximate): head touches the outer ring. Suggested M3 shim washer 3x4x0.5. Thread engagement ~4 mm, no heatfit insert modelled. Mirror hole at head-frame x=+39 has no screw.
- Six tilted M3x16 (am-1..am-6, into the head part): head clearance above seated head 12.5-17.8 mm, straight insertion needs ~16 mm back-off, so 4 of 6 do not fit straight (suggest M3x12 or cavity >= 17 mm). Tool path blocked by `nong_body_middle_bar_v2` (~31-36 mm) and `body_bearing_holder` (~43 mm): tighten before attaching those.
- Head/hands direction: NOT analysed. Assembly-mm centroids, up = +Y: puppet_head_01_flat_m4_110_a1201-1 [1417,976,1282]; nong_shoulder_assembly_head [1411,865,1268]; left_hand part [1137,666,1223]; right_hand part [1720,689,1246]. Unverified hint only: if the face points +Z, robot's left is +X and the "left_hand" part would be on the robot's right.

## Done
- Screw and L-key results reported to the user in the project thread.

## Next
1. Find the face direction from the puppet head mesh (nose), compare with each hand's side and thumb, and with Studio/URDF front. Say whether SolidWorks mates or Studio mapping cause it, and name the mate to fix. Answer in Thai, short, with direction numbers.
2. Add the screw measurements above to `docs/experiments/experiment-records.md`.

## Blocked
- Needs SolidWorks open with the top assembly on this PC.
