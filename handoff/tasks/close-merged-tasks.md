# Close the board tasks whose work is already merged

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: simple
Queue: auto
Kind: project
Conversation: auto-20270102130823
Lease-until: 2027-01-02 13:53 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 13:08 +0700
Branch: claude/close-merged-tasks-0102
Last commit: -
Plan: -

## Goal
User 2027-01-02 (thread): share out the work that is left. The board shows about 55 tasks whose PR is merged and whose file is still open, so nobody can see what is really left. Done when `python tools/handoff.py tidy` lists only tasks with real work left.

## Requirements and decisions
- For each task of `python tools/handoff.py tidy`: read its Goal, Next and Blocked, and prove on GitHub and in the code of main that the Next steps were done.
- Done: `python tools/handoff.py tidy --close <name>`. Done except a step that needs the robot, a board, a camera, a person or an account: close it with `--left` and put that step in `handoff/tasks/lab-day.md` (robot, boards, cameras) or `handoff/tasks/leftover-verify-1223.md` (the rest), if it is not there yet.
- Real software work left: leave it open and write one clear Next step. Not sure: leave it open.
- Never touch a task with a live lease, and never delete experiment numbers.

## Objections
Checked `python tools/handoff.py board` and `python tools/handoff.py tidy`: `origin/main` (`a9a905fd`) already closed 44 merged tasks, leaving 17 open. Ten of those still have real software, PC, or ongoing daily work left, so they are left open. Only 7 are fully done or done except lab/person/friend steps.

## Doing now
Closed 7 merged tasks (`ai-watch-effort-by-phase`, `face-zones`, `lab-test-1219`, `real-robot-all-1223`, `tech-room-1224`, `voice-own-recording`, `voice-playful-1224`). Left 10 open.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4f44bed1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/archive/tasks_done.md` | archived 7 closed merged tasks | modified | handoff.py tidy --close | uncommitted |
| `handoff/tasks/lab-day.md` | added leftover lab steps for face-zones, lab-test-1219, real-robot-all-1223 | modified | manual check | uncommitted |
| `handoff/tasks/leftover-verify-1223.md` | added leftover steps for face-zones, tech-room-1224, voice-own-recording, voice-playful-1224 | modified | manual check | uncommitted |
| `handoff/tasks/close-merged-tasks.md` | recorded closed and remaining tasks | modified | manual check | uncommitted |

## Facts found
- `origin/main` `a9a905fd` already closed 44 merged tasks; `python tools/handoff.py tidy` listed 17.
- All 7 closed tasks verified `MERGED` via `gh pr view`: #828, #692, #575, #624, #678, #691, #710.

## Done
- Closed 7 merged tasks via `python tools/handoff.py tidy --close`:
  - `ai-watch-effort-by-phase` (PR #828, fully done)
  - `face-zones` (PR #692, `--left`: friend PRs and real-camera test)
  - `lab-test-1219` (PR #575, `--left`: real nong tests)
  - `real-robot-all-1223` (PR #624, `--left`: real nong `CRASH?` core dump and replay)
  - `tech-room-1224` (PR #678, `--left`: user look and real boards/cameras)
  - `voice-own-recording` (PR #710, `--left`: owner recording)
  - `voice-playful-1224` (PR #691, `--left`: hub restart, user voice pick and decisions)
- Left 10 open with real/ongoing/unclear work: `camera-speed`, `face-google-enroll`, `gachapon`, `lab-robot-1210`, `pick-player`, `split-apps-repos-1210`, `tidy-layout-1027`, `triage-router-1210`, `visual-regression-1123`, `voice-night`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`.

## Blocked
- nothing

