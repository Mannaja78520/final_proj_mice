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
Moving `gacha.py`, `gacha_sheet.py`, `gacha_stock.py`, and `gacha_trial.py` from `main_python/` into `apps/gacha/` on branch `gemini/gacha-app-owner` with thin hub delegation, `MICEHub.spec` + `docs/systems.json` + QC updates, and changelog entry.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 1685c288

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `MICEHub.spec` | add apps/gacha to pathex | done | 51-check --changed QC 2237 pass | this checkpoint |
| `apps/gacha/gacha.py` | moved from main_python; path bootstrap | done | 51-check --changed QC 2237 pass | this checkpoint |
| `apps/gacha/gacha_sheet.py` | moved from main_python | done | 51-check --changed QC 2237 pass | this checkpoint |
| `apps/gacha/gacha_stock.py` | moved from main_python | done | 51-check --changed QC 2237 pass | this checkpoint |
| `apps/gacha/gacha_trial.py` | moved from main_python; path bootstrap | done | 51-check --changed QC 2237 pass | this checkpoint |
| `config/gacha.json` | update gacha_sheet.py comment path | done | 51-check --changed QC 2237 pass | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt changelog | done | check_changelog pass | this checkpoint |
| `docs/changelog/entries/2026-12-22-gacha-app-owner.md` | changelog entry for gacha move | done | check_changelog pass | this checkpoint |
| `docs/systems.json` | drop main_python/gacha*.py (covered by apps/gacha/) | done | check_systems pass | this checkpoint |
| `docs/systems/app-gacha.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `docs/systems/bench.md` | rebuilt via systems.py | done | check_systems pass | this checkpoint |
| `main_python/gacha.py` | moved to apps/gacha/ | deleted | check_gacha_routes pass | this checkpoint |
| `main_python/gacha_sheet.py` | moved to apps/gacha/ | deleted | check_gacha_routes pass | this checkpoint |
| `main_python/gacha_stock.py` | moved to apps/gacha/ | deleted | check_gacha_routes pass | this checkpoint |
| `main_python/gacha_trial.py` | moved to apps/gacha/ | deleted | check_gacha_routes pass | this checkpoint |
| `main_python/hub_api_gacha.py` | add apps/gacha sys.path bootstrap | done | 51-check --changed QC 2237 pass | this checkpoint |
| `main_python/hub_api_tables.py` | add apps/gacha sys.path bootstrap | done | 51-check --changed QC 2237 pass | this checkpoint |
| `main_python/main.py` | add apps/gacha to sys.path | done | 51-check --changed QC 2237 pass | this checkpoint |
| `main_python/table_io.py` | add apps/gacha sys.path bootstrap | done | 51-check --changed QC 2237 pass | this checkpoint |
| `qc/checks/check_gacha_config_concurrency.py` | import Gacha from apps/gacha | done | check_gacha_config_concurrency pass | this checkpoint |
| `qc/checks/check_gacha_event_order.py` | load gacha.py from apps/gacha | done | check_gacha_event_order pass | this checkpoint |
| `qc/checks/check_gacha_routes.py` | assert apps/gacha ownership & no hub duplicates | done | check_gacha_routes pass | this checkpoint |
| `qc/checks/check_game_friend_contract.py` | load gacha.py from apps/gacha | done | check_game_friend_contract pass | this checkpoint |
| `handoff/tasks/camera-virtual-device.md` | update progress for PR #599, CORS/APOE, and gacha move | done | check_handoff_first pass | this checkpoint |

## Facts found
- History check (no blocker): main_python/cam_relay.py (2026-08-21) started as the ESP32-CAM single-buffer relay; main_python/cam_sources.py (2026-11-23, aa329f68) was added beside it while apps/camera/ was static HTML and `--alone camera` ran main_python/main.py on port 8653.
- apps/camera/ now owns cam_sources.py, cam_relay.py, and cam_stream.py (CameraStreamService). main_python/main.py adds asset("apps", "camera") to sys.path and delegates /api/dev/cam.stream and /api/dev/cam.jpg to cam_stream; MiceHub.spec adds apps/camera to pathex (datas already ships apps/).
- cam_caps.py, cam_uvc.py, cam_xu.py, cam_ir.py stay in main_python/ (shared with lab tools tools/cam_lab.py, tools/lab_menu.py, tools/cam_mode_bench.py).
- gacha.py, gacha_sheet.py, gacha_stock.py, and gacha_trial.py are pure Python with no hub imports (only tools/registry.py); hub_api_gacha.py stays as the thin hub route binder delegating into apps/gacha/.

## Done
- PR 1 (#598) merged 2026-12-21T22:38:43Z (`9cc4f3dc`): moved `cam_sources.py`, `cam_relay.py`, and `cam_stream.py` into `apps/camera/`.
- PR 2 (#599) merged 2026-12-21T22:58:06Z (`5b85099c`): virtual camera device output in `apps/camera/` + optional installer add-on + 4-lang Help.
- Faces `/present` CORS allowlist (on `origin/main` in `apps/faces/service.py`) and APOE link (`Kittifirst/APOE` `5a4c27a2`) already landed.

## Next
1. PR (gacha move): run changed QC, push `gemini/gacha-app-owner`, open PR, label `auto-merge`, track CI to merge.
2. PR 3+: voice, faces, camera standalone/integrated fallback (one app per PR).

## Blocked
- nothing
