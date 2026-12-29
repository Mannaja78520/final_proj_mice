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
| `apps/faces/friend_api.py, service.py, look.py` | pick one front face; greet only that one; our camera now greets | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `apps/faces/rules.py, rules.json` | front setting, checks, shipped words | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `apps/faces/index.html, lang/*, help/*, docs/friend/reconize_help_package/help/*` | settings and help, four languages | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `apps/voice/face_link.py` | names only the front person | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `main_python/hub_speak.py` | keeps the sender word source | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `apps/tv/index.html, lang/*, help/*` | shows the words on screen | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `qc/checks/check_faces_front.py` | new checks | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |
| `docs/changelog, docs/CHANGELOG.md, docs/systems*` | change log and system map | changed | check_faces_front 24/24; face checks passed; changed QC on this branch, after merging main | this checkpoint |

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
- Round 2, gemini: CHANGES
  - Local `check_one_app_per_pr` fails on PR-body-only exception**: [check_one_app_per_pr.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_one_app_per_pr.py#L30-L69) only reads `GITHUB_EVENT_PATH` on CI; locally it checks `handoff/tasks/` and `docs/changelog/entries/`, so `Cross-app reason:` and `Part of \`face-front-call\`.` must also be in the task or changelog file.
  - Missed boxless `poll_once()` greeting path**: [service.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/service.py#L766-L789) (`_poll_cursor`) and `watch()` ([service.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/service.py#L1431-L1434)) pass boxless history rows with `hasCamera: True` (`config/partners.json` `poll.hasCamera`) to `state.greet()`; dropping only live-feed (`arrive_ws`) greetings still lets `poll_once()` greet background faces on judged cameras.
  - `front(faces, cfg)` return shape is ambiguous**: returning only `face | None` cannot separate "judged: nobody in front" (set `"front": None`, no Voice fallback, no greeting) from "cannot judge: off / missing or pixel boxes" (omit `"front"`, keep old behaviour); return `(judged, face)`.
  - Front greeting bypassing `accept()` loses `hasCamera`**: [service.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/service.py#L322) sets `hasCamera = self.real_camera(camera)` inside `accept()`, and [rules.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/faces/rules.py#L155-L157) drops events without it; the front event must set `hasCamera: self.real_camera(camera)` explicitly.
  - TV caption traps (`mode-stage`, 401 polling, short lines)**: [index.html](file:///E:/final_proj/MICE/mice_system/.staging/face-front/apps/tv/index.html#L201-L205) hides `#cardSpeech` in `mode-stage` (place caption outside it), [check_tv_remote.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_tv_remote.py#L54-L90) runs logged out so `/api/speak` polling must gate on `MICELogin.authed()`/`mice-auth` to avoid 401 errors, and idle `poll()` (1.5 s) needs `recent` (non-skipped, short `age`) alongside `now` ([hub_speak.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/main_python/hub_speak.py#L242-L250)) or short greetings vanish unread.
  - Unspecified shipped `front` defaults & `check_friend_api` risk**: plan omits whether `front` ships on/off, default thresholds, and how `face_link.py` `identify()` reads `rules.json`; [check_friend_api.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_friend_api.py#L486-L536) runs real Voice against shipped `rules.json` with [fake_friend.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/lib/fake_friend.py#L47-L51) (`box` width `0.14`, height `0.25`), so shipping `front.on: true` with width `minSize > 0.14` breaks it.
  - Missing mandatory web-gate outputs**: editing `apps/faces/index.html` and `apps/tv/index.html` requires `Web skills:` + `Web proof:` ([check_web_skills.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_web_skills.py#L124-L149)) and a reviewed `tools/web_look.py` record in `docs/changelog/looks/<branch>.json` ([check_web_look.py](file:///E:/final_proj/MICE/mice_system/.staging/face-front/qc/checks/check_web_look.py#L213-L218)).

Answers to round 2 (claude, 2026-12-25), all accepted:
- While the camera look is judging a camera, greetings for it from their live feed AND their history poll are dropped (`State.greet`).
- `front(faces, cfg)` returns `(judged, face)`; `/present` has `front` only when judged. The front greeting sets `hasCamera` itself.
- TV: the caption sits outside the hidden speech card, asks only when logged in, and reads `now` plus recent lines that were not skipped.
- Shipped `front`: on, smallest face 0.15 of the picture height (about 2 m), middle 0.6 of the width. It only narrows who is named; greeting itself stays off by default. `check_friend_api` must stay green with it.
- Web skills and `tools/web_look.py` record for the Faces and TV pages.

Cross-app reason: one rule, "call only the front person", has to hold in the face watcher, the Voice app and the TV caption; half of it would still call the wrong person.

Part of `face-front-call`.
Plan decision: claude - build the plan above with every round 1 and round 2 finding taken in (answers above); the reviewer had no open disagreement left to argue after two rounds.
