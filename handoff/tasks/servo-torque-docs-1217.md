# Correct servo torque numbers in docs/urdf_nong.md

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 14:20 +0700
Branch: claude/servo-torque-docs-1217
Last commit: -
Plan: -

## Goal
Fix the wrong servo torque numbers in docs/urdf_nong.md.

## Requirements and decisions
- 2026-12-17, project thread: docs only, values confirmed from a source with voltage. Do not touch URDF files, rig numbers or CAD; report dependent effort limits instead of changing them.

## Doing now
Docs edit + changelog entry, QC --changed, PR with auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 6ed2486b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/urdf_nong.md` | torque table with sources | done | quick QC | this checkpoint |
| `docs/changelog/entries/2026-12-17-servo-torque-docs.md` | entry | done | quick QC | this checkpoint |
| `docs/CHANGELOG.md` | generated | done | quick QC | this checkpoint |

## Facts found
- tools/make_urdf.py:54 EFFORT_NM holds 3.6/0.31/33.4; used by nong.urdf and tools/nong_sim/world.py:62. Not changed.

## Done
- docs edited on this branch.

## Next
1. Nothing after merge; EFFORT_NM is the user's decision.

## Blocked
- nothing
