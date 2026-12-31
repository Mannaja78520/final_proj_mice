# Match Gemini quota calibration to its token pool

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: waiting for provider capacity
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: send-20261231191048
Lease-until: 2026-12-31 19:55 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 19:10 +0700
Branch: claude/gemini-quota-calibration
Last commit: -
Plan: gemini-quota-calibration

## Goal
Fix demonstrated Gemini quota calibration input mismatches and compare dispatch decisions on a fixed historical replay.

## Requirements and decisions
- User chat, 2026-12-31: compare Gemini quota forecasts against observed quota by round, fix proven conversion errors, and show same-input dispatch before and after.
- Hard because the fit controls admission across two windows; preserve the quota floor, reset and held-quota semantics. Pooled snapshots cannot prove an unrun Main task's actual use. No live quota spending is needed for historical replay.

## Plan
1. Reconcile baseline and live lease; ask an independent advisor to challenge calibration/pool mapping and migration design. Keep overlapping PR #744's quota receipt changes separate.
2. Prove on fixtures that Claude-through-AGY token records contaminate the Gemini numerator when shared transcript paths are summed, and that a falling rolling transcript total invalidates a fit interval. Confirm the provider grouping before filtering, preserve raw token units, and handle legacy cached fits/state without mixing bases. Do not tune the quantile or lower the quota floor to manufacture a dispatch change.
3. Use the smallest production fix in the calibrator, test against pre-fix behavior, and replay quota snapshots and token rows with unchanged historical thresholds. For model-specific fits require enough credible same-model measurements before changing scheduling policy. Report ambiguous intervals, resets, overlap and rates separately from clean pairs. Persist sanitized measured results in the experiment records.
4. Build one changelog entry, run changed QC and the mutation check, then follow independent review and GitHub QC to merge. Verify delivery.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/gemini-quota-calibration.md | Requirements and evidence | recorded | board and baseline replay | uncommitted |
| tools/limitwatch/calibration.py | Correct calibration inputs | pending | not run | uncommitted |
| qc/checks/check_ai_calibration.py | Focused regression and migration coverage | pending | not run | uncommitted |
| docs/experiments/experiment-records.md | Historical replay evidence | pending | not run | uncommitted |
| docs/changelog/entries/2026-12-31-gemini-quota-calibration.md | Changelog source | pending | not run | uncommitted |
| docs/CHANGELOG.md | Generated changelog | pending | not run | uncommitted |

## Facts found
- calibration.py:288-328 sums a recency-capped set of shared AGY transcript files, with no model filter. quota.py and config/ai_agents.json read separate Gemini Models and Claude and GPT models pools. A sample of 360 recent files included 3,016,028 raw Claude tokens. That sample does not prove contamination of the Dec 29 incident itself.
- From 144 historical WAIT_QUOTA events, 94 had a preceding quota sample within 6 minutes. Replaying the existing fit with 200 snapshots reproduced 152.2%/38.0% at Dec 29 17:31:45 +0700. Splitting when the transcript counter drops gave 159.4%/42.5%; dispatch eligibility stayed 0/94 with either variant. This was an in-memory diagnostic, not production code.
- Dec 24 03:06 +0700 quota-share round: Neon High, 30.09M raw, observed account delta 31.54 points in 5h and 7.85 weekly, one adjacent overlapping logged worker. Dec 28 11:02 +0700 FaceReg round: Carbon High, 13.28M raw, same-window 52.49 points in 5h and no logged worker overlap, versus 67.2 points using incident conversion. Dec 24 02:30 +0700 worked-memory interval: recorded round 3.40M raw, account usage rose 4.26 points while transcript aggregate fell 15.58M. Dec 29 face duplicate run has first sample after start, so 43.16 points within the bracket is partial only.
- Use qc/checks/check_ai_calibration.py; do not expose user transcript content or run paid workers merely to create measurements.

- Follow-up user order at 19:01 +0700: use the naturally overlapping workers for concurrent live observations, and add only missing instrumentation needed to distinguish pool, observation time, and overlapping rounds. Keep telemetry local and avoid attributing shared deltas to individuals when overlap is unresolved. Fixed replay inputs are in the main checkout's ignored .local/ai_watch/gemini-quota-replay/. Temporary live sampler writes .local/ai_watch/gemini-quota-pool-observations.jsonl (separate pool readings from one AGY response, 30 s cadence, no paid worker launches). Compare historical before/after on the fixed set and keep the separate concurrent live evidence. Follow through merge.
 
## Next
1. Claim managed worktree, verify the current branch and providers, and run the pool/reset regression before applying the fix.
