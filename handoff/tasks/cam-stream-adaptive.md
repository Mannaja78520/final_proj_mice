# Live view: suit slow devices (measure adaptive MJPEG and WebRTC, build the winner)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: architect
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 19:43 +0700
Branch: claude/cam-webrtc-0101
Last commit: 208a6fea
Plan: -

## Goal
Owner 2027-01-01, project chat: asked whether streaming can adapt like https://youtube.com/shorts/I4-sTwsWgp8 (the clip shows adaptive bitrate, not WebRTC), then "ทำเลย" for WebRTC from the central hub because some receiving devices are slow.

## Requirements and decisions
- 2027-01-01 owner: our apps stream through the hub; some receivers are slow.
- 2027-01-01 coordinator: measure MJPEG against WebRTC (latency, hub CPU, throttled weak client, bandwidth); keep a fallback to the current path; one shared implementation; no friend apps, no NUC; do not stop other threads' processes.

## Doing now
Harness outside the repo: made-up 720p30 frames, real cam_relay fan-out, headless Chrome clients with CPU and link limits. Compare current MJPEG, per-viewer adaptive MJPEG, aiortc WebRTC. Then build the winner in apps/camera/cam_stream.py, checked by a new QC case.
- apps/camera/cam_stream.py: fit=auto viewers get a smaller picture when sending is slow (qc/checks/check_cam_fit.py).
- apps/camera/app.js, apps/camera/watch.html: our live views ask for fit=auto (check_camera_web, check_web_look).
- apps/camera/help/th.html, apps/camera/help/en.html, apps/camera/help/ja.html, apps/camera/help/zh.html: one Help sentence (check_app_help).
- apps/camera/index.html: built by tools/build_web.py (check_build_web).
- docs/systems/*.md (built by tools/systems.py) and docs/changelog/looks/cam-webrtc-0101.json (check_web_look).
- docs/CHANGELOG.md, docs/changelog/entries/2027-01-01-cam-fit-screen.md, docs/experiments/experiment-records.md: records.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7070ef81

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `apps/camera/cam_stream.py` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 842ed0be |
| `apps/camera/help/en.html` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `apps/camera/help/ja.html` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `apps/camera/help/th.html` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `apps/camera/help/zh.html` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `apps/camera/index.html` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `apps/camera/watch.html` | fit=auto | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `docs/CHANGELOG.md` | record or check | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 9f5a941d |
| `docs/changelog/entries/2027-01-01-cam-fit-screen.md` | record or check | added | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | e6af1fad |
| `docs/changelog/looks/cam-webrtc-0101.json` | record or check | added | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 253530d0 |
| `docs/experiments/experiment-records.md` | record or check | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 842ed0be |
| `docs/systems/app-camera.md` | record or check | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 64769e3f |
| `docs/systems/hub-media.md` | record or check | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 64769e3f |
| `docs/systems/motion-smooth.md` | record or check | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 64769e3f |
| `docs/systems/qc.md` | record or check | modified | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 64769e3f |
| `qc/checks/check_cam_fit.py` | record or check | added | quick: changed-file QC and check_cam_fit, simulated frames, no hardware | 842ed0be |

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

## Tried
- Tried 2027-01-01 18:17:30 claude (normal): a code change - failed: still red: check_voice_view, check_one_app_per_pr
- Tried 2027-01-01 18:21:44 claude (hard): a code change - failed: still red: check_one_app_per_pr
- Stronger 2027-01-01 19:51:12 gemini (hard): plan review round 1: the red check_one_app_per_pr came from the one-line voice edit; drop it from this PR instead of a placeholder parent task. Done, check is green.

## Plan review
- Round 1, gemini: CHANGES
  - Simpler scope: drop the 1-line `apps/voice/` edit (`apps/voice/app.js`, rebuilt HTML, `check_voice_view.py`) from this PR instead of adding a placeholder parent task ([live-view-slow-devices.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/handoff/tasks/live-view-slow-devices.md), empty `Owner:`, same branch, template text) to get past `check_one_app_per_pr`.
  - Wrong assumption / bug in [cam_stream.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/apps/camera/cam_stream.py#L106-L135): `_small` is keyed by `(id(relay), step)` and never evicted; deleted relays ([cam_web.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/apps/camera/cam_web.py#L65-L69), [cam_sources.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/apps/camera/cam_sources.py#L165)) leak JPEGs and Python can reuse `id(relay)` on a new camera at `seq=1`, serving another camera's frame. Cache on `relay` (or `WeakKeyDictionary`) and avoid holding one global `_small_lock` across PIL encode for all cameras.
  - Bug in [cam_stream.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/apps/camera/cam_stream.py#L218-L240): `conn.setsockopt(SO_SNDBUF)` runs after HTTP 200 headers inside the bare `except Exception: pass`, so any `OSError` kills the stream silently; isolate it in its own `try/except OSError`.
  - Wrong assumption in [cam_stream.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/apps/camera/cam_stream.py#L124-L130): `if img.width > width` makes `FIT_SIZES` steps 1 (`854`) and 2 (`640`) no-ops for 640px cameras ([cameras.json](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/config/cameras.json#L24-L32) `link`/`demo`), wasting two `FIT_WINDOW` intervals sending unchanged JPEGs before step 3 (`426`) takes effect.
  - Missed files/tracking in [cam-stream-adaptive.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/handoff/tasks/cam-stream-adaptive.md#L24-L62): names nonexistent `check_voice_cam` (actual check is `check_voice_view`), omits `qc/checks/check_voice_view.py` and `handoff/tasks/live-view-slow-devices.md` from `## File status`, and leaves every row `not run`.
  - Missing test in [check_cam_fit.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-webrtc/qc/checks/check_cam_fit.py#L35-L126): `_Handler.connection = None` never tests `setsockopt` or `OSError` tolerance, nor cache isolation when a relay is replaced, nor 640px input downscaling.
- Answer 2027-01-01 claude: all findings taken. Voice edit and placeholder parent dropped (voice is a follow-up PR after this merges); cache moved onto the relay with a lock per relay; setsockopt has its own except; a narrow camera is recompressed; tests added.
- Round 2, claude: CHANGES
  - Reviewed the plan against the code (read only, nothing changed). Round-1 answers check out: the cache is now on the relay, `setsockopt` has its own `except`, narrow cameras get recompressed, and no `fit=auto` is left in `apps/voice`.
  - 1. **The "fast screen keeps full" test proves nothing** (`qc/checks/check_cam_fit.py:122-135`). With `pause` 0 the fake clock never moves, so `Fit.sent` always stops at `span < FIT_WINDOW`. The test would pass even if `Fit` dropped every viewer. Fix: move the clock 1/30 s in `_Relay.next_frame`, and give "fast" a small non-zero `pause`.
  - 2. **`Fit` backoff logic is wrong** (`apps/camera/cam_stream.py:156-159`). `tried_up` stays True after a climb that held. A link drop an hour later still doubles `wait`, as if that climb had failed. A second drop in a row then resets `wait` to 6, which erases the backoff. Fix: clear `tried_up` once the bigger size has held for `wait` seconds.
  - 3. **One experiment row is not explained** (`docs/experiments/experiment-records.md:5078`). At 3 Mbit/s on one core, `fit` stayed at 640 with 18 fps and 713 ms. 18 of 30 fps means sending fills the time, so `Fit` should have gone down to 426. Possible causes: the run ended mid-climb, or `Fit` only sees the Hub's socket and misses queues further down the link. Log each viewer's step per run and explain the row before the verdict quotes "0.4-0.7 s".
  - 4. **Task file is out of date.** `## File status` still lists `apps/voice/*` as modified, although voice was dropped. `## Doing now` leaves out `docs/systems/*.md` and `docs/changelog/looks/cam-webrtc-0101.json`. Fix: run `tools/handoff.py sync` again and fill the Verification cells.
  - (a fresh chat of the writer's own AI: no other one was free)
- Answer 2027-01-01 claude to round 2: 1 test now moves the clock, 2 backoff fixed and tested, 3 recorded as not explained in experiment-records.md, 4 synced.
