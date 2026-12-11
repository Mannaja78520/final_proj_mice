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
PR #433 conflict resolved, --changed QC green (1574/0), pushed for GitHub auto-merge.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `nong/main_python_set_nong/web/app_parts/video_body_motion.js` | heading anchor | done | --changed QC 1574/0 (incl. check_video_group 61/0, sabotage red) | `70e03c2b` |
| `nong/main_python_set_nong/web/video_follow.json` | headingAnchorDegrees 10 | done | --changed QC 1574/0 | `70e03c2b` |
| `nong/main_python_set_nong/web/app.js` | built | done | --changed QC 1574/0 | `70e03c2b` |
| `nong/main_python_set_nong/web/app.legacy.js` | built | done | --changed QC 1574/0 | `70e03c2b` |
| `qc/data/video_group.cjs` | drift check | done | --changed QC 1574/0, sabotage red with limit 1000 | `70e03c2b` |
| `docs/changelog/entries/2026-12-11-video-waist-drift.md` | entry | done | --changed QC 1574/0 (check_changelog) | `70e03c2b` |
| `docs/CHANGELOG.md` | rebuilt | done | --changed QC 1574/0 (check_changelog) | `7f9c5bce` |
| `docs/experiments/experiment-records.md` | numbers + merge conflict resolved | done | --changed QC 1574/0 | `7f9c5bce` |
| `docs/systems/agents.md` | rebuilt | done | --changed QC 1574/0 (check_systems) | `7f9c5bce` |
| `handoff/tasks/video-waist-drift.md` | this task | done | n/a | this checkpoint |

## Facts found
- video_body_motion.js VideoTemporalPolicy: waist = heading + twist; heading summed hip turns without bound.

## Done
- Fix and check (see File status). Four-view numbers in docs/experiments/experiment-records.md.
- Merged origin/main (`7f9c5bce`), resolved conflict in `docs/experiments/experiment-records.md`, rebuilt `docs/CHANGELOG.md` and `docs/systems/agents.md`.
- `python qc/run_qc.py --changed --quiet`: PASS 1574 passed, 0 failed in 101.7s.

## Next
1. GitHub runs `full-qc` and `auto-merge` squash-merges PR #433 when green.
- 2026-12-11 watchdog (lab-day, waits for user): evidence in experiment-records.md; waiting for the user to rerun login_robot.py, then .local/lab_1211/scan_test.py (no motion), then upload c4_split60 and play section by section (post safety message first).

## Blocked
- nothing
