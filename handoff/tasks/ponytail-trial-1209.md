# Trial Ponytail token-saving skill (A/B, 6 tasks)

Owner: claude:ponytail-trial
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until:
Status: done
Updated: 2026-12-09 20:29 +0700
Branch: claude/ponytail-trial
Last commit: 0b4f24dd
Plan: none

## Notes (header lines moved here by the 2026-12-11 sweep)
Old status: doing (docs-only draft PR open; delete this file in the merging PR)

## Goal
A/B trial of the Ponytail token-saving skill (npm @dietrichgebert/ponytail 5.3.3, MIT): 6 small tool tasks x 2 arms with `claude -p --model sonnet`; verdict ADOPT only if quality <=5% worse AND tokens or cost saving >=8-10%. Docs only; record in docs/experiments/experiment-records.md. Max 3 rounds, stop if gain < 2%.

## Doing now
Finished: 36 runs scored, record written, worktrees and scratch package removed. Waiting for the draft PR to be reviewed.

## File status
Baseline: c3a74447 (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | new Ponytail A/B section | done | `qc/run_qc.py --changed --quiet` | this PR |
| `docs/experiments/2026-12-09_ponytail/` | raw JSON, patches, driver, probes, scores | done | docs only | this PR |
| `handoff/tasks/ponytail-trial-1209.md` | this task | this checkpoint | - | this checkpoint |

## Facts found
- Verdict REJECT as general switch: all-in cost -10.4% but only task T2 (-36%); other 5 tasks -1.2%, paired median 0, quality B not worse (+5%). See experiment-records.md 2026-12-09 section.
- NUC has no node/numpy/psutil; QC web build rewrites tracked web files (revert them, never `git add -A`).

## Done
- 36 runs (6 tasks x 2 arms x 3 rounds), blind-scored rounds 1-2, probes round 3.

## Next
1. Reviewer reads the record; optional opt-in pilot for T2-like tasks only.

## Blocked
- nothing

## Closed (task sweep 2026-12-11)
- Evidence on main: PR #383 (0b4f24dd).
- Trial verdict was reject; the opt-in pilot in Next was optional.
