# Preserve decisions across Prasan coordinator handoffs

Owner: codex
Tier: normal
Queue-reason: wake
Queue: auto
Updated: 2026-12-12 12:09 +0700
Conversation: auto-202612120507
Lease-until: 2026-12-12 12:54 +0700
Status: doing
Branch: codex/prasan-context-handoff
Last commit: d8599613
Plan: -

## Goal
Preserve the user's answers and constraints across Prasan context rollover and provider failover, within a safe bound; avoid restarting on guessed semantic drift.

## Doing now
Wait for GitHub checks and auto-merge on PR #452 after resolving the new main-branch conflicts.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 1fe38538

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuild changelog after `origin/main` merge | modified | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | 5c9d3725 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-context-handoff.md` | Changelog entry | added | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | 5c9d3725 |
| `docs/experiments/experiment-records.md` | Keep both `origin/main` and Prasan handoff records | modified | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | 62728fff |
| `docs/plan_state.js` | - | modified | not run | uncommitted |

## Facts found
- Original Prasan sends only latest user message and capped task results on rollover; provider failover has an even shorter handoff.
- New handoff serializes all user and coordinator messages, task records and pending instruction; if >48000 chars it pauses rather than silently discarding.
- Rollover (`context >= limit`) or `session unavailable` followed by provider failover in the same `_run` loop previously re-wrapped the JSON handoff inside `pending_instruction`; tracking `pending` separately fixes it.
- Full Prasan suite (`python -m unittest discover -s tests -v` on `7b0bb74`) passed 46/46 in 27.095s after updating `test_app.OrchestratorTest.test_context_rollover_and_direct_reply` to assert the JSON `build_handoff` payload.

## Done
- Created isolated checkouts from origin/main without touching existing local modifications.
- Prasan `d7720b4` pushed to `codex/preserve-context` and opened draft PR `https://github.com/Mannaja78520/prasan/pull/7`.
- Added `Runner` integration tests for stored transcript resume without `session`, `ContextOverflow` preserving disk transcript and `session`, and rollover+failover without double-wrapping (`test_handoff_context`: 7/7 passed in 0.154s).
- Updated `tests/test_app.py::OrchestratorTest::test_context_rollover_and_direct_reply` for JSON `build_handoff` format, ran full Prasan suite (`46/46` passed in `27.095s`), pushed `7b0bb74`, and marked `Mannaja78520/prasan#7` ready.
- Recorded test numbers in `docs/experiments/experiment-records.md`.
- Added `auto-merge` label to `Mannaja78520/prasan#7`; PR #7 is `MERGED`.
- Merged `origin/main` (`1fe38538`) into `codex/prasan-context-handoff` (`1b7d63f4`), resolved `docs/experiments/experiment-records.md` and rebuilt `docs/CHANGELOG.md`, and passed `python qc/run_qc.py --changed --quiet` (`72 passed, 0 failed in 37.9s`).

- Merged `origin/main` 23a7b8e7 in 6df7bc8c; preserved both experiment records, rebuilt changelog, and passed `git diff --cached --check`. GitHub QC queued; local QC not repeated while another task runs QC.

## Next
- Wait for GitHub `full-qc` + `auto-merge` on MICE PR #452 (`https://github.com/Mannaja78520/final_proj_mice/pull/452`).

## Blocked
- GitHub checks pending; unrelated pre-existing working-tree changes remain untouched.
