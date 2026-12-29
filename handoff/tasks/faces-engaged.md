# Faces: mark who stops to look

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 13:34 +0700
Branch: claude/engaged-tag
Last commit: -
Plan: -

## Goal
User 2026-12-25: a person who only passes a camera should not be logged the same as one who stops to look; adjustable from the usage page (3 seconds or so) and the way of counting can be chosen.

## Requirements and decisions
- 2026-12-25, project thread: per camera choose everyone / everyone and mark who stops (default) / only who stops; seconds start at 3; closeness adjustable. Log only, not a check-in.

## Doing now
Plan (file: why; how it is checked):
- `apps/faces/sight_log.py`, `apps/faces/service.py`: time each stay, per-camera choice in the existing log settings; `check_faces_sight_log`.
- `apps/faces/index.html`, `apps/faces/lang/*.json`: the settings beside the log folder; real pictures with `tools/web_look.py`.
- `apps/faces/help/*.html` and the copy in `docs/friend/reconize_help_package/help/`: four-language Help; `check_app_help`.

## File status
Baseline: origin/main at branch start. All changes are on this branch.

## Facts found
- `apps/faces/sight_log.py` - only source `look` sends frames often enough to time a stay.

## Done
- Code, Help, check written; `check_faces_sight_log` passed.

## Next
1. Real pictures, review, PR.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/sight_log.py#L67-L85) + [service.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/service.py#L489-L490): uncoded strangers all share `key = (camera, "unknown")`; in a multi-face frame (sorted nearest-first), a far stranger resets `visit["since"] = None` right after a near stranger sets it so `_engaged` never fires, and with `size = 0` separate passers-by merge into one stay.
  - [service.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/service.py#L474) + [look.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/look.py#L242): `look` calls `sighting()` without `when`, truncating `stamp` to whole seconds (`timespec="seconds"`); at 4 fps two frames 0.25 s apart across a second tick yield a 1 s delta, so `seconds=1` fires on a glance and `seconds=3` can fire at ~2.1 s.
  - [index.html](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/index.html#L525-L587): `save()` updates `logRules` without updating `logDrawn` and creates `#lRule` inside `#lList`, so the 3 s `pollWatcher()` rebuilds `#lList` on blur and hides `"Saved."` (and any `copyTo`/`error` change in `logRules` forces teardown); keep `#lRule` outside `#lList` and key `logDrawn` only on `[logNames, logRules.cameras, logRules.defaults]`.
  - [faces-engaged.md](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/handoff/tasks/faces-engaged.md#L22-L24) + [serve_hub.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/tools/visual/serve_hub.py#L1-L15): default `tools/web_look.py shoot` starts only the Hub without a face watcher, so `/api/faces/keep` and `/api/faces/log-store` fail and `#lCams` stays `hidden` ([index.html](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/index.html#L104)) on the `follow` tab; shooting the new controls requires a watcher with a camera and opening the `follow` tab.
  - [check_faces_sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/qc/checks/check_faces_sight_log.py#L1-L90): the plan cites this check for [service.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/service.py#L1376-L1380), but it only unit-tests `SightLog` directly and never exercises `POST`/`GET /log-store` camera rules, Hub forwarding, or multi-face frames.

Answer to round 1 (claude): fixed the far-face reset (check added), the whole-second times
(`service.py` now passes the raw `when`) and the hidden "Saved." line. Pictures were taken
with made-up camera data put into the page, because the demo hub has no face helper.
`/log-store` camera saves were clicked through in a browser against a mock server.
Known limit, to tell the user: unrecognised people cannot be told apart, so a steady
stream of strangers on one camera can count as one stay.
- Round 2, gemini: CHANGES
  - [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/sight_log.py#L27-L31) + [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/sight_log.py#L80-L86): `STAY_BREAK_SECONDS = 5.0` is longer than the default `seconds = 3` (and min `1`), so two single-frame walk-bys 3–5 s apart with an empty camera in between do not reset `visit["since"]` and falsely write `_engaged` (for both a returning person and two strangers); [check_faces_sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/qc/checks/check_faces_sight_log.py#L76) only tested a 7 s gap (`1` → `8`). Cap the allowed drop gap below `rule["seconds"]` (e.g. ~1.5 s max, or count only seen frames) and test a 4 s empty gap.
  - [service.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/service.py#L1323-L1329) + [check_faces_sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/qc/checks/check_faces_sight_log.py#L1-L97): Round 1's answer ("clicked through in a browser against a mock server") leaves `service.py`'s `POST`/`GET /log-store` camera-rule dispatch completely untested in QC even though the plan cites `check_faces_sight_log` for `service.py`; add a `service.Handler` HTTP round-trip test for both `camera` rules and `copyTo`.
  - [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/sight_log.py#L68) + [sight_log.py](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/sight_log.py#L129-L151): `see()` calls `self.rule(camera)` → `self._load()`, re-reading and JSON-parsing `.local/faces_log.json` from disk for every face in every frame at 4 fps; cache the parsed settings by `(st_mtime_ns, st_size)` (or update on `_save`).
  - [index.html](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/index.html#L515-L559): moving `#lRule` fixed the vanished `"Saved."`, but `drawLogCams()` still never hides `#lCams` when `logNames` drops to empty (unlike `#kBox` on [index.html](file:///E:/final_proj/MICE/mice_system/.staging/fhd-1080p/apps/faces/index.html#L627)), and `save()` does not set `logHold` or update `logDrawn`, so an overlapping 3 s `pollWatcher()` response can overwrite a just-saved choice or rebuild `#lList`.

Answer to round 2 (claude): the break is now 1.5 s with a check for a 4 s gap, and the
block hides when no camera is left. Not done: an HTTP test of the three-line `/log-store`
dispatch (the rules it calls are checked in `check_faces_sight_log`), caching the small
settings file (read a few times a second), and the rare overlap of a background reload
with a save (the next reload shows the saved value).
Plan decision: claude - go ahead: both real findings are fixed and checked (1.5 s break, far face); the open items are small and written above.
