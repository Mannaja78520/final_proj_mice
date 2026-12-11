# RL in simulation for the last clip without RL (Entaneer the First, ctfNcvYev_U)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:rl-songs4-1212
Conversation: bc8b80d2-2f84-4bed-a78e-ae2cd84dc80e
Lease-until: 2026-12-12 01:13 +0700
Status: doing
Updated: 2026-12-12 00:28 +0700
Branch: claude/rl-songs4-1212
Last commit: -
Plan: -

## Goal
User 2026-12-12: "แล้ว RL คลิปที่เหลือล่ะ ไม่ต้องทำในแลปหนิ หาผลมาเพื่อเอาไปทดลองครบหมดแล้วหรอ". Run every cheer/lab clip that still has no RL run, SIMULATION ONLY (no robot). Audit: 6 playlist clips (results/cheer/clips.json): 9xOEOfDo7NA, hgB_vo7PEdw, YJwyYWiMWHI (PR 444), I0lCxX8373M + CLG7VdVhhLM (rl-compare-1027), ctfNcvYev_U Entaneer the First = NO RL run yet. Lab songs entaneer_the_first/la_phu_phing/mor_chor_ramluek done in rl-songs-1211. Same settings as rl-songs3-1211. Never delete/overwrite RL data or checkpoints. Private outputs: MAIN/.local/rl_songs4_1212/. Script: MAIN/.local/rl_songs4_1212/run_clip.py <dance> <prefix> <round_dir>.

## Doing now
Running RL r1 for `entaneer_first_center_candidate_30fps` (YouTube `ctfNcvYev_U`, prefix `ef`, 10 PPO rounds, `servo_5mm`) via `MAIN/.local/rl_songs4_1212/run_clip.py`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: origin/main cf519fae

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/rl-songs4-1212.md` | claim lease, record GPU/ref facts, start r1 | done | not run | this checkpoint |
| `docs/experiments/experiment-records.md` | append 2026-12-12 RL sim results for ctfNcvYev_U | pending | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-rl-songs4-1212.md` | changelog entry | pending | not run | uncommitted |
| `docs/CHANGELOG.md` | rebuild changelog | pending | not run | uncommitted |

## Facts found
- `MAIN/.local/perf/BENCH_LOCK` is free; GPU is NVIDIA GeForce RTX 5070 Ti Laptop GPU (0% util, 0 MiB used, `torch.cuda.is_available() == True`).
- Reference `MAIN/.local/rl_playlist_1030/references/entaneer_first_center_candidate_30fps` (`ctfNcvYev_U`): 5682 raw samples (29.97 fps, 189.57 s total, active 5.01-184.75 s), 5170 valid, 218 uncertain, 1314 keys, 0 retarget hits; `center_candidate` (`anchorX=0.5`, `max_people=10`, identity unaudited).
- Lease claimed locally for `gemini:rl-songs4-1212` (branch not pushed per coordinator instructions).

## Done
- Step 1: Verified `BENCH_LOCK` free, GPU idle, and `entaneer_first_center_candidate_30fps` reference metadata.

## Next
1. Wait for `run_clip.py entaneer_first_center_candidate_30fps ef r1` to finish; check stop rule (last-round gain < 2%).
2. Append results to `docs/experiments/experiment-records.md`, add changelog, run `qc/run_qc.py --changed --quiet`, and commit locally.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
