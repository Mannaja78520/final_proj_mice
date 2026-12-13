# RL in simulation for the last clip without RL (Entaneer the First, ctfNcvYev_U)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: bc8b80d2-2f84-4bed-a78e-ae2cd84dc80e
Lease-until:
Status: done
Updated: 2026-12-12 01:04 +0700
Branch: claude/rl-songs4-1212
Last commit: 99aa4a0c
Plan: -

## Goal
User 2026-12-12: "แล้ว RL คลิปที่เหลือล่ะ ไม่ต้องทำในแลปหนิ หาผลมาเพื่อเอาไปทดลองครบหมดแล้วหรอ". Run every cheer/lab clip that still has no RL run, SIMULATION ONLY (no robot). Audit: 6 playlist clips (results/cheer/clips.json): 9xOEOfDo7NA, hgB_vo7PEdw, YJwyYWiMWHI (PR 444), I0lCxX8373M + CLG7VdVhhLM (rl-compare-1027), ctfNcvYev_U Entaneer the First = NO RL run yet. Lab songs entaneer_the_first/la_phu_phing/mor_chor_ramluek done in rl-songs-1211. Same settings as rl-songs3-1211. Never delete/overwrite RL data or checkpoints. Private outputs: MAIN/.local/rl_songs4_1212/. Script: MAIN/.local/rl_songs4_1212/run_clip.py <dance> <prefix> <round_dir>.

## Doing now
Done RL r1 training, board export, PASS replay, experiment record, and changelog; running `qc/run_qc.py --changed --quiet` and committing locally on `claude/rl-songs4-1212`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: cf519fae

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | rebuilt with rl-songs4-1212 entry | done | pending qc --changed | uncommitted |
| `docs/changelog/entries/2026-12-12-rl-songs4-1212.md` | changelog entry for ctfNcvYev_U RL sim | done | pending qc --changed | uncommitted |
| `docs/experiments/experiment-records.md` | added 2026-12-12 RL sim section for ctfNcvYev_U | done | pending qc --changed | uncommitted |
| `handoff/tasks/rl-songs4-1212.md` | task progress, facts, and final evidence | done | pending qc --changed | this checkpoint |

## Facts found
- `MAIN/.local/perf/BENCH_LOCK` was free; GPU is NVIDIA GeForce RTX 5070 Ti Laptop GPU (`cuda: True`).
- Reference `MAIN/.local/rl_playlist_1030/references/entaneer_first_center_candidate_30fps` (`ctfNcvYev_U`): 5388 loaded frames (179.75 s active span of 189.57 s video, 5682 raw samples at 29.97 fps), `arm_ok` 0.830, 1314 keys, 0 retarget hits; `center_candidate` (`anchorX=0.5`, `max_people=10`, identity unaudited).
- Because the clip is ~180 s (989 exported keys across 15 chained files), largest YAML size is 6806 B (`ef120_`), 8812 B (`ef240_`), and 10670 B (`ef000_`) — `ef240_` and `ef000_` exceed the 8 KB old-firmware caution threshold.

## Done
- Step 1: Verified `BENCH_LOCK` free, GPU idle, and `entaneer_first_center_candidate_30fps` reference metadata.
- Step 2: Ran `MAIN/.local/rl_songs4_1212/run_clip.py entaneer_first_center_candidate_30fps ef r1` (10 PPO rounds, `servo_5mm`, 1613.4 s `record.wallS`, 1302.6 s train, 1894 s full RL+video): `planner_music` 50.46 deg (raw 52.23, lift follow 37%) -> `rl` 9.29 deg (raw 16.18, `liftCorr` 0.988, lift follow 99%, jerk 20984, min gap 21.4 mm, Studio 0), `hybrid` 9.22 deg (raw 16.11, Studio 0), `rl_smooth` 9.44 deg, `hybrid_smooth` 9.38 deg.
- Board `ef*` from `hybrid` (989 keys, 15 files/cap): `check_pass.py` 0 frames < 5 mm and 0 Studio flags on `ef120_` (321.7 s, 22.4 mm), `ef240_` (213.1 s, 18.6 mm), and `ef000_` (179.8 s, 18.7 mm, music deg 10.6, jerk 22619).
- Stop rule applied: last-round PPO gain was -0.43% (`r9->r10` 9.33->9.29 deg, < 2%); stopped at r1 (no r2).
- Step 3: Appended raw results, setup, caveats, and verdict to `docs/experiments/experiment-records.md`; added `docs/changelog/entries/2026-12-12-rl-songs4-1212.md` and rebuilt `docs/CHANGELOG.md`.

## Next
1. Coordinator: review local commits on `claude/rl-songs4-1212`, push branch, and open PR with `auto-merge`.
2. Lab day (optional, human-supervised): review private simulation previews in `MAIN/.local/rl_songs4_1212/r1/index.html`, audit multi-person identity on `ctfNcvYev_U`, and check >8 KB YAML file sizes on `ef240_`/`ef000_` before any robot test.

## Blocked
- nothing
