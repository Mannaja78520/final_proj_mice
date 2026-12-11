# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: codex
Queue-reason: failover
Queue: auto
Conversation: auto-202612112139
Lease-until: 2026-12-12 05:27 +0700
Status: doing
Updated: 2026-12-12 04:42 +0700
Branch: claude/mice-ids-1210
Last commit: ebfe96ff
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
Reconcile this task with origin/main at 60763c54 (#448) and the merged #405. Ask the read-only advisor once whether any in-repo phase 2b work fits the recorded decision gate.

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
| `docs/systems/studio.md` | - | modified | not run | 5ddad7de |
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
| `qc/checks/check_mice_ids.py` | - | added | not run | 82eedc39 |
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
- 2026-12-12 04:33 +0700 codex:ai-watch takeover: startup scheduled-task creation denied; live board fetch denied on .git/FETCH_HEAD and GitHub rate-limited, so PR/CI unverified. Requested take ran for all 15 tasks; eight existing done statuses preserved. Session policy restricts .git to reads: no task branch/WIP commit/push possible. No source/test/hardware/outside-repo or training-process changes. Yield at the recorded blocker; next step requires writable Git metadata.
- 2026-12-12 04:18 +0700 resume: reread Doing now/Next for all 15 requested tasks; all seven unfinished resume checks returned CLAIM. Startup scheduled-task creation denied again. Live board could not fetch Git or read GitHub; PR/CI unknown. Session still restricts .git to read access; required branch/WIP/push unavailable. Existing yield retained; no source/test/hardware/outside-repo or training-process action. Read newer claude/mice-ids-status-1212 task: phase 2b explicitly waits for user choice (recommended keep filenames/URLs); phase 3 requires coordinator clearance and outside-repo changes prohibited by current scope.
- 2026-12-12 04:10 +0700 takeover: ran requested take as codex:ai-watch. Live board could not fetch Git (FETCH_HEAD denied) or read GitHub (rate limit); PR/CI unknown. Session policy makes .git read-only, so task branches/WIP/push remain blocked. Startup scheduled-task creation denied. Preserved existing edits; no source/test/hardware/outside-repo changes or training-process action.
- Live board 2026-12-12 02:59 +0700: fetch denied on .git/FETCH_HEAD; GitHub rate-limited, so PR/CI unknown. Startup scheduled-task creation failed with PermissionDenied. Session permission policy allows only reading .git; do not repeat blocked Git writes.
- Resume check returned NEWER_HEAD 4665fe25; read its task from Git without resetting. Those notes are older than the already-reconciled a77d5b2b status notes; do not replay phase 1.
- Resume 2026-12-12: reread Doing now/Next for all 12 named tasks. pc_assistant_ensure again failed with PermissionDenied; creating codex/takeover-1212 again failed to create its .git ref lock. Same-error-twice stop rule applies. Board could not fetch Git or read GitHub; no fresh PR/CI verdict.
- Reconciliation: Local branch claude/mice-ids-status-1212 at a77d5b2b has newer notes: phases 1a/1b/2a recorded merged in #405; phase 2b awaits the user decision and phase 3 needs an idle laptop. This is local historical evidence, not a fresh GitHub result. Read that task via git show before resuming; do not repeat phase 1.
- Takeover 2026-12-12: live board could not fetch (.git/FETCH_HEAD denied) or read GitHub (rate limit). Isolated worktree/branch creation also denied on .git/refs/heads/codex/takeover-1212.lock. No new PR/CI claim is possible.
- Local-only QC fails (not the rename): `check_health_fast` (timing, red on clean main on this PC); `check_visual_language` camera th/zh/ja (red on main); Help Thai in en/zh/ja appears only in worktrees under `E:\final_proj\mice` because the hub then finds the friend apps (All-Jao, Reconize) beside the repo and their Help quotes Thai game names; a worktree in TEMP or CI does not list them.
- Sweep scripts: `$TEMP/mice_ids/rename1a.py`, `rename1b.py` (idempotent: they skip alias lines and fallback reads). Re-run after each rebase on main.
- 970 tracked files mention mice; most are paths, `mice.css` (667) and history (patches/changelog).
- `shared/web/mice.js` is embedded in firmware by `firmware/tools/gen_tables.py` -> `firmware/src/web/WebUI.h` (MiceJs/MiceCss tables): editing it means regenerating WebUI.h.
- `main_python/main.py:3407` board probe already lowercases (`"mice" in ...lower()`): accepts MICE.
- Friend repos: only Photobooth `frontend/src/features/booth/BackToActivities.tsx:37` fetches `${hub}/mice.css`. Face_Regonize and All-Jao-Games use no mice globals.
- `firmware/src/core/PortWrite.h:39` `namespace mice`; `firmware/src/sim/MiceSim.*` `namespace micesim`; `firmware/src/core/WebPortal.cpp:1113` and `main_python/main.py:2139` `boundary=mice`.
- `tools/codex_dispatch.py`, `tools/gemini_dispatch.py`: agent project name "mice" (`--project` default).

## Done
- This takeover: ran startup helper, read HANDOFF and all 15 tasks, ran live board and take for every named task. Preserved eight existing done statuses and all prior edits. No source edits, tests, training stops or outside-repo edits.
- Resume checkpoint: repeated startup and isolated-branch attempt, checked four unfinished tasks with --seen ba3eb89c; no source edit or test. WIP commit/push remains impossible.
- 2026-12-12 codex:ai-watch: read task, ran requested take command, preserved earlier evidence and existing done status; no code, hardware, friend-repo or training-job changes.
- Design and inventory (this file).
- Phase 1a PR #400 (branch claude/mice-ids-1210): code names -> MICE, alias lines, `check_mice_ids` (sabotage 2/2).
- Phase 1b PR #405 (branch claude/mice-keys-1210, stacked on 1a): browser keys -> MICE names, one-time copy in mice.js, fallback reads, `check_mice_keys` (sabotage 2/2). `--changed` 7960 passed, 5 failed, all also red on main or caused by this PC.

## Next
- Resume scoped unfinished work in a session permitting Git metadata writes. First reconcile remote heads and existing edits, then create the task branch/worktree and commit handoff changes. Retain existing done statuses and all lab/user gates.
- After yield: use a session with writable Git metadata, make the required in-repo task branch/worktree, and commit these uncommitted handoff updates before source work. Keep every robot/user-decision gate and do not edit outside this repo.
- Takeover gate: first restore normal Git write access, create an in-repo task worktree, reconcile current branch/remote state, then continue the scoped steps below. WIP commit/push could not be made in this restricted session.
1. Read the newer task at claude/mice-ids-status-1212 (a77d5b2b); its recorded phase 1a/1b/2a completion supersedes this older plan.
2. Phase 2b is parked pending the user decision recorded there. Preserve compatibility.
3. Outside-repo path/config changes are prohibited by the latest takeover instruction.
4. Phase 3: folder case rename on the laptop when the board shows no live lease and the coordinator says the laptop is free.

## Blocked
- Current session: Git metadata is read-only by permission policy; no branch, WIP commit or push possible. Startup helper also lacks scheduled-task permission. No pushed lease acquired.
- Session: .git is read-only; no branch, commit or push. pc_assistant_ensure.py failed creating its scheduled task (PermissionDenied). The last instruction "40 s wait before send in C" has no identified file/script; clarification requested. No live lease acquired.
- Phase 1a WIP: `--changed` QC 7293 passed, 9 failed (qc/last_run.log): conversation scenarios, gacha empty log, usability_apps.js, first list language, board page shared wording (x2), system map, health snapshot. Likely old names inside firmware WebUI.h tests / systems headers. Fix before auto-merge label.
- Phase 3 waits on: robot lab thread and app-split thread working on the laptop now.
