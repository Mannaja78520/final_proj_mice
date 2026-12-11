# Check Nong head/hand direction in SolidWorks (read-only) and finish shoulder screw notes

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Queue-reason: failover
Conversation: auto-202612111537
Lease-until: 2026-12-11 23:22 +0700
Status: doing
Updated: 2026-12-11 22:37 +0700
Branch: claude/handoff-shoulder-screw-head-1211
Last commit: -
Plan: -
Queue: auto
Tier: normal

## Goal
User (2026-12-11): "หัวมันกลับด้านอยู่นะกับมืออะ" (head and hands look reversed in the model). Earlier: can the shoulder hex screws of `nong_shoulder_assembly_head_A1201` be driven. SolidWorks is read-only: never save or edit originals.

## Doing now
Finishing handoff, QC, and PR update.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/shoulder-screw-head-check-1211.md` | head/hand direction + mates + status | done | QC PASS (70 passed, 0 failed) | this checkpoint |
| `docs/experiments/experiment-records.md` | 2026-12-11 shoulder screw CAD records | done | QC PASS (70 passed, 0 failed) | this checkpoint |
| `docs/changelog/entries/2026-12-11-shoulder-screw-head-check-1211.md` | changelog entry | done | QC PASS (70 passed, 0 failed) | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt changelog | done | QC PASS (70 passed, 0 failed) | this checkpoint |
| `docs/systems/agents.md` | rebuilt system map | done | QC PASS (70 passed, 0 failed) | this checkpoint |

## Facts found
- Model: `E:\final_proj\mice\model\01_12_2026_nangrum_full_head_by_Assembly\02_Shoulder_Robot\`, top `nong_assembly_one_piece_M4_shoulder_A1201.SLDASM` (SolidWorks shows it as having unsaved changes; the checks did not edit or save it).
- Method: win32com `GetActiveObject("SldWorks.Application")`, face tessellation, component Transform2 (p' = p @ R + T, metres), ray checks. CAD only, current pose, never tried on real parts.
- M3x25 `socket head cap screw_am-9` (shoulder upright): straight tool axis clear >= 180 mm; 2.5 mm L-key (long arm 56-80, short 18-20, assumed) inserts from above and turns 360 deg. Height needed up to ~80 mm (long arm down) or ~20 mm (short arm down).
- M3x25 head (dia 5.5) sits on the 673ZZ bearing (OD 6, inner ring ~3.8, approximate): head touches the outer ring. Suggested M3 shim washer 3x4x0.5. Thread engagement ~4 mm, no heatfit insert modelled. Mirror hole at head-frame x=+39 has no screw.
- Six tilted M3x16 (am-1..am-6, into the head part): head clearance above seated head 12.5-17.8 mm, straight insertion needs ~16 mm back-off, so 4 of 6 do not fit straight (suggest M3x12 or cavity >= 17 mm). Tool path blocked by `nong_body_middle_bar_v2` (~31-36 mm) and `body_bearing_holder` (~43 mm): tighten before attaching those.
- Head/hands direction (SolidWorks read-only, assembly mm, up = +Y):
  - `puppet_head_01_flat_M4_110_A1201-1` (`cx=1416.8, cz=1281.5, y=[936.3, 1023.7]`): centerline `|x-cx|<4` peaks at `+Z = +32.8` (`zmax=1314.3`) in 40-50% Y (nose) vs smooth `-Z = -39.9..-43.3` (`zmin=1238.2`) in 40-80% Y (back of head) and `+Z = +5.8` at 0-10% Y (under chin). Head faces **+Z**.
  - Facing **+Z** with **+Y** up => robot's **left is +X**, robot's **right is -X**.
  - `hand_smooth_3791patch_left_hand_A1201-1` is at `X=[1087.6, 1214.0]` (mean `1137.4`, `-279.4` from head = **-X**, robot's right arm `-1`), mated to `connect_base_part_elbow_straight_A1201-2` via `Coincident19`, `Concentric13` (`align=0`), `Concentric14` (`align=0`).
  - `hand_smooth_3791patch_right_hand_A1201-1` is at `X=[1644.1, 1769.1]` (mean `1720.0`, `+303.2` from head = **+X**, robot's left arm `-2`), mated to `connect_base_part_elbow_straight_A1201-2` via `Coincident20`, `Concentric16` (`align=1`), `Concentric17` (`align=1`).
  - `puppet_head_01_flat_M4_110_A1201-1` is mated to `M4_one_piece_bayonet_A1201-1` via `Lock2`, `Neutral_Level_Lock_2`.
  - Studio/URDF (`nong.urdf`: `+X` front, `+Y` left, `+Z` up; Studio `urdf_view.js`/`build_rig.js`: `+Z` front, `+X` robot left, `+Y` up) matches `+Z` front; cause is the SolidWorks assembly mates (hands are swapped between `-X` and `+X` relative to the `+Z`-facing head, or head is locked 180 deg relative to the hands).

## Done
- Screw and L-key results reported to the user in the project thread and logged in `docs/experiments/experiment-records.md`.
- Head face direction (`+Z`), hand positions (`left_hand` at `-X`, `right_hand` at `+X`), Studio/URDF front (`+Z`), and SolidWorks mates (`Coincident19/Concentric13/14`, `Coincident20/Concentric16/17`, `Lock2/Neutral_Level_Lock_2`) verified read-only.

## Next
- None.

## Blocked
- None.
