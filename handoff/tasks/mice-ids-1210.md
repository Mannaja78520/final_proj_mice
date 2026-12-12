# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: gemini
Queue-reason: failover
Queue: auto
Conversation: e3e7859a-de44-4f11-8ba1-1c46af14766b
Lease-until: 2026-12-12 14:12 +0700
Status: doing
Updated: 2026-12-12 13:27 +0700
Branch: claude/mice-ids-1210
Last commit: efb1b56e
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
Idle — `python qc/run_qc.py --changed --quiet` completed (8310 passed, 3 voice-helper startup failures on this PC; `check_firmware_build`, `check_systems`, `check_design_system`, `check_css_tokens` all passed).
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
| `docs/BRIDGE.md` | - | modified | not run | 93455c32 |
| `docs/CHANGELOG.md` | - | modified | not run | 3a0b3e27 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-10-mice-code-names.md` | - | added | not run | c9fc99d2 |
| `docs/codex_ui_brief.md` | - | modified | not run | 62b85bd7 |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | 62b85bd7 |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | 62b85bd7 |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | 62b85bd7 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/system_integral.html` | - | modified | not run | 93455c32 |
| `docs/system_integral_state.js` | - | modified | not run | 93455c32 |
| `docs/systems.json` | - | modified | not run | 62b85bd7 |
| `docs/systems/agents.md` | - | modified | not run | 571af636 |
| `docs/systems/fw-web.md` | - | modified | not run | c9fc99d2 |
| `docs/systems/hub-auth.md` | - | modified | not run | c9fc99d2 |
| `docs/systems/hub-extensions.md` | - | modified | not run | 62b85bd7 |
| `docs/systems/hub-resources.md` | - | modified | not run | c9fc99d2 |
| `docs/systems/hub-web.md` | - | modified | not run | 62b85bd7 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 571af636 |
| `docs/systems/qc.md` | - | modified | not run | 571af636 |
| `docs/systems/shared-web.md` | - | modified | not run | 13c4cfef |
| `docs/systems/studio.md` | - | modified | not run | 5ddad7de |
| `docs/web_style.md` | - | modified | not run | 62b85bd7 |
| `firmware/src/web/WebUI.h` | - | modified | not run | c9fc99d2 |
| `firmware/tools/gen_tables.py` | - | modified | not run | 13c4cfef |
| `main_python/hub_api_resources.py` | - | modified | not run | 62b85bd7 |
| `main_python/main.py` | - | modified | not run | 13c4cfef |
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
| `qc/checks/check_advanced.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_ai_status.py` | - | modified | not run | c9fc99d2 |
| `qc/checks/check_app_browser.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_code_patches.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_css_tokens.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_danger.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_design_system.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_designer_first.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_dev_tools.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_dialog_language.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_faces_app.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_faces_start.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_gacha_logged_out.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_gacha_sheet.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_help_topics.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_hub_login_page.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_link_states.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_login_anywhere.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_mice_ids.py` | - | added | not run | 82eedc39 |
| `qc/checks/check_mice_tabs.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_no_data_loss.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_no_rainbow.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_onefile.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_page_frame.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_page_login.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_page_squeeze.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_partner_launch.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_pinned_mods.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_report_pictures.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_resource_policy.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_resource_policy_browser.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_responsive.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_scope.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_stale_build.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_studio_layout.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_studio_library_audio.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_studio_two_tabs.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_tab_hover.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_themes.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_ux_audit_round2.py` | - | modified | not run | 13c4cfef |
| `qc/checks/check_voice_early_hear.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_first_sentence.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_gestures.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_identify.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_source.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_talkover.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_voice_view.py` | - | modified | not run | 62b85bd7 |
| `qc/checks/check_ways_in.py` | - | modified | not run | 13c4cfef |
| `qc/data/app_lifecycle.js` | - | modified | not run | c9fc99d2 |
| `qc/data/resource_policy.js` | - | modified | not run | 62b85bd7 |
| `qc/data/tabbed_pages.json` | - | modified | not run | 62b85bd7 |
| `qc/data/tools_launcher.js` | - | modified | not run | 62b85bd7 |
| `qc/data/usability_apps.js` | - | modified | not run | c9fc99d2 |
| `qc/data/usability_browser.js` | - | modified | not run | c9fc99d2 |
| `qc/data/usability_dom.js` | - | modified | not run | c9fc99d2 |
| `qc/data/voice_conversation.mjs` | - | modified | not run | c9fc99d2 |
| `shared/web/MICE.css` | - | added | not run | 13c4cfef |
| `shared/web/mice-lang.js` | - | modified | not run | 62b85bd7 |
| `shared/web/mice-password.js` | - | modified | not run | 62b85bd7 |
| `shared/web/mice-ui.js` | - | modified | not run | 62b85bd7 |
| `shared/web/mice.css` | Rename to MICE.css | modified | not run | 13c4cfef |
| `shared/web/mice.js` | - | modified | not run | 62b85bd7 |
| `shared/web/resources.js` | - | modified | not run | 62b85bd7 |
| `tools/help_shots.py` | - | modified | not run | 62b85bd7 |
| `tools/lang_scan/scan.js` | - | modified | not run | 62b85bd7 |
| `tools/snapshot.py` | - | modified | not run | 13c4cfef |

Baseline for this resume: a35fc133.

## Facts found
- 2026-12-12: `tools/snapshot.py:127` restores archive paths literally. Existing archives contain `shared/mice.css`; preserve them and explicitly map that path to `shared/MICE.css` during restore.
- 2026-12-12: `shared/web/mice.css` feeds hub `GET /mice.css` (`main_python/main.py`) and firmware `web/MiceCss.h` (`firmware/tools/gen_tables.py:81`). Photobooth also requests `/mice.css`; keep that public URL.
- 2026-12-12: advisor on this resume says "continue unattended" does not choose phase 2b; keep blocked until explicit choice.
- 2026-12-12: advisor confirmed phase 2b must stop until the user chooses; recommended ?do not change?. No source edits were made.
- 2026-12-12: resumed from origin branch head f2c47f42. Live board read Git and GitHub. PR #405 is merged at 4037993b on origin/main, with quick-qc and full-qc successful. Origin/main handoff #448 leaves both gates in place, and the read-only Gemini review found no authorized next step.
- 2026-12-12 Codex resume: live board read Git and GitHub. Fetch and WIP push succeeded, so earlier Git permission failures no longer block work. Earlier takeover notes remain in ebfe96ff.
- GitHub confirms PR #405 merged at 4037993b, reachable from origin/main, with quick-qc and full-qc green. Handoff #448 at 60763c54 records the remaining gates. One read-only Gemini advisor call found no authorized phase 2b work before the user decision.
- Local-only QC fails (not the rename): `check_health_fast` (timing, red on clean main on this PC); `check_visual_language` camera th/zh/ja (red on main); Help Thai in en/zh/ja appears only in worktrees under `E:\final_proj\mice` because the hub then finds the friend apps (All-Jao, Reconize) beside the repo and their Help quotes Thai game names; a worktree in TEMP or CI does not list them.
- Sweep scripts: `$TEMP/mice_ids/rename1a.py`, `rename1b.py` (idempotent: they skip alias lines and fallback reads). Re-run after each rebase on main.
- 970 tracked files mention mice; most are paths, `mice.css` (667) and history (patches/changelog).
- `shared/web/mice.js` is embedded in firmware by `firmware/tools/gen_tables.py` -> `firmware/src/web/WebUI.h` (MiceJs/MiceCss tables): editing it means regenerating WebUI.h.
- `main_python/main.py:3407` board probe already lowercases (`"mice" in ...lower()`): accepts MICE.
- Friend repos: only Photobooth `frontend/src/features/booth/BackToActivities.tsx:37` fetches `${hub}/mice.css`. Face_Regonize and All-Jao-Games use no mice globals.
- `firmware/src/core/PortWrite.h:39` `namespace mice`; `firmware/src/sim/MiceSim.*` `namespace micesim`; `firmware/src/core/WebPortal.cpp:1113` and `main_python/main.py:2139` `boundary=mice`.
- `tools/codex_dispatch.py`, `tools/gemini_dispatch.py`: agent project name "mice" (`--project` default).

## Done
- 2026-12-12: Renamed `shared/web/mice-lang.js`, `mice-password.js`, `mice-ui.js` -> `shared/web/MICE-lang.js`, `MICE-password.js`, `MICE-ui.js`, kept `/mice-lang.js`, `/mice-password.js`, `/mice-ui.js` routes in `main_python/main.py`, updated 65 active references, rebuilt `docs/systems/`, and ran scoped QC (`check_systems`, `check_mice_ids`, `check_link_states`, `check_old_browser`, `check_page_login`: 120 passed, 0 failed).
- 2026-12-12: Renamed `shared/web/mice.js` -> `shared/web/MICE.js`, kept `/mice.js` + `/MICE.js` routes in `main_python/main.py`, updated `firmware/tools/gen_tables.py`, `tools/snapshot.py` (`shared/mice.js` -> `shared/MICE.js` restore alias), `qc/checks/`, and `docs/systems/`; scoped QC (`check_systems`, `check_mice_ids`, `check_link_states`, `check_old_browser`, `check_page_login`) passed (117 passed, 0 failed).
- 2026-12-12: Ran `python qc/run_qc.py --changed --quiet`: 8310 passed, 3 failed (all 3 voice-helper startup failures on this PC: `reading the voice store needs no login`, `a moving answer carries move AND module to the page`, `the real helper came up`; `check_firmware_build`, `check_systems`, `check_design_system`, `check_css_tokens` all passed).
- 2026-12-12: Verified scoped QC (`check_design_system`, `check_css_tokens`, `check_systems` — 128 passed, 0 failed) for `shared/web/MICE.css` rename.
- 2026-12-12: Added `MICE_*` PlatformIO envs (`MICE_nong`, `MICE_lift`, `MICE_cam`, `MICE_cam_s3`, `MICE_blank`, `MICE_dummy`, `MICE_gacha`, `MICE_module_firmware`, and `*_sim`) with `mice_*` `extends` aliases in `firmware/platformio.ini`.
- 2026-12-12: Renamed `shared/web/mice.css` -> `shared/web/MICE.css`, added `shared/mice.css` -> `shared/MICE.css` restore alias in `tools/snapshot.py`, updated `main_python/main.py` (keeping `/mice.css` route), `firmware/tools/gen_tables.py`, and `qc/checks/`, and regenerated `firmware/generated/MiceCss.h` and `docs/systems/`.
- 2026-12-12: inventoried active CSS readers and snapshot restore behavior; advisor recommended explicit old-path mapping, preserving archives unchanged.
- 2026-12-12: inventory found the shared CSS source has one hub consumer, one firmware generator, and an external Photobooth URL dependency; selected a repo-file rename while keeping the URL.
- 2026-12-12: Codex resumed at a35fc133; board showed the live lease. Renewed lease, ran PC Assistant ensure, and asked advisor once. Advisor says no phase 2b work without explicit user choice; no source files changed.
- 2026-12-12: resumed at newer head d02357ff; no implementation authorized because phase 2b still awaits the user choice. Worktree clean; PC Assistant ensure passed.
- 2026-12-12: verified current branch and clean worktree, ran PC Assistant ensure, asked the advisor once, and pushed handoff checkpoint 63b09b22. No source changes.
- Pushed resume checkpoint 557d17bc, verified merge evidence, and released the lease. This resume changed handoff metadata only.
- Reconciled local and remote handoffs, verified merge evidence, and pushed checkpoint 541249aa. This resume changed task metadata only.
- Design and inventory (this file).
- Phases 1a + 1b + 2a all MERGED in PR #405 (2026-12-11, quick-qc + full-qc green). PR #400 closed as superseded.
  - 1a: JS/Python code names -> MICE (`window.MICE`, `MICETheme`, `MICELogin`, `MICEAdv`, `MICELink`, `MICEGate`, `MICELang`, `MICEResources`...), old names kept as alias lines; `check_mice_ids`.
  - 1b: browser storage keys -> `MICE.lang`, `MICE_theme` ...; one-time copy in `shared/web/mice.js`, old keys read as fallback; `check_mice_keys`.
  - 2a: firmware `namespace MICE`, `MICEsim` (`src/sim/MICESim.*`), stream `boundary=MICE` (firmware + main.py); `pio run` 4 envs SUCCESS.
- Kept on purpose: OTA upload boundaries `----miceota` (hub_flash.py) and `----micehub` (main.py) so flashed boards still update; mDNS name `mice.local` stays lowercase (main.py compares Host lowercased; `MICE.local` already works).

## Next
1. Add explicit snapshot restore alias, rename the stylesheet source, update hub/firmware readers and checks, then regenerate and run scoped QC plus sabotage proof.
2. Continue phase 2b URL/build-name work with old URLs and env names supported; Photobooth code remains off limits.
2. Phase 3 LAST, laptop only, never the NUC: case-only folder rename `E:\final_proj\mice` -> `MICE` (and `mice_system`) via a temp name, only when `python tools/handoff.py board` shows no live lease and the coordinator confirms no other AI/thread works on the laptop. Then update exact-string keys: Claude memory dir `E--final-proj-mice`, RC approved folder/env, `~/.codex/config.toml` trusted projects, agy project "mice" (`tools/codex_dispatch.py`, `tools/gemini_dispatch.py` `--project` default), watchdog/PC Assistant config, scheduled tasks (`MiceAIWatch` name kept). Verify RC, hub, apps, watchdog.

## Blocked
- Phase 2b: active under the user's "do the work now" instruction; keep URL and build compatibility.
- Phase 3: coordinator clearance that the laptop is free and authorization for outside-repo path/config edits.
