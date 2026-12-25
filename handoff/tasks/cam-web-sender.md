# Another computer's browser sends its camera to the hub

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude-thread-camweb
Kind: project
Conversation: camweb-1225
Lease-until: 2026-12-25 14:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 13:23 +0700
Branch: claude/cam-web-sender
Last commit: -
Plan: -

## Goal
ทำให้ใช้กล้องจากเครื่องที่เข้ามาในเว็บได้ (LAN เดียวกัน): another computer's browser sends its camera to the hub; watch it and who is in it from other devices, local only.

## Requirements and decisions
- 2026-12-25, user (project thread): as above, like the phone camera, a notebook left in place.
- 2026-12-25, coordinator: HTTPS needed for the browser camera; login to see the picture and names; LAN only; reuse the camera app; do not restart the Hub without checking; no phone camera in tests.
- Choice by claude: self-signed HTTPS on port 8443, sender login = hub login, web camera appears in the camera list as web:<id>.

## Doing now
apps/camera/cam_web.py + send.html, hub_https.py, cam_sources/cam_stream/hub_api_cameras/hub_auth, qc check, help, changelog.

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
