# Voice page waits 10 s for the face app that is off

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: 49d1bb94-f304-4329-be0f-cda5fd6d108e
Lease-until: 2026-12-31 20:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 19:41 +0700
Branch: claude/voice-camera-wait-1231
Last commit: -
Plan: -

## Goal
Owner (2026-12-31, project thread): make our apps fast as well as pretty. Measured: the Voice page's camera question took 9.75 s with the face app off.

## Requirements and decisions
- 2026-12-31 owner: only our own apps; fast and easy to edit (project thread).

## Doing now
apps/voice/face_link.py: test whether a loopback app listens (0.3 s) before asking it. Check: qc/checks/check_voice_view.py.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/face_link.py` | fast check before asking local apps | pending | voice checks pass | uncommitted |
| `qc/checks/check_voice_view.py` | test for the fast check | pending | pass | uncommitted |
| `docs/changelog/entries/2026-12-31-voice-camera-wait.md` | change log | pending | check_changelog | uncommitted |
| `docs/CHANGELOG.md` | generated | pending | check_changelog | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- A refused connect to a closed localhost port takes about 2 s on this Windows.


## Done
- Camera question 9.75 s -> 1.3 s with face app and watcher off (in-process timing, 2 runs each).


## Next
1. Merge the PR.


## Blocked
- nothing

