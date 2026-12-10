# Port Nong Studio per-motion over-acceleration tick

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:studio-over-accel-1210
Conversation: studio-over-accel-1210
Lease-until: 2026-12-11 05:15 +0700
Status: doing
Updated: 2026-12-11 04:36 +0700
Branch: claude/studio-over-accel-1210
Last commit: 1a018569
Plan: -

## Goal
Port ONLY the Nong Studio per-motion over-acceleration tick from local branch `task/rl-video-1203` (commits `1a173599`, `80ec1f17`, records in `3ed4eab3`) onto `claude/studio-over-accel-1210` from `origin/main` (`4548dc25`). Rule: a ticked motion on a real module asks confirmation only when speed is above the servo spec. Rebuild built files (`tools/build_web.py`, `tools/systems.py build`, `tools/changelog.py build`), prove `check_over_accel` with `tools/sabotage.py`, run scoped QC, push, open PR with `auto-merge`.

## Doing now
Committing the 5 Help translations (`th`/`zh`/`ja`) + `docs/systems/qc.md`, pushing to `origin/claude/studio-over-accel-1210`, releasing lease (`--done`), and verifying `auto-merge` on PR #422.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c97d1ee4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/studio/help/en.html` | - | modified | not run | c3ace33e |
| `apps/studio/help/ja.html` | - | modified | not run | c3ace33e |
| `apps/studio/help/th.html` | - | modified | not run | c3ace33e |
| `apps/studio/help/zh.html` | - | modified | not run | c3ace33e |
| `docs/CHANGELOG.md` | - | modified | not run | c3ace33e |
| `docs/PLAN.html` | - | modified | not run | c3ace33e |
| `docs/changelog/entries/2026-12-11-studio-over-accel-tick.md` | - | added | not run | c3ace33e |
| `docs/experiments/experiment-records.md` | - | modified | not run | c3ace33e |
| `docs/plan_state.js` | - | modified | not run | c3ace33e |
| `docs/systems/agents.md` | - | modified | not run | c3ace33e |
| `docs/systems/hub-web.md` | - | modified | not run | c3ace33e |
| `docs/systems/motion-smooth.md` | - | modified | not run | c3ace33e |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `docs/systems/studio.md` | - | modified | not run | c3ace33e |
| `main_python/web/help.html` | - | modified | not run | c3ace33e |
| `main_python/web/help/parts/nong.html` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app.legacy.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/motion_smooth.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/music_on_a_keyframe.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/over_accel.js` | - | added | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/project_save_load.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/robot_link.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/timeline.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/video_motion_smooth.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/app_parts/yaml_export.js` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/html_parts/sequence.html` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/html_parts/video.html` | - | modified | not run | c3ace33e |
| `nong/main_python_set_nong/web/index.html` | - | modified | not run | c3ace33e |
| `qc/checks/check_over_accel.py` | - | added | not run | c3ace33e |
| `qc/data/video_group.cjs` | - | modified | not run | c3ace33e |
| `shared/web/lang/help/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/zh.json` | - | modified | not run | uncommitted |
| `tools/web_build.json` | - | modified | not run | c3ace33e |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `nong/main_python_set_nong/web/app_parts/over_accel.js`: `OverAccelPolicy` (`RIG.servoAccel` soft limit vs `RIG.servoMaxDps` hard speed spec; `hardAccel()` returns `null` when unmeasured). `confirmForRobot()` prompts user-present confirm ONLY when `r.hardSpeedOver.length` is non-empty when ticked; speed within spec needs no confirm.
- `qc/checks/check_over_accel.py`: tests unticked rejection, ticked soft-over sim pass, ticked real-module no-confirm when speed <= spec, ticked real-module confirm when speed > spec, YAML `allow_over_accel` roundtrip, and 4-lang Help.
- `docs/experiments/experiment-records.md`: Entaneer `candidate_91` / `candidate_full` simulation & MuJoCo validation receipts from `3ed4eab3`.

## Done
- Ported over-accel feature files from `task/rl-video-1203` (`1a173599`, `80ec1f17`, `3ed4eab3`) onto `claude/studio-over-accel-1210` (`4548dc25`).
- Rebuilt web (`tools/build_web.py`: 8 outputs), changelog (`tools/changelog.py build` + `by`), and systems (`tools/systems.py build`).
- Proved `check_over_accel` with `tools/sabotage.py` (3 of 3 sabotages caught).
- Merged `origin/main` (`c97d1ee4`), added the 5 missing Help translations for the over-acceleration tick paragraph to `shared/web/lang/help/{th,zh,ja}.json`, and updated `docs/systems/qc.md`.
- Verified `python qc/run_qc.py --quiet check_visual_language`: all 3 `Per_motion_over_acceleration_t` failures on `help` (`th`/`zh`/`ja`) are resolved (159 passed; 6 local-only failures are unrelated pre-existing PC-camera `How is it mounted?` and local `All-Jao Games` strings not present on CI).
- Verified `python qc/run_qc.py --changed --quiet`: `QC PASS  2657 passed, 0 failed in 130.0s` (simulated/fake checks; no real hardware tested).

## Next
1. Wait for GitHub `quick-qc` and `full-qc` to auto-merge PR.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
