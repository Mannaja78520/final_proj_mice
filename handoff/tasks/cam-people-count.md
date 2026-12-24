# Camera page shows registered and unknown faces

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:57 +0700
Branch: claude/cam-people
Last commit: 647c5849
Plan: -

## Goal
The camera page shows, per camera, how many registered and unregistered people are there now, with names or codenames ("ทำได้ไหมเอาดึงมาด้วย แล้วก็โค้ดเนมอะไรชื่ออะไร", user 2026-12-24).

## Requirements and decisions
- 2026-12-24, user (project thread): the camera view shows registered and not registered people for that camera, with names or codenames, pulled from face recognition. The user agreed it does no scanning of its own and the picture still shows when face recognition is off.
- 2026-12-24, coordinator: names and codenames for logged-in staff only.
- Trade-off (2026-12-25, confirmed by the user, see above): only registered people get a codename. An unregistered person is counted only, because their codename needs a second picture sent to identify, which also records a visit.
- 2026-12-25 02:42 +07, user (project thread): the camera page shows names for registered people only, others are counted; ship the finished part now.
- 2026-12-25, user: later registration should put the real name on earlier sightings, with a codename/name switch (not a database rewrite). That belongs to the visitors work in the face app, not this task.

## Doing now
Two PRs, one app each: claude/cam-people-faces (watcher and hub answer), then claude/cam-people (camera page).
Deliver by PR. Files: main_python/hub_api_faces.py, main_python/hub_api_cameras.py, apps/camera/app.js, apps/camera/style.css, apps/camera/index.html, apps/camera/lang/th.json, apps/camera/lang/ja.json, apps/camera/lang/zh.json, apps/camera/help/en.html, apps/camera/help/th.html, apps/camera/help/ja.html, apps/camera/help/zh.html, apps/faces/service.py, apps/faces/friend_api.py, config/partners.json, qc/lib/fake_friend.py, main_python/api_index.json, docs/HUB_API.md, qc/checks/check_camera_people.py, docs/systems/ (rebuilt), docs/experiments/experiment-records.md, docs/CHANGELOG.md.
How it is checked: qc/checks/check_camera_people.py, qc --changed, pictures in docs/changelog/looks/cam-people.json.
Approach: the hub asks the watcher /present for that camera; names only for logged-in staff. No picture is sent a second time: codenames come from their read-only list GET /api/visitors (matched by name), so only registered people have one; unregistered faces are counted. Their app off reads as "not running". One request per card every 5 s is kept (few cameras, local, cheap), no bulk route.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/hub_api_faces.py` | people_at(): counts for all, names and codenames for logged-in staff | done | qc --changed | this checkpoint |
| `main_python/hub_api_cameras.py` | GET /api/cameras/people | done | qc --changed | this checkpoint |
| `apps/faces/service.py` | looking flag; codename list, no second scan | done | qc --changed | this checkpoint |
| `apps/faces/friend_api.py` | read their visitor list | done | qc --changed | this checkpoint |
| `config/partners.json` | ask "visitors" | done | qc --changed | this checkpoint |
| `apps/camera/app.js, style.css, index.html` | people line on each card | done | qc --changed | this checkpoint |
| `apps/camera/lang/{th,ja,zh}.json, help/{en,th,ja,zh}.html` | four languages | done | qc --changed | this checkpoint |
| `qc/checks/check_camera_people.py, qc/lib/fake_friend.py` | new check, 15 ok | done | qc --changed | this checkpoint |
| `main_python/api_index.json, docs/HUB_API.md, docs/systems/` | rebuilt | done | qc --changed | this checkpoint |
| `docs/experiments/experiment-records.md` | 30.1 fps real camera record | done | qc --changed | this checkpoint |
| `docs/changelog/entries, docs/changelog/looks/cam-people.json, docs/CHANGELOG.md` | change log and web proof | done | qc --changed | this checkpoint |

## Facts found
- `/api/faces/present` (main_python/hub_api_faces.py) proxies the face watcher `/present` and shows no login check there; names must be filtered on the server for people who are not logged in.
- apps/faces/service.py `present()` returns facesNow, unknownNow, people (who, callAs), looking; `?codenames=1` adds {who: codename} from their visitor list. `codename=1` sends a picture to identify: the page never uses it.
- `/api/room` (main_python/hub_api_apps.py) is the login rule to copy: self.logged_in().
- Camera page card and face switch: apps/camera/index.html around the "Recognise faces with this camera" checkbox. Map camera dev id to the watcher camera name before asking.

## Done
- Code, Help, four languages, check and pictures done on claude/cam-people (2026-12-24/25). Not yet seen with the real face app and a real person.

## Next
1. Add a hub answer for one camera: counts for everyone, names and codenames only when logged in (same source as Command room, no scanning of its own).
2. Show it on the camera card; facereg off leaves the picture as it is. Four languages, Help, change log, QC, PR.

## Blocked
- Nothing.

## Plan review
- Round 1, gemini: CHANGES
  - Wrong assumption ("no extra scan")**: [hub_api_faces.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/main_python/hub_api_faces.py#L66-L70) sends `codename=1` on every 5 s poll from [app.js](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/apps/camera/app.js#L125); [service.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/apps/faces/service.py#L974-L977) runs `state.visitors()` → `friend_api.identify()`, POSTing a JPEG to Reconize `/api/visitors/identify` every 5 s per card (even with 0 faces, since [look.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/apps/faces/look.py#L231) updates `lk.last` on every `ok`), violating the no-second-scan agreement and [friend_api.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/apps/faces/friend_api.py#L163-L168).
  - False "0 people" when Reconize is down**: [service.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/apps/faces/service.py#L542-L546) returns `from: "look", facesNow: 0` whenever `camera in ours` even if `lk.status["state"]` is `off`/`no login`/`busy`, so `people_at()` reports `watching: True, known: 0, unknown: 0` instead of "Face recognition is not running".
  - Missing test**: [cam-people-count.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/handoff/tasks/cam-people-count.md#L23-L24) claims `qc/checks/check_camera_people.py` is done, but that file does not exist; `/api/cameras/people`, `people_at()`, guest filtering, and `peopleHtml()` have no QC check.
  - Missed generated files (`check_api_index` fails)**: [hub_api_cameras.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/main_python/hub_api_cameras.py#L113) adds `GET /api/cameras/people`, but [api_index.json](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/main_python/api_index.json#L58-L120) and [HUB_API.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/docs/HUB_API.md#L25-L33) were not rebuilt (`python tools/api_index.py`).
  - Simpler way**: [app.js](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/apps/camera/app.js#L346-L359) polls per card (`2N` watcher calls per 5 s); one bulk `/api/cameras/people` call plus watcher-side codename caching per frame (only when `facesNow > 0`, or on demand) removes `2N` polling and repeated `identify` scans.
  - Task drift**: [cam-people-count.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/handoff/tasks/cam-people-count.md#L18-L58) still has an unfilled `## File status` template, a duplicated `## Requirements and decisions` heading, and lists untouched [experiment-records.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-people/docs/experiments/experiment-records.md).
- Answer to round 1: identify polling removed (codename list instead); "looking" flag added; check_camera_people.py written (15 ok); api index rebuilt; bulk route not added (reason in Doing now); task file tidied. experiment-records.md was changed in commit 86f1ec49.
- Round 2, claude: CHANGES
  - 1. Scope cut not approved by user. User asked "โค้ดเนมอะไรชื่ออะไร". Reconize gives strangers a codename too: `qc/lib/fake_friend.py:66` has `Blue-Fox-001` with `name: None`. This plan shows codenames only for registered people and only counts strangers. User agreed to "no scanning", not to "strangers have no codename". Record that trade-off as a user decision, or ask the user first.
  - 2. Wrong camera possible. `main_python/hub_api_faces.py:79` tries the card's `name` even when `look.cameras` gives that watcher name to a different `dev`. So a webcam named "Front" shows the counts of the real "Front" camera. Skip any name that `fixed` gives to another dev.
  - 3. Missing test. In `check_camera_people.py:84-87`, `registry.load` always returns `{}`. So the dev→name mapping at `hub_api_faces.py:67-79` is never tested: fixed cameras, the `pc:` first-webcam rule, and the clash in point 2.
  - 4. Missing test. The route `/api/cameras/people` (`hub_api_cameras.py:119-123`) is never called. Nothing tests that a request with no `dev` is refused, or that `logged_in()` from a real request sets `named`.
  - 5. Stale fact in task file. "Facts found" still says `?codename=1` (identify). The code now uses `?codenames=1` (list). The next reader may wire back the second-scan path.
  - 6. Simpler way: `people_at` asks the watcher twice per card every 5 s. The first `/present` call only gets the camera list. The `/present?camera=` answer already holds `cameras` (`service.py:521`), so one call is enough.
  - (a fresh chat of the writer's own AI: no other one was free)


- Answer to round 2 (2026-12-25): 2 fixed (a name faces.json gives another camera is skipped); 3 and 4 tested in check_camera_people; 5 corrected; 1 recorded above and told to the user; 6 declined: the watched list is a cheap local call and the camera name must be chosen before asking for one camera.
Plan decision: man - names for registered people only and ship the finished part now (user message 2026-12-25 02:42 +07).
