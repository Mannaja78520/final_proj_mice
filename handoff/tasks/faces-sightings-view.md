# Who was seen tab, face picture fix, and fewer wrong sighting records

Owner:
Status: doing
Branch: claude/faces-sightings-view
Plan: faces-sightings-view
Updated: 2026-12-25 18:40 +0700
Last commit: 0d7b584e

## Goal
The user could not see the saved sightings in the app, the face pictures were broken, and the sighting log
held records that were only the back of a head (user 2026-12-25).

## Requirements and decisions
- Face features (boxes, names, engaged tag, saved pictures) belong in the face app (user, 24-25 Dec).

## Doing now
apps/faces/sight_log.py and service.py and main_python/hub_api_faces.py: serve the newest sightings and their
pictures (hub sign-in only). apps/faces/index.html and apps/faces/lang: the Who was seen tab and the same-host
frame. apps/faces/friend_api.py and config/partners.json: drop an unnamed face under 0.65 detector confidence;
sight_log.py: no "unknown" record on the spot a name was just written. apps/faces/help/ and apps/faces/lang/ (all four languages),
docs/friend/reconize_help_package/help/: say so. Check: qc/checks/check_faces_sight_log.py.

## Next
1. QC green, PR, auto-merge.
2. Mirror toggle per camera at the source picture; camera watch page delay (own branches).

## Plan review
- Round 1, gemini: CHANGES
  - 1. Missed generated API index: [hub_api_faces.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/main_python/hub_api_faces.py#L272-L286) adds `/api/faces/sightings` and `/api/faces/sightings/picture`, but [HUB_API.md](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/docs/HUB_API.md#L53-L62) (and `main_python/api_index.json`) do not list them, so [check_api_index.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/qc/checks/check_api_index.py#L28-L31) will fail until `tools/api_index.py` is run.
  - 2. Origin split in [index.html](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/index.html#L78) & [index.html](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/index.html#L256-L271): `showFrame()` rewrites the iframe to `127.0.0.1:5173`, but `Open Reconize` (`recon.open('open', this)` via [MICE-ui.js](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/shared/web/MICE-ui.js#L684-L691)) still opens `http://localhost:5173/`, so logging in via that tab puts Reconize's cookie/session on a different origin from the iframe.
  - 3. Missing HTTP/auth tests in [check_faces_sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/qc/checks/check_faces_sight_log.py#L110-L112): it only counts `if not self.logged_in():` in source text and never calls `/sightings`, `/sightings/picture` (including `_rebound`), or `/api/faces/sightings*` over HTTP for logged-out 403/`hidden`, logged-in JPEG bytes, and 404.
  - 4. Layout shift and pixel-box clamping in [index.html](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/index.html#L286-L296): `img.onload` mutates `.shot` `aspectRatio` from `16/9` to `naturalWidth/naturalHeight` after lazy load (shifting 4:3 webcam grids), and non-normalized boxes (`> 1.5`) clamp into a corner dot instead of being skipped as in `friend_api.front()`.
  - 5. Unbounded `self._named` in [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/sight_log.py#L72-L95): unlike `self._last` (capped at 2000 on L111), `self._named` is never pruned and is linearly scanned on every unknown face at 4 fps; dropping entries older than `SAME_SPOT_SECONDS` avoids both.
  - 6. Incomplete changelog in [CHANGELOG.md](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/docs/CHANGELOG.md#L32-L35): the entry omits the `minSure: 0.65` confidence filter and same-spot unknown suppression added in [friend_api.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/friend_api.py#L174-L183) and [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/sight_log.py#L89-L95).

Answers to round 1 (claude, 2026-12-25). Wrong idea first: naming files in the
plan was enough for check_plan_first. Real error: "large or risky change (11
files): no other AI has read the plan".
1. Fixed: tools/api_index.py run.
2. Fixed: the Open tab now uses the same host name as the frame.
3. Fixed: the check calls the real watcher and hub signed out and signed in (48 ok).
4. Fixed: card stays 16:9, picture and outline fit inside; pixel boxes skipped.
5. Fixed: old named spots are dropped.
6. No change: the filter has its own change-log entry (faces-unsure-boxes).
- Round 2, gemini: APPROVE
  - All Round 1 items are verified fixed in the code:
  - [HUB_API.md](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/docs/HUB_API.md#L59-L60) and [api_index.json](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/main_python/api_index.json#L282-L298) now list `/api/faces/sightings` and `/api/faces/sightings/picture`.
  - [index.html](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/index.html#L267-L274) wraps `recon.door` with `sameSite()`, aligning the opened tab and iframe host; `.shot` keeps a fixed `16/9` aspect ratio with `.fit` inside and skips pixel boxes (`> 1.5`).
  - [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/apps/faces/sight_log.py#L89-L95) prunes stale `self._named` entries past `SAME_SPOT_SECONDS`.
  - [check_faces_sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/qc/checks/check_faces_sight_log.py#L154-L188) exercises the real watcher and hub over HTTP signed out and signed in, and [CHANGELOG.md](file:///E:/final_proj/MICE/mice_system/.staging/faces-view/docs/CHANGELOG.md#L135-L139) covers the confidence filter and same-spot suppression in its own entry.
  - All four language packs and both Help directories match with no new >80% defects found.
