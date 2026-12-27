# Dispatch waits forever: a hard round is estimated above a full 5h window

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: explicit queue
Priority: urgent
ETA: unknown
Left: Verify observed quota, choose fix, run regression and QC, then hand draft to AI Watch
ETA-why: Scheduling fallback needs review; no comparable CI and independent-review timing yet
Queue: auto
Tier: architect
Kind: project
Conversation: send-20261227182534
Lease-until: 2026-12-27 19:25 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 18:40 +0700
Branch: claude/quota-estimate-1227
Last commit: ef7d0803
Plan: -

## Goal
AI Watch must not wait forever: PR 744 sat about 15 h because a usual hard round was estimated at 73-128% of a whole Codex 5h window.

## Requirements and decisions
- 2026-12-27, user (project thread): asked whether work splitting and Claude hooks are working well. 2026-12-27, project coordinator (not the user): hand both fixes found by that check to Codex.
- Acceptance: cause proven from real rows (not guessed); an estimate above a full window can no longer block dispatch silently; regression check fails without the fix; changelog entry; local --changed QC green.
- Base on origin/main. Do NOT wait for PR 744 (it is the task this bug blocks) and do not edit its branch or worktree.
- 2026-12-27, current user dispatch: leave this PR draft with `auto-merge`; AI Watch owns independent review and readiness. Keep provider controls, limits, leases and explicit pauses intact.

## Doing now
- `tools/limitwatch/token_budget.py`: require three distinct tasks and use an upper median round per task. Verify the original and repaired quota estimates in `qc/checks/check_quota_share.py`.
- `tools/limitwatch/lease_dispatch.py`: flag oversized waits, preserving dispatch gates. Verify ordinary and oversized wait events and post-reset admission in `qc/checks/check_quota_share.py`.
- `qc/checks/check_auto_dispatch.py`: isolate the per-PC heavy Codex lock from fake jobs and leases so the existing dispatch regression can run from a managed worker. Real lock coverage stays in `qc/checks/check_ai_dispatch.py`.
- `docs/changelog/entries/2026-12-27-quota-estimate.md` and `docs/CHANGELOG.md`: record the fix and regenerate the changelog. Run changed QC before pushing the draft.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bd34f704

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuild changelog | modified | `changelog.py build` | uncommitted |
| `docs/changelog/entries/2026-12-27-quota-estimate.md` | Explain AI Watch behavior change | added | Changed QC rerun after staging | uncommitted |
| `qc/checks/check_quota_share.py` | Reproduce sparse-history hold and oversized wait | modified | Four regressions on original code, green with fix | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Explain oversized quota waits | modified | Focused QC and independent mutation | uncommitted |
| `tools/limitwatch/token_budget.py` | Make the quota estimate draw from distinct tasks | modified | Focused QC and independent mutation | uncommitted |

## Facts found
- AI Watch log 2026-12-27 17:34-18:20: WAIT_QUOTA quota-early-reset needs codex 73.7-128.2% of 5h.
- Unproven guess: cached input tokens are counted at full weight (.local/ai_watch/token_usage.jsonl, calibration.json). Prove or reject it first.
- 18:28 +0700, replay from the main worktree's ignored AI Watch files: three reported Codex hard rounds are 1,104,524, 7,259,481 and 19,566,987 raw tokens. `round_tokens` picks the largest as p75. Its 2,707-second row has no recorded exit code and contains 164,835 new, 19,356,018 cached and 46,134 output tokens. The input file stopped changing at 03:04, before the 17:34–18:25 estimate jumps.
- Saved fit at 18:25:13 +0700: 152,654 raw tokens/1% (5h, 94 samples) and 215,355/1% (week, 14 samples). Replayed 128.179% and 90.859%. The live 18:20:55 event logged 128.2% in 5h, then 18:25:13 logged 129.8%; exact earlier fits were overwritten. Both numerator and calibration count cache reads as raw tokens. Variation during this interval comes from the calibration fit, with cache-heavy sparse round history setting the numerator.
- `share.fits` already permits an oversized round in a window with at least 90% left. A 5h reset still cannot clear a near-whole-week estimate with under 90% left in that independent bucket. Need assess the permissible and useful fallback before changing dispatch.
- All three reported Codex rows are from `quota-early-reset` itself. Matching rollout percentages from first to last observation increased by 4/0, 32/5, and 13/2 points (5h/week), respectively. The largest round consumed roughly 32/5 points versus the pooled estimate of 128.2/90.9. The available rollout snapshots nearest 18:25 show 33%/89% remaining for Codex. Gemini observed 93.46%/13.32%. Using the logged estimates, both fail before and after replacing only the 5h bucket with 100%. Gemini's three hard rows cover two tasks. There were also `task is waiting: person` skips from 17:44 to 18:03, so the full age of PR 744 cannot be attributed to quota.
- 18:32 +0700 Gemini advisor (`gemini-4-neon-high`, high, read-only, `.local/ai_watch/quota-estimate-1227-advisor.txt`) confirmed unit parity and the cross-window failure. Rejected proportional reduction of both buckets because no enforced quota bound or validated proportional usage model would support it. The newly confirmed one-task evidence supports withholding the estimate under the existing insufficient-history policy. Keep real quota floors and existing near-full behavior. Report genuinely oversized estimates separately so operators can reassess or split.
- Skills used: `mice-debugging`, `mice-contract-check`, `mice-verification`, `token-thrift`. Reviewed the hard-work design questions against the existing task requirements and QC pack.

## Done
- Source lookup and real-row replay. Rules generation check passed. Plan registered in the system STATE block.
- Regression against original production code (51.9 s): 85 passed and the four new assertions failed as expected. Repeated rounds selected 19,566,987 instead of 7,259,481, the sparse history returned 128.179%/90.859% instead of no estimate, the usable post-reset window stayed blocked, and the oversized wait had no distinct diagnostic.
- Focused quota regression passed. The sabotage runner independently reverted task sampling and oversized-wait reporting, caught 2 of 2 mutations, restored production files, and passed again (about 65 s wall time).
- First changed QC ran 273.8 s and reported 1,020 passes and 17 failures across auto dispatch, changelog, CLI isolation, owner proof and token-budget checks. The changelog entry was untracked. The managed worker sets `TEMP`, `TMP` and `TMPDIR` inside the worktree, and the fake CLI tried to read the active task lease. Stage the entry and use the standard OS temp folder for fixture isolation on the next run. Compare anything still failing with the baseline.
- With the changelog staged and temporary folders outside Git, changed QC ran 268.3 s with 1,084 passes and eight failures. CLI isolation, owner proof, token budget and changelog recovered. Seven auto-dispatch assertions and the plan check remained. The plan check requires full code paths in Doing now, now restored above. Compare the dispatch assertions on fetched main.
- Fetched main `bd34f704` reproduced the same seven auto-dispatch failures (34 passed, 57.9 s) in an isolated worktree. Live `heavy_busy` returned true for Codex hard and false for simple. The dispatch fixture fakes processes and leases but had still been reading this managed worker's real per-PC lock. Stub only that external slot in the fixture. `check_ai_dispatch` exercises real locking with its own lock directory and tests the busy result at the dispatcher boundary.

## Next
1. Run changed QC, push the verified branch, and open a draft with `auto-merge`. The tracked AI Watch process starts review on worker exit.

## Blocked
- nothing

## Tried
- Tried 2026-12-27 18:29:25 codex (hard): Read required elapsed_seconds in the replay of every historical usage row - failed: Older unreported rows have no elapsed_seconds; optional field extraction recovered the replay
- Stronger 2026-12-27 18:32:32 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-27 18:39:33 claude (hard): a code change - failed: still red: check_quota_share
