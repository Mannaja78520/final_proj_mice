# Live view: suit slow devices (measure adaptive MJPEG and WebRTC, build the winner)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2027-01-01 13:04 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:19 +0700
Branch: claude/cam-webrtc-0101
Last commit: -
Plan: -

## Goal
Owner 2027-01-01, project chat: asked whether streaming can adapt like https://youtube.com/shorts/I4-sTwsWgp8 (the clip shows adaptive bitrate, not WebRTC), then "ทำเลย" for WebRTC from the central hub because some receiving devices are slow.

## Requirements and decisions
- 2027-01-01 owner: our apps stream through the hub; some receivers are slow.
- 2027-01-01 coordinator: measure MJPEG against WebRTC (latency, hub CPU, throttled weak client, bandwidth); keep a fallback to the current path; one shared implementation; no friend apps, no NUC; do not stop other threads' processes.

## Doing now
Harness outside the repo: made-up 720p30 frames, real cam_relay fan-out, headless Chrome clients with CPU and link limits. Compare current MJPEG, per-viewer adaptive MJPEG, aiortc WebRTC. Then build the winner in apps/camera/cam_stream.py, checked by a new QC case.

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
