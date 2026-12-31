# Show who is using each camera on click

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Priority: urgent
Queue-reason: repair_pr
Late: missed 2026-12-29 14:50: Backend viewer tracking already committed at e82078ace8e1; finishing UI, QC, web_look and PR (was left: Implement viewer tracking, clickable Camera UI, 4-lang strings, QC and PR) / missed 2026-12-31 19:20: code and viewer check are done; only verification remains (was left: Frontend viewer details UI, watch.html who=window, 4-lang + Help, QC check, changelog, web_look, PR) / missed 2027-01-01 00:55: plan review round 2 found real points that needed fixes (was left: changed QC, web_look, independent review, PR) / missed 2027-01-01 03:15: code and changed QC done; review not started yet (was left: QC, commit, independent review of the diff, PR)
Queue: auto
Tier: architect
ETA: 2027-01-01 06:00
Left: independent review by AI Watch, then ready, GitHub quick-qc/full-qc, squash merge
ETA-why: code and changed QC done; review not started yet
Kind: project
Conversation: auto-20270101044701
Lease-until: 2027-01-01 05:32 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 04:47 +0700
Branch: gemini/camera-viewer-details
Last commit: ccb71ae0
Plan: -

## Goal
In the MICE Cameras page (`apps/camera/`), make the `In use right now: <N>` indicator clickable so the user can see which clients/features are currently using that camera (e.g. Cameras page live view, Separate window, Face recognition, Virtual camera, Photobooth, Web browser, Other program).

## Requirements and decisions
- 2026-12-29 (user chat): Clicking `In use right now: N` (`ใช้งานอยู่ตอนนี้: N`) on a camera card must show what/which clients are currently using that camera.
- Design decision (2026-12-29): Keep `join()`/`leave()` backward-compatible with zero-arg callers (`token = relay.join(who=..., detail=...)`, `relay.leave(token=None)`). Expose `viewerList` inside existing `GET /api/cameras` rows so no extra polling endpoint is needed; opening the panel refreshes `/api/cameras` once for live accuracy.
- Scope decision (2026-12-29): Keep changes strictly within `apps/camera/` (plus QC/docs/changelog) so `check_one_app_per_pr` stays green; identify face recognition via `stream=face` / `FaceStreamChannel` without needing to modify `apps/faces/`.

## Doing now
1. Track named active viewers in `apps/camera/cam_relay.py`, `apps/camera/cam_web.py`, `apps/camera/cam_stream.py`, `apps/camera/virtual_cam.py`, and expose `viewerList` in `apps/camera/cam_sources.py`.
2. Add clickable viewer details UI in `apps/camera/app.js`, `apps/camera/style.css`, `apps/camera/watch.html`, rebuild `apps/camera/index.html`, and update 4-language translations/Help (`apps/camera/lang/th.json`, `apps/camera/lang/ja.json`, `apps/camera/lang/zh.json`, `apps/camera/help/en.html`, `apps/camera/help/th.html`, `apps/camera/help/ja.html`, `apps/camera/help/zh.html`).
3. Add deterministic QC check `qc/checks/check_camera_viewers.py`, register in `docs/systems.json` (`docs/systems/app-camera.md`, `docs/systems/qc.md`), add changelog (`docs/changelog/entries/`, `CHANGELOG.md`), run `tools/web_look.py` (`docs/changelog/looks/`), and run `python qc/run_qc.py --changed --quiet`.
4. Review fixes (claude): `main_python/hub_api_cameras.py` (who sees viewer addresses; check: `check_camera_viewers`), `apps/faces/look.py` (the face watcher names itself `who=faces`; check: `check_cam_caps`, `check_friend_api`), `qc/checks/check_friend_api.py` (expected path has `&who=faces`; check: itself), `qc/checks/check_cam_viewers.py` (real stream connect and disconnect; check: itself).
5. Layout shift (claude, 2027-01-01): the open list grew when the refresh added the address. Fix in `apps/camera/app.js` + `style.css`: hidden address keeps its place. Check: Playwright, slow network, demo data, 390 and 1440 px: the late shift is gone. The old load-time shifts of the header and camera grid stay (not from this task).

## Paused (user 2027-01-01 01:39 +0700: pause all work, one priority item first)
- PR 783 is open as DRAFT. Do not mark ready yet. Head before this note: 2078c9b8 (origin/main merged).
- Left: (1) `python qc/run_qc.py --changed --quiet` after the merge: stopped while waiting for the QC lock, NOT run. (2) Independent review of the diff: stopped, no result; Codex was out of quota until 04:31. (3) Then ready + label auto-merge.
- Not run: real cameras.

## Resume 2027-01-01 04:35 (claude)
- Branch was 0 behind origin/main. Committed `docs/systems/qc.md` (systems build file count 643 -> 644).
- Changed QC, first run: 2000 passed, 1 failed (`check_faces_sight_log`, FileNotFoundError on the `.jpg`). Not from this branch: `apps/faces/sight_log.py` skips pictures when the disk has less than `MIN_FREE_BYTES` (5 GB) free, and E: has 1.54 GB free. The session sets `TMP`/`TEMP`/`TMPDIR` to `.local/ai-scratch` on E:.
- Proof (switched on and off): same check with `TMPDIR` on C: (38 GB free) passes 48/0; with temp on E: it fails every time.
- Changed QC with `TMP`/`TEMP`/`TMPDIR` on C:: QC PASS 2042 passed, 0 failed in 73.1s.
- Follow-up for someone else (not this task): free space on E:, or make the test give `SightLog` a `min_free` of 0 so it does not depend on the PC's disk.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 89dacfd7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | - | modified | not run | c9817ac2 |
| `apps/camera/cam_relay.py` | - | modified | not run | f20d9395 |
| `apps/camera/cam_sources.py` | - | modified | not run | c9817ac2 |
| `apps/camera/cam_stream.py` | - | modified | not run | c9817ac2 |
| `apps/camera/cam_web.py` | - | modified | not run | 3f0361fc |
| `apps/camera/help/en.html` | - | modified | not run | c9817ac2 |
| `apps/camera/help/ja.html` | - | modified | not run | c9817ac2 |
| `apps/camera/help/th.html` | - | modified | not run | c9817ac2 |
| `apps/camera/help/zh.html` | - | modified | not run | c9817ac2 |
| `apps/camera/index.html` | - | modified | not run | c9817ac2 |
| `apps/camera/lang/ja.json` | - | modified | not run | c9817ac2 |
| `apps/camera/lang/th.json` | - | modified | not run | c9817ac2 |
| `apps/camera/lang/zh.json` | - | modified | not run | c9817ac2 |
| `apps/camera/style.css` | - | modified | not run | c9817ac2 |
| `apps/camera/virtual_cam.py` | - | modified | not run | f20d9395 |
| `apps/camera/watch.html` | - | modified | not run | 9e15e6aa |
| `apps/faces/look.py` | - | modified | not run | c9817ac2 |
| `docs/CHANGELOG.md` | - | modified | not run | 9e15e6aa |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-31-camera-viewer-details.md` | - | added | not run | c9817ac2 |
| `docs/changelog/looks/camera-viewer-details.json` | - | added | not run | c9817ac2 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems/app-camera.md` | - | modified | not run | 9e15e6aa |
| `docs/systems/hub-media.md` | - | modified | not run | 9e15e6aa |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `main_python/hub_api_cameras.py` | - | modified | not run | f20d9395 |
| `promt.md` | - | modified | not run | uncommitted |
| `qc/checks/check_cam_viewers.py` | - | modified | not run | c9817ac2 |
| `qc/checks/check_camera_viewers.py` | - | added | not run | c9817ac2 |
| `qc/checks/check_friend_api.py` | - | modified | not run | c9817ac2 |

## Facts found
- `apps/camera/cam_relay.py:99-116` — `CamRelay.join()`/`leave()` only increment/decrement integer `self.viewers`; `FaceStreamChannel` (lines 507-518) and `WebCamRelay` (`apps/camera/cam_web.py:31-37`) mirror this pattern.
- `apps/camera/cam_stream.py:67-115` — `serve_stream()` and `serve_jpg()` join/leave the relay and have access to HTTP `handler` (`headers`, `client_address`) and query params `q`.
- `apps/camera/cam_sources.py:358-420` — `listing()` builds `/api/cameras` rows with `"viewers": _viewers(dev)`.
- `apps/camera/app.js:174` — renders `<span class="mini">In use right now:</span> <b>${c.viewers || 0}</b>` inside `createCard()`.

## Done
- None yet.

## Next
1. Implement backend viewer tracking (`cam_relay.py`, `cam_web.py`, `cam_stream.py`, `cam_sources.py`, `virtual_cam.py`) and frontend UI (`app.js`, `style.css`, `watch.html`, `lang/`, `help/`).

## Blocked
- nothing

## Tried
- Tried 2026-12-31 18:57:25 codex (normal): a code change - failed: still red: check_camera_viewers
- Stronger 2027-01-01 00:19:02 codex (hard): codex answered as advisor, model gpt-6.3-astra
- Tried 2027-01-01 00:48:47 claude (hard): a code change - failed: still red: check_web_look
- Tried 2027-01-01 04:36:43 claude (architect): a code change - failed: still red: check_faces_sight_log

## Plan review
- Round 1, codex: CHANGES
  - `config/faces.json:56` disables the face stream by default. `apps/faces/look.py:50–55,128–138` sends untagged requests, so recognition appears as “Other program.” Tag both paths with `who=faces`.
  - `cam_sources.py:419` reads count and list separately. A concurrent join or leave can make them disagree. Derive both from one snapshot.
  - `app.js:358–373` displays cached viewer addresses before refresh and retains them on failure, potentially exposing them after session expiry. Clear details until authorization succeeds.
  - `check_camera_viewers.py:113–116` checks privacy through source strings only. Test actual guest and authenticated responses, plus the default face-recognition request.
  - The plan omits `main_python/hub_api_cameras.py`, which already contains the privacy change. Include it in ownership and verification.
- Round 2, codex: CHANGES
  - The face service can already own a webcam through its direct relay. That path sends no HTTP request, and the Cameras list only reads relays in its own process, so it can show zero during face recognition. [look.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/faces/look.py:153) · [cam_sources.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/camera/cam_sources.py:357)
  - Closing and reopening the panel starts another refresh. The older response can arrive last and overwrite the newer roster. Ignore superseded responses and test that order. [app.js](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/camera/app.js:349)
  - Photobooth detection covers port 8131, which belongs to APOE. The standard booth uses 8121 and falls through to generic classification when it sends that referrer. Cover both configured booths in the test. [cam_stream.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/camera/cam_stream.py:47) · [partners.json](/E:/final_proj/MICE/_wt/mice-camera-viewers/config/partners.json:86)
  - The new QC check never opens and disconnects a real stream request. Extend the existing fake-camera test to verify `/api/cameras` shows the tagged viewer during the stream and removes it after disconnect. [check_camera_viewers.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_camera_viewers.py:99) · [check_cam_viewers.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_cam_viewers.py:105)
  - The Camera and Faces changes need a `Cross-app reason:` plus a batch label or an existing parent reference to pass the merge check. Add that requirement to the plan. [check_one_app_per_pr.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_one_app_per_pr.py:21)

Plan decision: claude - go ahead: all round 1 and round 2 points are fixed in code or tests; the one left (a program that opens the camera itself, without the Hub) is stated in Help in 4 languages and in the PR. The diff still gets a fresh review before auto-merge.

## Plan review answers (claude, 2027-01-01)
1. Fixed: `apps/faces/look.py` adds `who=faces` on both paths.
2. Fixed: `cam_sources.py` reads count and list in one snapshot.
3. Fixed: `app.js` shows no address until the hub answers again.
4. Fixed: `check_camera_viewers.py` calls the real guest and login responses and the default face request.
5. Ownership also covers `main_python/hub_api_cameras.py`, `apps/faces/look.py`, `qc/checks/check_friend_api.py`. This changes the 2026-12-29 scope line: tagging the face reader needs one small edit in `apps/faces/`.
- Not tried: a real camera. Seen in pictures, older than this branch: empty image icon on `watch.html` with no camera chosen; English button names in Thai Help.

Round 2 answers (claude):
1. Known limit, not changed: a program that owns the camera by itself sends the Hub nothing. Said in Help (4 languages) and the PR.
2. Fixed: `app.js` shows only the answer to the newest open.
3. Fixed: `cam_stream.py` knows both booths (8121, 8131).
4. Fixed: `qc/checks/check_cam_viewers.py` checks the list while a fake-camera stream is open.
Cross-app reason: the face watcher in Faces must name itself so the Cameras list in Camera can show it; one without the other shows the wrong name.

Part of `camera-viewer-details`.
