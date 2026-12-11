# Video dance waist drifts to one side

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:ai-watch
Conversation: agy dispatch
Lease-until: 2026-12-11 17:58 +0700
Status: doing
Updated: 2026-12-11 17:13 +0700
Branch: claude/video-waist-drift
Last commit: -
Plan: -

## Goal
"ทำไมหุ่นมันหันขวาตลอด" / "ดูให้ครบ 4 มุมแล้วเอามาทำ": stop the waist drifting in dance-from-video.

## Doing now
Record results, run --changed QC, open PR.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `nong/main_python_set_nong/web/app_parts/video_body_motion.js` | heading anchor | done | check_video_group 61/0, sabotage red | this checkpoint |
| `nong/main_python_set_nong/web/video_follow.json` | headingAnchorDegrees 10 | done | same | this checkpoint |
| `nong/main_python_set_nong/web/app.js` | built | done | same | this checkpoint |
| `nong/main_python_set_nong/web/app.legacy.js` | built | done | same | this checkpoint |
| `qc/data/video_group.cjs` | drift check | done | red with limit 1000 | this checkpoint |
| `docs/changelog/entries/2026-12-11-video-waist-drift.md` | entry | done | check_changelog | this checkpoint |
| `docs/CHANGELOG.md` | built | done | check_changelog | this checkpoint |
| `docs/experiments/experiment-records.md` | numbers | done | n/a | this checkpoint |
| `handoff/tasks/video-waist-drift.md` | this task | doing | n/a | this checkpoint |

## Facts found
- video_body_motion.js VideoTemporalPolicy: waist = heading + twist; heading summed hip turns without bound.

## Done
- Fix and check (see File status). Four-view numbers in docs/experiments/experiment-records.md.

## Next

- 2026-12-11 watchdog: evidence in experiment-records.md; waiting for the user to rerun login_robot.py, then .local/lab_1211/scan_test.py (no motion), then upload c4_split60 and play section by section (post safety message first).
1. Open PR, label auto-merge when green.

## Blocked
- nothing
