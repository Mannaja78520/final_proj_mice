# Voice: shorter wait for a new spoken answer

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2027-01-02 05:17 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 04:32 +0700
Branch: claude/voice-speed2
Last commit: -
Plan: -

## Goal
The user (2027-01-02, project thread): "เร่งอย่างอื่นของ voice ได้อยู่ไหม" - is there more of the Voice app that can be made faster, after PR #816 cut the wait after speech ends. Target named in the reply: the wait for a new spoken answer (1.73 s through the app, experiment record 2026-12-26).

## Requirements and decisions
- 2027-01-02 (coordinator note, project thread): avoid heavy disk or CPU load, the laptop ran hot during the camera work.
- 2026-12-26 (user): the voice must not get worse; the user judges a changed sound by ear.

## Objections
Checked `apps/voice/tts_omni/server.py` and the record "2026-12-26 Voice: OmniVoice as the app's default voice": the 1.73 s is one old number and the 1.1 s on top of the helper's 0.5-0.65 s is not explained. Nothing is changed before it is measured again. Fewer diffusion steps would be faster but changes the sound, so it is not done without the user's ear.

## Doing now
Measured (record "2027-01-02 Voice: where the wait for a new spoken answer goes"): generation is near its floor without changing the sound; the real wait is the helper load (40-74 s). Change: `Speaker.wake_voice` called at Voice start and on /preload. Next: checker, changed QC, PR.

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
