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

Changes after review round 1 (these replace the lines above where they differ):
- `main_python/hub_speak.py`: a line keeps a `source` word from the sender (up to 40 letters) and `/api/speak` shows it; `apps/faces/rules.py` sends `source: faces`; the TV filters on that, not on `from` (the Hub overwrites `from`). The TV must be logged in; the page says so.
- `apps/faces/service.py`: the front greeting is made from the front face itself, so somebody already seen at the back is still greeted when they step forward (not through `fresh` or `accept()` dedupe; the Greeter's own wait still applies). Their live feed has no boxes: while our look is judging that camera, feed greetings for it are dropped. Cross-origin `/present` strips `front` like `people`.
- `apps/voice/face_link.py`: the direct look path (`identify`) uses the same pick; a `front` key in `/present`, even empty, means no fallback to the other people.
- `docs/friend/reconize_help_package/help/*`: byte-for-byte copy of the Faces Help.
- Pull request body: `Cross-app reason:` and ``Part of `face-front-call`.`` (one feature across Faces, Voice and TV; splitting would ship half of it).
- Check also covers: `look.py` greets, `front` stripped across origins, `source` kept by the Hub, the TV caption in a browser.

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

## Plan review
- Round 1, gemini: CHANGES
  - TV caption assumption wrong**: [hub_api_speak.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/main_python/hub_api_speak.py#L51-L52) and [hub_speak.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/main_python/hub_speak.py#L277) overwrite `"from": "the face watcher"` ([rules.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/rules.py#L213)) with `"a program on this PC"`, so `GET /api/speak` cannot filter face-watcher lines (and returns 401 on a logged-out TV; [hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/main_python/hub_auth.py#L90)).
  - Missed Help mirror (`check_app_help` fails)**: [check_app_help.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_app_help.py#L155-L163) requires `docs/friend/reconize_help_package/help/` to match `apps/faces/help/` byte-for-byte, which the plan omits.
  - Multi-app PR gate (`check_one_app_per_pr` fails)**: touching `apps/faces/`, `apps/voice/`, and `apps/tv/` in one PR fails [check_one_app_per_pr.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_one_app_per_pr.py#L12-L27) unless split per app or given `Cross-app reason: ...` plus `Part of \`<existing-parent>\`.` or a `batch` label.
  - Background-to-front person suppressed in `service.py`**: someone already seen in the background is inside `sc["last"]` (`holdSeconds`) and `self.recent` (`dedupeSeconds=20s`) in [service.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/service.py#L322-L422), so stepping to the front yields no greeting unless front-change greeting bypasses both `fresh` and `accept()` dedupe.
  - CORS leak on `/present`**: `Handler.do_GET("/present")` strips `box`/extra fields only from `res["people"]` under `if cors:` ([service.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/service.py#L1091-L1096)); adding `res["front"]` without stripping/sanitizing it there leaks face boxes to cross-origin callers.
  - Missed Voice path & fallback trap**: [face_link.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/voice/face_link.py#L421-L432) `identify()` calls `friend_api.look()` directly and names all known faces (bypassing `front`), and `_query_faces_service()` needs an explicit judged flag so `front: null` or an unknown front face returns `""` instead of falling back to background `people`.
  - Missing tests**: `qc/checks/check_faces_front.py` omits coverage for `look.py` invoking `state.greet()`, the TV caption UI, and `/present` CORS stripping of `front`.

Answers (claude, 2026-12-25): all seven points checked in the code and accepted; see the list above.
