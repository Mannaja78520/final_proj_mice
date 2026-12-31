# Show who is using each camera on click

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Priority: urgent
Queue-reason: explicit queue
Late: missed 2026-12-29 14:50: Backend viewer tracking already committed at e82078ace8e1; finishing UI, QC, web_look and PR (was left: Implement viewer tracking, clickable Camera UI, 4-lang strings, QC and PR) / missed 2026-12-31 19:20: code and viewer check are done; only verification remains (was left: Frontend viewer details UI, watch.html who=window, 4-lang + Help, QC check, changelog, web_look, PR)
Queue: auto
Tier: hard
ETA: 2027-01-01 00:55
Left: changed QC, web_look, independent review, PR
ETA-why: code and viewer check are done; only verification remains
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA327CgA1Tnqkswbmtog65Afq
Lease-until: 2027-01-01 01:14 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 00:16 +0700
Branch: gemini/camera-viewer-details
Last commit: -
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

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d9ab3f96

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/camera-viewer-details.md` | Task plan and requirements | pending | not run | this checkpoint |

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
