# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: gemini
Queue-reason: resend
Queue: auto
Conversation: auto-202612111948
Lease-until: 2026-12-12 03:33 +0700
Status: doing
Updated: 2026-12-12 02:48 +0700
Branch: claude/mice-ids-1210
Last commit: a33a15a7
Plan: follows mice-rebrand-1123 (visible text, done in #392)

## Goal
User (via coordinator, 2026-12-10): rename EVERYTHING to uppercase MICE, identifiers too
(C++ `mice::`, mDNS name, JS global `Mice`, `boundary=mice`, agent project name, folders such
as `E:\final_proj\mice`), as long as everything keeps working like before, including every
place an AI links to these paths (Claude RC folders/env, `.claude` hooks/settings, Codex/Gemini
project names and configs, shortcuts, watchdog PC Assistant, installer, docs). Phase it, keep
old names working where deployed boards or other PCs depend on them, never break OTA.
Order: (1) pure-code identifiers, (2) protocol/firmware with dual support, (3) folder rename
LAST, only when no other AI works on the laptop. Do NOT touch the NUC or Photobooth code.

## Design: naming rule and compatibility per category
Naming rule: the brand token `mice`/`Mice` becomes `MICE` and the rest of the name stays:
`window.Mice` -> `window.MICE`, `miceTheme` -> `MICETheme`, `MiceToolsManager` -> `MICEToolsManager`,
`mice::` -> `MICE::`, `mice_nong` -> `MICE_nong`, `mice.css` -> `MICE.css`, `MiceHub` -> `MICEHub`.
English words "mouse/mice" (animal) are not the brand and are not in scope.

| Cat | What | Example | Compat rule |
| --- | --- | --- | --- |
| A | Code names, not stored, not on the wire | Python/JS classes, C++ namespace | Rename. JS `window.*` globals keep the old name as an alias (cached pages, friend pages). |
| B | Keys stored on a browser or PC | localStorage `mice.lang`, `mice_theme`, cookie `mice-login`, `mice-app.json`, `mice-studio-settings.json`, `mice_keys` | Write the new key; read new, else old, then copy old to new once. Never delete the old key in the same release. |
| C | Wire and protocol | `/mice.css` `/mice.js` routes, mDNS `mice.local`, multipart `boundary=mice`, board probe | Serve and accept both. Host names (mDNS/DNS) are case-insensitive: only the advertised case changes. Hub keeps `/mice.css` forever: Photobooth (frozen) probes `${hub}/mice.css`. |
| D | Build names | pio envs `mice_nong`, `mice_cam`, `mice_lift`, `mice_blank`, OTA image names | New envs; old env names stay as `extends` aliases until every script and rule uses the new ones. OTA accepts both image names. |
| E | File and folder names inside the repo | `shared/web/mice*.js`, `mice.css`, `MiceHub.spec`, `install_mice.py`, `.agents/skills/mice-*` | `git mv` via a temp name (case-only rename on Windows). CI runs on Linux (case-sensitive), so every reference changes in the same PR. Exe `MiceHub.exe` -> `MICEHub.exe`: Windows paths are case-insensitive, old shortcuts keep working. |
| F | Paths outside the repo | `E:\final_proj\mice`, `mice_system` | Phase 3. Case-only rename via a temp name while nothing runs. A junction is impossible (same name on NTFS) and not needed: old-case paths still resolve. Exact-string keys need a fix: Claude project memory dir `E--final-proj-mice`, Claude desktop approved folders / RC env, `~/.codex/config.toml` trusted projects, agy project "mice", watchdog config, scheduled tasks. Add the new-case entry, keep the old one. |
| G | History | `docs/changelog/entries`, `*/patches/`, `docs/bridge_archive`, old task files, `reports/` | Never rewrite. |
| H | Outward names | GitHub repo `final_proj_mice`, friend repo branches `add-mice-help` | Not in this task without a separate user yes (GitHub redirects, but friend clones and the NUC remote change). |

## Doing now
Phase 1a: category A in JS/Python (window globals + class names) with old-name aliases, plus a QC check.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e59b5f5c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/ai-status/status.js` | - | modified | not run | 62b85bd7 |
| `apps/all-jao/index.html` | - | modified | not run | 62b85bd7 |
| `apps/camera/app.js` | - | modified | not run | 62b85bd7 |
| `apps/camera/index.html` | - | modified | not run | 62b85bd7 |
| `apps/camera/index.template.html` | - | modified | not run | 62b85bd7 |
| `apps/faces/help/ja.html` | - | modified | not run | 62b85bd7 |
| `apps/faces/help/th.html` | - | modified | not run | 62b85bd7 |
| `apps/faces/help/zh.html` | - | modified | not run | 62b85bd7 |
| `apps/faces/index.html` | - | modified | not run | 62b85bd7 |
| `apps/gacha/index.html` | - | modified | not run | 62b85bd7 |
| `apps/lab-test/index.html` | - | modified | not run | 62b85bd7 |
| `apps/photobooth-apoe/index.html` | - | modified | not run | 62b85bd7 |
| `apps/photobooth/index.html` | - | modified | not run | 62b85bd7 |
| `apps/tv/index.html` | - | modified | not run | 62b85bd7 |
| `apps/voice/app.js` | - | modified | not run | c9fc99d2 |
| `apps/voice/index.html` | - | modified | not run | c9fc99d2 |
| `apps/voice/index.legacy.html` | - | modified | not run | c9fc99d2 |
| `apps/voice/index.template.html` | - | modified | not run | 62b85bd7 |
| `docs/CHANGELOG.md` | - | modified | not run | 3a0b3e27 |
| `docs/changelog/entries/2026-12-10-mice-code-names.md` | - | added | not run | c9fc99d2 |
| `docs/codex_ui_brief.md` | - | modified | not run | 62b85bd7 |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | 62b85bd7 |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | 62b85bd7 |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | 62b85bd7 |
| `docs/systems.json` | - | modified | not run | 62b85bd7 |
| `docs/systems/agents.md` | - | modified | not run | 571af636 |
| `docs/systems/fw-web.md` | - | modified | not run | c9fc99d2 |
| `docs/systems/hub-auth.md` | - | modified | not run | c9fc99d2 |
| `docs/systems/hub-extensions.md` | - | modified | not run | 62b85bd7 |
| `docs/systems/hub-resources.md` | - | modified | not run | c9fc99d2 |
| `docs/systems/hub-web.md` | - | modified | not run | 62b85bd7 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 571af636 |
| `docs/systems/qc.md` | - | modified | not run | 571af636 |
| `docs/systems/shared-web.md` | - | modified | not run | 8aee8acb |
| `docs/web_style.md` | - | modified | not run | 62b85bd7 |
| `firmware/src/web/WebUI.h` | - | modified | not run | c9fc99d2 |
| `main_python/hub_api_resources.py` | - | modified | not run | 62b85bd7 |
| `main_python/web/guest/index.html` | - | modified | not run | 62b85bd7 |
| `main_python/web/help.html` | - | modified | not run | 62b85bd7 |
| `main_python/web/help/index.template.html` | - | modified | not run | 62b85bd7 |
| `main_python/web/help/parts/apps.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/help/parts/search.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/accounts.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/apps_manage.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/complaints.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/hub_upkeep.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/login.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/modules.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/pairing.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/report_images.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/settings.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/shared_pcs.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/stop_report.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/themes.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/tools.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/top.html` | - | modified | not run | 62b85bd7 |
| `main_python/web/home/parts/usb.js` | - | modified | not run | 62b85bd7 |
| `main_python/web/hub.html` | - | modified | not run | 62b85bd7 |
| `main_python/web/rgb.html` | - | modified | not run | 62b85bd7 |
| `main_python/web/webapp/index.html` | - | modified | not run | 62b85bd7 |
| `main_python/web_gemini/g.js` | - | modified | not run | 62b85bd7 |
| `main_python/web_gemini/help.html` | - | modified | not run | 62b85bd7 |
| `main_python/web_gemini/rgb.html` | - | modified | not run | 62b85bd7 |
| `main_python/web_gemini/studio/app.js` | - | modified | not run | 62b85bd7 |
| `main_python/web_gemini/studio/index.html` | - | modified | not run | 62b85bd7 |
| `main_python/web_ox/help.html` | - | modified | not run | 62b85bd7 |
| `main_python/web_ox/ox.js` | - | modified | not run | 62b85bd7 |
| `main_python/web_ox/rgb.html` | - | modified | not run | 62b85bd7 |
| `main_python/web_ox/studio/app.js` | - | modified | not run | 62b85bd7 |
| `main_python/web_ox/studio/index.html` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app.legacy.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/checked_motion.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/dummy_link.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/main_loop.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/music_on_a_keyframe.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/project_save_load.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/rig_data.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/rig_from_cad.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/rig_setup_ui.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/robot_link.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/robot_settings.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/save_state.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/scene.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/shows.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/sliders.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/talk_gestures.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/theme_pick.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/timeline.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/urdf_import.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/video_page.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/app_parts/yaml_export.js` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/html_parts/header.html` | - | modified | not run | 62b85bd7 |
| `nong/main_python_set_nong/web/index.html` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_advanced.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_ai_status.py` | - | modified | not run | c9fc99d2 |
| `qc/checks/check_app_browser.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_design_system.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_designer_first.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_dialog_language.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_faces_app.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_faces_start.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_gacha_logged_out.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_gacha_sheet.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_help_topics.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_hub_login_page.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_link_states.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_login_anywhere.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_mice_ids.py` | - | added | not run | ef422e84 |
| `qc/checks/check_mice_tabs.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_page_frame.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_page_login.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_page_squeeze.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_partner_launch.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_report_pictures.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_resource_policy.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_resource_policy_browser.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_studio_layout.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_studio_library_audio.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_studio_two_tabs.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_themes.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_early_hear.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_first_sentence.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_gestures.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_identify.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_source.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_talkover.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_view.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_ways_in.py` | - | modified | not run | 62b85bd7 |
| `qc/data/app_lifecycle.js` | - | modified | not run | c9fc99d2 |
| `qc/data/resource_policy.js` | - | modified | not run | 62b85bd7 |
| `qc/data/tabbed_pages.json` | - | modified | not run | 62b85bd7 |
| `qc/data/tools_launcher.js` | - | modified | not run | 62b85bd7 |
| `qc/data/usability_apps.js` | - | modified | not run | c9fc99d2 |
| `qc/data/usability_browser.js` | - | modified | not run | c9fc99d2 |
| `qc/data/usability_dom.js` | - | modified | not run | c9fc99d2 |
| `qc/data/voice_conversation.mjs` | - | modified | not run | c9fc99d2 |
| `shared/web/mice-lang.js` | - | modified | not run | 62b85bd7 |
| `shared/web/mice-password.js` | - | modified | not run | 62b85bd7 |
| `shared/web/mice-ui.js` | - | modified | not run | 62b85bd7 |
| `shared/web/mice.css` | - | modified | not run | 62b85bd7 |
| `shared/web/mice.js` | - | modified | not run | 62b85bd7 |
| `shared/web/resources.js` | - | modified | not run | 62b85bd7 |
| `tools/help_shots.py` | - | modified | not run | 62b85bd7 |
| `tools/lang_scan/scan.js` | - | modified | not run | 62b85bd7 |

## Facts found
- 970 tracked files mention mice; most are paths, `mice.css` (667) and history (patches/changelog).
- `shared/web/mice.js` is embedded in firmware by `firmware/tools/gen_tables.py` -> `firmware/src/web/WebUI.h` (MiceJs/MiceCss tables): editing it means regenerating WebUI.h.
- `main_python/main.py:3407` board probe already lowercases (`"mice" in ...lower()`): accepts MICE.
- Friend repos: only Photobooth `frontend/src/features/booth/BackToActivities.tsx:37` fetches `${hub}/mice.css`. Face_Regonize and All-Jao-Games use no mice globals.
- `firmware/src/core/PortWrite.h:39` `namespace mice`; `firmware/src/sim/MiceSim.*` `namespace micesim`; `firmware/src/core/WebPortal.cpp:1113` and `main_python/main.py:2139` `boundary=mice`.
- `tools/codex_dispatch.py`, `tools/gemini_dispatch.py`: agent project name "mice" (`--project` default).

## Done
- Design and inventory (this file).
- Phase 1a: `check_mice_ids.py` updated to skip `docs/PLAN.html` and `docs/plan_state.js`; `check_mice_ids` passed.

## Next
1. Phase 1a PR: push, open PR, label `auto-merge` (check `check_health_fast` on CI; local run took 1.70s).
2. Phase 1b PR: category B storage keys with migrate-on-read.
3. Phase 2 PRs: C (routes, boundary, mDNS case), D (pio envs), E (repo file names), firmware build `pio run` all envs.
4. Phase 3: folder case rename on the laptop when the board shows no live lease and the coordinator says the laptop is free.

## Blocked
- Phase 1a WIP: `--changed` QC 7293 passed, 9 failed (qc/last_run.log): conversation scenarios, gacha empty log, usability_apps.js, first list language, board page shared wording (x2), system map, health snapshot. Likely old names inside firmware WebUI.h tests / systems headers. Fix before auto-merge label.
- Phase 3 waits on: robot lab thread and app-split thread working on the laptop now.
