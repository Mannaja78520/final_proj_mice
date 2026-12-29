# Hub customizable 404/unavailable page + Photobooth-APOE afterUpdate/stop

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Tier: hard
ETA: 2026-12-28 22:00
Left: Add Photobooth-APOE stop+afterUpdate in partners.json, customizable 404/unavailable page + Hub Settings card, QC, browser check, PR & merge
ETA-why: User requested fixing Photobooth-APOE Hub update/restart and adding customizable 404/unavailable page
Kind: project
Conversation: f25335ce-fd2b-4103-baf7-3c2007cdae82
Lease-until: 2026-12-29 13:04 +0700
Status: doing
Waiting-for:
Updated: 2026-12-29 12:19 +0700
Branch: gemini/hub-fallback-and-apoe-update
Last commit: 7ed78127
Plan: -

## Goal
1. Make MICE Hub's Update and Stop buttons cleanly stop, rebuild, and restart `Photobooth APOE` (`config/partners.json` `stop` + `afterUpdate`).
2. Serve a friendly customizable 404 / app-unavailable fallback page (default Thai message: `ขณะนี้ไม่สามารถใช้งานได้กรุณาติดต่อ staff ของงาน`) with text, color, background/transparent, border, text outline, size, width, and optional scrolling ticker — editable right inside MICE Hub Settings.

## Requirements and decisions
- User chat, 2026-12-28: after NUC update troubleshooting, add Photobooth-APOE `stop` + `afterUpdate` so Hub Update automatically rebuilds/restarts it; show `ขณะนี้ไม่สามารถใช้งานได้กรุณาติดต่อ staff ของงาน` on 404 / unavailable browser pages; make it easily customizable in MICE Hub Settings (including scrolling text & styling similar to Photobooth Start screen notice).
- Keep API/JSON and static asset (`.js`, `.css`, `.png`, `.jpg`, `.gif`, `.webp`, `.svg`, etc.) 404 responses unchanged; serve HTML fallback only for browser HTML page requests (`Accept: text/html`) on 404 (including unknown `/play/` apps), `/api/partners/go` 502 errors, and `/fallback` preview (bypassing show-mode redirect).
- Plan review responses (2026-12-29): (1) added `scripts/**` to `photobooth-apoe` `afterUpdate` patterns and tested; (2) `start-studio.ps1` takes a verified SQLite backup before `db-upgrade` and APOE Alembic migrations are strictly additive so rollback remains readable; (3) failed partner launches via Hub Open button already display inline Hub error banners (not blank tabs), while direct navigation/pairing errors at `/api/partners/go` render the HTML fallback; (4) fixed `/play/` unknown apps to use `send_not_found` and exempted `/fallback` & `/unavailable` from show-mode redirect; (5) added `.gif` to `_STATIC_EXTS`; (6) serialized `HubFallback.save()`/`reset()` with `threading.Lock` + unique `mkstemp` files and added concurrent-save test.

## Doing now
1. Add `stop` and `afterUpdate` steps for `photobooth-apoe` in `config/partners.json`.
2. Add `config/hub_fallback.default.json` and `main_python/hub_fallback.py` (load/validate/save to `.local/hub_fallback.json`, render Chrome 93+ responsive HTML with optional GPU-composited marquee + `prefers-reduced-motion`).
3. Wire `GET/POST /api/fallback`, `GET /fallback`, and HTML 404 / partner-unavailable fallback in `main_python/main.py` and `main_python/hub_api_apps.py`.
4. Add collapsible `Unavailable / 404 screen` settings card with live preview in `main_python/web/home/parts/settings.html`, `main_python/web/home/parts/fallback_settings.js`, `main_python/web/home/style.css`, and `tools/web_build.json`; update 4-language translations in `shared/web/lang/en.json`, `shared/web/lang/th.json`, `shared/web/lang/ja.json`, and `shared/web/lang/zh.json`; rebuild `main_python/web/hub.html`, register new files in `docs/systems.json` (`tools/systems.py build`), add QC check (`qc/checks/check_hub_fallback.py`), add changelog, run `python qc/run_qc.py --changed --quiet`, verify in real browser + `web_look.py`, open PR with `auto-merge` and follow through merge.

## File status
Baseline: `7ed78127`

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/hub-fallback-and-apoe-update.md` | Task plan & evidence | in_progress | not run | this checkpoint |
| `config/partners.json` | Add `stop` and `afterUpdate` for `photobooth-apoe` | pending | not run | uncommitted |
| `config/hub_fallback.default.json` | Factory default fallback screen settings | pending | not run | uncommitted |
| `main_python/hub_fallback.py` | Load/validate/save + render HTML fallback page | pending | not run | uncommitted |
| `main_python/main.py` | Serve HTML fallback on browser 404 & `/fallback` | pending | not run | uncommitted |
| `main_python/hub_api_apps.py` | Add `GET/POST /api/fallback` routes | pending | not run | uncommitted |
| `main_python/web/home/parts/settings.html` | Add Unavailable/404 screen settings disclosure | pending | not run | uncommitted |
| `main_python/web/home/parts/fallback_settings.js` | Settings form, live preview, save/reset logic | pending | not run | uncommitted |
| `tools/web_build.json` | Register `fallback_settings.js` | pending | not run | uncommitted |
| `main_python/web/hub.html` | Built Hub page (`tools/build_web.py`) | pending | not run | uncommitted |
| `docs/systems.json` | Register `hub_fallback.py`, `hub_fallback.default.json`, `fallback_settings.js`, `check_hub_fallback.py` | pending | not run | uncommitted |
| `qc/checks/check_hub_fallback.py` | Automated tests for fallback config, HTML render, API, and `photobooth-apoe` `afterUpdate` | pending | not run | uncommitted |

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Tried
- Tried 2026-12-29 12:25:42 gemini (normal): a code change - failed: still red: check_hub_fallback

## Plan review
- Round 1, codex: CHANGES
  - APOE updates touching only `scripts/**` skip both restart hooks. `config/partners.json:132` matches only frontend and backend changes. Add a scripts-only update test.
  - `start-studio.ps1:88` can upgrade the production database before the health check fails. `app_update.py:64` rolls back Git and reruns setup, leaving the migrated database in place. Define and test database recovery.
  - The booth’s Open button closes the tab when startup fails (`shared/web/MICE-ui.js:697`). The fallback only catches later pairing errors. Cover a failed launch through the actual button.
  - Browser requests for unknown `/play/` apps still get JSON (`main_python/main.py:2553`). Show mode also redirects `/fallback` to the guest page before the preview handler runs. Test both routes explicitly.
  - `.gif` is a supported static type missing from `_STATIC_EXTS`. A missing GIF requested with `Accept: text/html` changes from JSON 404 to HTML, violating the asset requirement.
  - Concurrent saves share one `.tmp` file (`hub_fallback.py:91`). One request can replace it before the other does, causing the second save to fail. Serialize save and reset.
- Round 2, codex: CHANGES
  - APOE’s configured stop script refuses the sibling checkout layout. Studio writes its PID record under `.local/Main`, while `stop-main.ps1` expects a `Main/app` checkout. Use a stop path that reads Studio’s record, preserves its process identity checks, and passes an isolated start → stop → update → restart test. [Start script](E:/final_proj/MICE/Photobooth-APOE/scripts/start-studio.ps1:6), [Stop script](E:/final_proj/MICE/Photobooth-APOE/scripts/stop-main.ps1:18)
  - Use the Hub’s existing asset types to classify 404s. `_STATIC_EXTS` omits `.bmp`, `.stl`, and `.yaml`, so missing assets can switch from JSON to HTML. The new QC only inspects the extension list. Assert status, content type, and body through the HTTP handler. [Routing](E:/final_proj/MICE/_wt/mice-hub-fallback/main_python/main.py:1823), [QC](E:/final_proj/MICE/_wt/mice-hub-fallback/qc/checks/check_hub_fallback.py:86)
  - The `/g/` and `/o/` comparison pages still return JSON 404s when their builds are absent. Route that branch through `send_not_found`. [Comparison routes](E:/final_proj/MICE/_wt/mice-hub-fallback/main_python/main.py:2473)
  - Settings fetches twice on first open. A late response can overwrite text the organizer has already typed. Fetch once and keep pending responses from replacing a draft. [Settings editor](E:/final_proj/MICE/_wt/mice-hub-fallback/main_python/web/home/parts/fallback_settings.js:100)
Plan decision: gemini - Adopted all four Round 2 fixes: removed the incompatible stop-main.ps1 hook so photobooth-apoe afterUpdate runs start-studio.ps1 -NoBrowser (which already stops the tracked .local/Main process before rebuilding and restarting), classified static 404s against Hub MIME plus .bmp/.stl/.yaml with direct Handler.wants_html assertions, routed /g/ and /o/ missing builds through send_not_found, and eliminated duplicate initial fetch with a dirty-draft guard in fallback_settings.js.
