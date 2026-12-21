# Deploy test: wake a frozen VM with pause/resume (run 11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Kind: project
Tier: hard
Queue-reason: authorized queued continuation after merged PR #590; fresh worktree
Queue: auto
Conversation: auto-202612211735
Lease-until: 2026-12-22 01:20 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 00:35 +0700
Branch: gemini/deploy-nudge-pause-1221-resume-1222
Last commit: -
Plan: -

## Goal
Finish the VM full deploy test: run 11 froze again before install; wake it with pause/resume and confirm 8/8.

## Requirements and decisions
- 2026-12-20/21 user (project chat): finish the VM test; Gemini or Codex may do it because Claude is near its limit.

## Doing now
Stopped (same error twice, runs 11 and 12). No more runs until the freeze cause is understood.

## File status
Baseline: origin/main after PR 590

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | run 12 record | modified | not run | this checkpoint |

## Facts found
- Run 11 froze about 4 min after start, run 12 about 6 min; both before `00_ready.done`. Guest taskbar clock stops.
- PR 590 (pause/resume every third failed session) is merged; run 12 still failed. Not logged whether it fired.
- Untested idea: guest display idle (diag probe 1 froze at VIDEOIDLE 300 s). `guest.ps1` keeps the VM awake only during phases, so setting display timeout to never in the base snapshot, or before rights are taken, is the next thing to try.

## Done
- PR 590 merged; runs 11 and 12 recorded.

## Next
1. Keep the clone (`--keep`) on the next run and read `VBox.log` for the freeze time before changing code.
2. Try the display-idle idea, then one full run.

## Blocked
- nothing
