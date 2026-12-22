# Camera app: real virtual camera device for Discord/Zoom/Teams/OBS

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: hard
Queue: auto
Kind: project
Conversation: auto-202612212214
Lease-until: 2026-12-22 06:16 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 05:31 +0700
Branch: gemini/camera-virtual-device
Last commit: d3a4c8c4
Plan: -

## Goal
Expose the shared camera as a real virtual camera device, so Discord / Zoom / Teams / OBS can pick it by name without OBS running.

## Requirements and decisions
- 2026-12-22 user (project thread): make the virtual camera; installing a driver is accepted; it must not be OBS-only.
- 2026-12-22 coordinator: the virtual camera belongs to the camera app (apps/camera), not the hub. The hub only links/starts it and shows its toggle if needed. Current stream code (main_python/cam_sources.py, main.py /api/dev/cam.stream) stays; the virtual output reads from that same single camera owner (cam_relay). No duplicate functions.
- Output e.g. pyvirtualcam with a Windows virtual-camera driver backend; v4l2loopback on Linux.
- Toggle in the camera app, default OFF; status and a clear message if the driver is missing.
- Installer offers the driver as an optional add-on in the add-ons picker: normal admin prompt, clear consent, downloaded at install time (no third-party driver in the public repo); uninstall removes what we added.
- Must work with the Windows 11 multiple-apps camera setting.
- Help text + lang th/en/zh/ja for every user-visible change; brand MICE uppercase; one PR per app; changelog entry; full QC once; label auto-merge after QC green.
- Test on the laptop, NUC untouched, scratch only under E:\final_proj\MICE\.scratch\<name>.
- Verify that another app (browser getUserMedia page or OBS) lists and receives the virtual camera; report verified or not.
- PR description: mention the known risk that the camera stream URL is served without login on the LAN. Do not change auth.
- PR 593 (handoff tooling) merged 2026-12-21T17:33Z, so no wait is left.

- 2026-12-22 user (project thread) asked why capture and stream are not in the camera app. Coordinator decision, supersedes the 'stream code stays in the hub' line and 'one PR per app' stays: two PRs.
  - PR 1: move capture (main_python/cam_sources.py) and relay/stream (main_python/cam_relay.py, the cam.stream endpoint code) into the camera app, which becomes the single camera owner. Keep the URL /api/dev/cam.stream and every consumer (cameras page, voice, faces, face service) working through a thin hub proxy/link. No duplicate functions. Tests for the old URL.
  - PR 2: the virtual camera output on top of PR 1.
  - First check why it sits in the hub (git log/blame, docs). If there is a real blocker, report it and do not move.
- Importers seen 2026-12-22: main_python/main.py:119-120, main_python/hub_api_cameras.py:19-20, apps/faces/look.py:34, main_python/cam_sources.py:31; also check main_python/hub_auth.py. --alone camera (main_python/alone.py) and the frozen exe (MiceHub.spec) must keep working.
- 2026-12-22 user (project thread) approved: after PR 1 and PR 2, do standalone/integrated fallback for voice, faces, camera. Start only after PR 1 (camera move) is merged; one app per PR; same rules (Help th/en/zh/ja, changelog, full QC, auto-merge label).
  1. Each app works alone. With no camera app, the first app takes the physical camera; a second app sees it has an owner and shows a clear 4-language notice (camera busy, install or open the camera app to share), not an open error. Camera app / hub absent must not break an app.
  2. One small shared camera-sharing module imported by all; no copied code (check the existing one-owner claims in main_python/alone.py and hub_api_peers.py first).
  3. A versioned status/health endpoint per app; no circular calls (voice -> faces -> voice).
  4. Tests per app: with/without hub, with/without camera app.
- 2026-12-22 user (project thread) "move": after the camera move PR merges, move the gacha webhook/game code (main_python/gacha.py, related hub_api_gacha.py parts) from the hub into apps/gacha, same method as the camera move: one app per PR, existing URLs keep working through a hub link, no duplicate functions, tests, 4-language Help if user-visible, changelog.
- 2026-12-22 user (project thread) yes: the online APOE page (Kittifirst/APOE, https://kittifirst.github.io/APOE/, not Photobooth-APOE) may read who is in front of the camera from the faces service. After PR 1 (camera move) merges, its own PR (faces app):
  - apps/faces/service.py /present: Access-Control-Allow-Origin only for origins listed in config (default the kittifirst.github.io origin), never '*' (PR 134 removed it). Cross-origin answer carries names/ids only, no photos, no box. Other paths stay closed. Keep the loopback-only bind.
  - Read-only check 2026-12-22: APOE deploys by .github/workflows/pages.yml; service.py _json sends no CORS header today (~line 941); Chrome 142+ asks the user for local network access for public page -> loopback and exempts it from mixed content (developer.chrome.com/blog/local-network-access). Not tested in a real browser yet.
  - Works only when the browser runs on the same PC as the faces service.
  - APOE side (friend repo, documented request only, no push): fetch http://127.0.0.1:8769/present after a user click, handle refusal/offline silently.
- Later, not approved to build yet: photo in the response (needs consent, PDPA); LAN trusted by private-range check of the socket peer address with camera image/settings still login-only; shared admin password login first, per-machine key later.
- 2026-12-22 user (project thread): edit the friend repo APOE ourselves and make it all work (supersedes 'documented request only, no push' above). Follow docs/ai_rules/packs/friend_and_public.md: git pull --ff-only first, backup branch, keep APOE's own rules, add files by name, browser-test before pushing, push (main allowed by standing approval; main auto-deploys the public GitHub Pages site), log changes in the friend list .md. APOE change: read /present (name/id only) after a user button press, config-driven base URL, clear message when faces is unreachable, 4 languages if user-visible. Never touch the NUC. Starts after PR 1 merges and after our faces CORS PR, else the button cannot work.

## Doing now
Implementing PR 4 (faces standalone/integrated fallback: wire `apps/faces/look.py` and `apps/faces/service.py` to `main_python/camera_share.py`, versioned `/health`, 4-language Help, and `qc/checks/check_faces_standalone.py`) on branch `gemini/faces-standalone-fallback`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c6aafbf2

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/help/en.html` | document standalone/shared camera mode and versioned /health | done | changed QC 1430 pass | this checkpoint |
| `apps/faces/help/ja.html` | document standalone/shared camera mode and versioned /health (ja) | done | changed QC 1430 pass | this checkpoint |
| `apps/faces/help/th.html` | document standalone/shared camera mode and versioned /health (th) | done | changed QC 1430 pass | this checkpoint |
| `apps/faces/help/zh.html` | document standalone/shared camera mode and versioned /health (zh) | done | changed QC 1430 pass | this checkpoint |
| `apps/faces/look.py` | add CameraFrameSource using camera_share + busy notice in Looker | done | changed QC 1430 pass | this checkpoint |
| `apps/faces/service.py` | versioned /health via camera_share + peer announce/release | done | changed QC 1430 pass | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt changelog | done | check_changelog pass | this checkpoint |
| `docs/changelog/entries/2026-12-23-faces-standalone-fallback.md` | PR 4 changelog entry | done | check_changelog pass | this checkpoint |
| `docs/friend/reconize_help_package/help/en.html` | sync drop-in Help with apps/faces/help | done | check_app_help pass | this checkpoint |
| `docs/friend/reconize_help_package/help/ja.html` | sync drop-in Help with apps/faces/help | done | check_app_help pass | this checkpoint |
| `docs/friend/reconize_help_package/help/th.html` | sync drop-in Help with apps/faces/help | done | check_app_help pass | this checkpoint |
| `docs/friend/reconize_help_package/help/zh.html` | sync drop-in Help with apps/faces/help | done | check_app_help pass | this checkpoint |
| `docs/systems/app-faces.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `docs/systems/hub-alone.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `docs/systems/motion-smooth.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `docs/systems/qc.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `docs/systems/robot-pose.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `qc/checks/check_faces_standalone.py` | standalone/integrated + busy/share fallback tests for faces | done | changed QC 1430 pass | this checkpoint |
| `handoff/tasks/camera-virtual-device.md` | record PR 3 merged and PR 4 file status | done | check_handoff_first pass | this checkpoint |

## Facts found
- History check (no blocker): main_python/cam_relay.py (2026-08-21) started as the ESP32-CAM single-buffer relay; main_python/cam_sources.py (2026-11-23, aa329f68) was added beside it while apps/camera/ was static HTML and `--alone camera` ran main_python/main.py on port 8653.
- apps/camera/ now owns cam_sources.py, cam_relay.py, and cam_stream.py (CameraStreamService). main_python/main.py adds asset("apps", "camera") to sys.path and delegates /api/dev/cam.stream and /api/dev/cam.jpg to cam_stream; MiceHub.spec adds apps/camera to pathex (datas already ships apps/).
- cam_caps.py, cam_uvc.py, cam_xu.py, cam_ir.py stay in main_python/ (shared with lab tools tools/cam_lab.py, tools/lab_menu.py, tools/cam_mode_bench.py).
- gacha.py, gacha_sheet.py, gacha_stock.py, and gacha_trial.py moved to apps/gacha/ in PR #604 (`ef35ecc0`); hub_api_gacha.py delegates into apps/gacha/.
- main_python/camera_share.py wraps main_python/peers.py so camera, faces, and voice share one claim/busy-notice/health module with no copied code and no circular imports.

## Done
- PR 1 (#598) merged 2026-12-21T22:38:43Z (`9cc4f3dc`): moved `cam_sources.py`, `cam_relay.py`, and `cam_stream.py` into `apps/camera/`.
- PR 2 (#599) merged 2026-12-21T22:58:06Z (`5b85099c`): virtual camera device output in `apps/camera/` + optional installer add-on + 4-lang Help.
- Faces `/present` CORS allowlist (on `origin/main` in `apps/faces/service.py`) and APOE link (`Kittifirst/APOE` `5a4c27a2`) already landed.
- PR #604 merged 2026-12-22T14:48:19Z (`ef35ecc0`): moved `gacha.py`, `gacha_sheet.py`, `gacha_stock.py`, and `gacha_trial.py` into `apps/gacha/`.
- PR 3 (#605) merged 2026-12-22T15:02:02Z (`c6aafbf2`): camera app standalone/integrated fallback + shared `main_python/camera_share.py` + `GET /api/cameras/health` + 4-lang Help.

## Next
1. PR 4 (faces standalone/integrated fallback): finish QC, push `gemini/faces-standalone-fallback`, open PR, label `auto-merge`, track CI to merge.
2. PR 5 (voice standalone/integrated fallback): wire `apps/voice/` to `camera_share.py` + versioned `/health` + tests + 4-lang Help, open PR, label `auto-merge`, track CI to merge, then mark task `Status: done`.

## Blocked
- nothing
