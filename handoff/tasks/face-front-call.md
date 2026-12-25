# Call only the front-most person; invite line for unregistered faces

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 13:16 +0700
Branch: claude/face-front-1225
Last commit: -
Plan: -

## Goal
"เอาแบบตั้งได้ / ถ้าไม่ลงทะเบียนให้บอกว่ากรุณาไปลงทะเบียนไม่ก็ไปตั้งคำแล้วก็พูดตามคำที่ตั้งได้ ... โชว์ขึ้นตรงที่หน้าจอด้วย": call only the front-most person, settable; unregistered people get the set words, spoken and shown on screen.

## Requirements and decisions
- 2026-12-25, owner in the project thread: pick one front-most face among all faces (known or not) that is close enough and near the middle; on/off, minimum size and middle width are settable by the admin.
- 2026-12-25: unregistered front person: no name; say the "please register" words, or the words the admin typed; the same words show on screen; no repeat on every look (settable wait).
- 2026-12-25: facing direction only if the face app gives it (it does not: not built).

## Doing now
Plan (file: why; how it is checked):
- `apps/faces/friend_api.py`: `front(faces, cfg)` picks one face. Boxes are 0-1 (Face_Regonize look.py); no box or a box in pixels = cannot judge, behaviour as before.
- `apps/faces/service.py`: greet only whoever newly comes to the front; `/present` gets `front`; history and counts unchanged.
- `apps/faces/look.py`: the camera-look path ignores what `sighting()` returns, so our own camera never greets today; hand the result to `state.greet()` (greeting still needs the admin's switch and a set-up camera).
- `apps/faces/rules.py`, `apps/faces/rules.json`: `front` setting and its checks; shipped stranger words ask to register.
- `apps/faces/index.html`, `apps/faces/lang/*.json`, `apps/faces/help/*.html`: the three settings, four languages.
- `apps/voice/face_link.py`: call only `front` when the watcher judged one.
- `apps/tv/index.html`, `apps/tv/lang/*.json`, `apps/tv/help/*`: caption with what the face watcher says (login already needed for `/api/speak`).
- `qc/checks/check_faces_front.py`: selection rules, front changes, `/present`, Voice naming, settings refused when out of range.
- changelog entry, `docs/systems/*.md` by the tool, `docs/systems.json` for the new check.

Reuse: the stranger wait is the existing `strangerCooldownSeconds`; the custom words are the existing "somebody it does not know" boxes.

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
