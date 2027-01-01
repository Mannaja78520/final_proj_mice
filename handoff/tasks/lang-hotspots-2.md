# Move grey-bar check and pose smoothing maths to C (numpy)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2027-01-01 22:27 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 21:42 +0700
Branch: claude/lang-hotspots-2
Last commit: -
Plan: -

## Goal
User 2027-01-01 (relayed 13:56Z): port the MICE slow parts to C/C++/Rust now, measured before and after, without colliding with the camera stream and grey-bar threads. Continues lang-hotspots (PR 788, WAV).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
1. `apps/camera/cam_relay.py` grey_lines: the Python mask and run search on numpy (C), Python fallback, same answer. Check: `qc/checks/check_camera_hub.py` compares both. Only this function (the stream code is another task's).
2. `main_python/motion_smooth.py` vias: the sample loops of `_bad` and `move_jerk` on numpy, Python fallback, same speeds. Check: `qc/checks/check_motion_smooth.py` compares both on made-up dances. The JS twin does not change.
Keep each only if the measured time drops. numpy is already in requirements.txt, so no compiler or new install step.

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
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
