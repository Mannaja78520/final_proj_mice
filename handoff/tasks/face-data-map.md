# Read-only: map how apps get face-recognition data

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue: auto
Tier: normal
Kind: project
Conversation: send-202612220028
Lease-until: 2026-12-22 01:13 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 00:28 +0700
Branch: claude/face-data-map
Last commit: -
Plan: -

## Goal
READ-ONLY. User asked (2026-12-22, project chat): "do the other apps get face data through our MICE Hub (the face part)?"
Map how every app (voice, tv, camera, gacha, game, faces, Photobooth) gets face-recognition data: through the Hub
(cam_relay, proxy, /api/look, config/partners.json) or directly from apps/faces (port 8769) / Face_Regonize.

## Requirements and decisions
- 2026-12-22, project chat: Gemini does this work because Claude quota is nearly used up.
- No code edits. No push to friend repos. Do not start, stop or change running apps.
- Deliverable: a Thai report in docs/ (file name face_data_flow.md) with a Mermaid or text who-talks-to-whom diagram,
  file:line for each edge, each edge marked verified-in-code or inferred, and a first-line yes/no/partly answer.
  Normal PR from this branch.

## Doing now
Waiting for dispatch.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/face-data-map.md` | task file | done | not run | this checkpoint |

## Facts found
- none yet

## Done
- nothing yet

## Next
1. `python tools/systems.py find face`, then follow each app's face calls; write the report.

## Blocked
nothing
