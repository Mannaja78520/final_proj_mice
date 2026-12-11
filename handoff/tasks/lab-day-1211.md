# Lab 2026-12-11: real nong checks, low risk first

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:ai-watch
Conversation: agy dispatch
Lease-until: 2026-12-11 19:02 +0700
Status: doing
Updated: 2026-12-11 18:17 +0700
Branch: claude/lab-day-1211
Last commit: d4d42b1f
Plan: -

## Goal
User 2026-12-11 (in the lab): continue the nong work. Real-robot items, lowest risk first.
Owner confirmation (area clear, e-stop) is needed before the first motion and each new kind of motion.

## Doing now
Joint test, bench-check and the four-view dance at caps 60-270 are run and recorded.
Waiting: the person reports knocks, noise or wrong moves; then the next item of queue B in lab-day.md.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 9fcd2bdc

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | uncommitted |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `apps/tv/app.json` | - | modified | not run | uncommitted |
| `apps/tv/help/en.html` | - | modified | not run | uncommitted |
| `apps/tv/help/help.json` | - | modified | not run | uncommitted |
| `apps/tv/help/ja.html` | - | modified | not run | uncommitted |
| `apps/tv/help/th.html` | - | modified | not run | uncommitted |
| `apps/tv/help/zh.html` | - | modified | not run | uncommitted |
| `apps/tv/index.html` | - | modified | not run | uncommitted |
| `config/ai_agents.json` | - | modified | not run | uncommitted |
| `config/ai_watch.json` | - | modified | not run | uncommitted |
| `config/handoff_fields.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/start_here.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-05-adaptive-activity-toolbar.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-05-device-neutral-labels.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-ai-watch-split.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-claude-quota-history.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-rl-songs-1211.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-rules-ecc-1211.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-video-waist-drift.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | lab results 2026-12-11 | modified | changed QC | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | - | modified | not run | uncommitted |
| `docs/systems/full-test.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-alone.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-web.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `docs/systems/rl-compare.md` | - | modified | not run | uncommitted |
| `handoff/tasks/adaptive-activity-toolbar.md` | - | added | not run | uncommitted |
| `handoff/tasks/ai-watch-split-1211.md` | - | added | not run | uncommitted |
| `handoff/tasks/device-neutral-guest-labels.md` | - | added | not run | uncommitted |
| `handoff/tasks/lab-day.md` | experiment queue by safety | modified | changed QC | uncommitted |
| `handoff/tasks/rl-songs-1211.md` | - | added | not run | uncommitted |
| `handoff/tasks/video-waist-drift.md` | - | added | not run | uncommitted |
| `main_python/launchers/Remote & Monitor.bat` | - | added | not run | uncommitted |
| `main_python/launchers/TV Remote.bat` | - | deleted | not run | uncommitted |
| `main_python/web/help.html` | - | modified | not run | uncommitted |
| `main_python/web/help/parts/hub.html` | - | modified | not run | uncommitted |
| `main_python/web/home/parts/apps_manage.html` | - | modified | not run | uncommitted |
| `main_python/web/home/parts/apps_manage.js` | - | modified | not run | uncommitted |
| `main_python/web/home/parts/home.html` | - | modified | not run | uncommitted |
| `main_python/web/home/parts/tools.html` | - | modified | not run | uncommitted |
| `main_python/web/hub.html` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/app.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/app.legacy.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/app_parts/video_body_motion.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/web/video_follow.json` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_calibration.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_completion.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_fallback.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | - | modified | not run | uncommitted |
| `qc/checks/check_end_guard.py` | - | added | not run | uncommitted |
| `qc/checks/check_gemini_guard.py` | - | modified | not run | uncommitted |
| `qc/data/video_group.cjs` | - | modified | not run | uncommitted |
| `shared/web/lang/en.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/en.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/zh.json` | - | modified | not run | uncommitted |
| `shared/web/lang/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/zh.json` | - | modified | not run | uncommitted |
| `shared/web/mice-ui.js` | - | modified | not run | uncommitted |
| `tools/ai_advisor.py` | - | modified | not run | uncommitted |
| `tools/ai_watch.py` | - | modified | not run | uncommitted |
| `tools/end_guard.py` | - | added | not run | uncommitted |
| `tools/gemini_guard.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_lease.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/agents.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/burn.py` | - | added | not run | uncommitted |
| `tools/limitwatch/calibration.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/jobs.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/planner.py` | - | added | not run | uncommitted |
| `tools/limitwatch/quota.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- nong #67 at 192.168.137.75, fw 1.0.0, just powered on (up 23 s); WiFi ping 20/20, 6-173 ms.
- PACE NORMAL cap is 190 deg/s on the board (lab-day text and firmware default say 60; setting not changed): give every test move its own T, start slow, ramp slowly.
- /data/sequences is empty. Raw: .local/lab_1211/readonly_start.txt.
- RS485 adapter not plugged in; COM10 is the other project, do not touch.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Small single-joint moves (+-10 deg, 2 s) with .local/lab_1211/small_moves.py.
2. stop-chooser: RELAX while a person holds the arms.
3. Studio rig vs robot at 3 poses; palm flip; saved motions.
4. Dances, then RL songs at low speed. Fast music pace last.
5. Records in docs/experiments/experiment-records.md, PR.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
