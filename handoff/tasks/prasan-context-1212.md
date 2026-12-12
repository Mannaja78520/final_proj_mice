# Preserve decisions across Prasan coordinator handoffs

Owner: gemini
Tier: normal
Queue-reason: resend
Queue: auto
Updated: 2026-12-12 10:41 +0700
Conversation: 7c00e108-8ef7-4d25-b42e-7aaeeb632a34
Lease-until: 2026-12-12 11:26 +0700
Status: doing
Branch: codex/prasan-context-handoff
Last commit: 7b0bb74 (prasan)
Plan: -

## Goal
Preserve the user's answers and constraints across Prasan context rollover and provider failover, within a safe bound; avoid restarting on guessed semantic drift.

## Doing now
Pushing `codex/prasan-context-handoff` after resolving `origin/main` merge conflicts and passing `python qc/run_qc.py --changed --quiet` (72 passed, 0 failed in 37.9s); `Mannaja78520/prasan#7` is merged.

## File status
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-context-1212.md` | Task handoff | uncommitted | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | pending |
| `docs/CHANGELOG.md` | Rebuild changelog after `origin/main` merge | committed | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | 1b7d63f4 |
| `docs/changelog/entries/2026-12-12-prasan-context-handoff.md` | Changelog entry | committed | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | 9687116b |
| `docs/experiments/experiment-records.md` | Keep both `origin/main` and Prasan handoff records | committed | MICE `--changed` QC: 72 passed, 0 failed in 37.9s | 1b7d63f4 |
| `prasan:config/tiers.json` | Set handoff size bound | committed | `test_handoff_context` 7/7; full suite 46/46 | 297b3b7 |
| `prasan:core/handoff_context.py` | Serialize complete bounded handoff | committed | `test_handoff_context` 7/7; full suite 46/46 | 297b3b7 |
| `prasan:core/orchestrator.py` | Track raw `pending` to avoid double-wrap on rollover+failover | committed | `test_handoff_context` 7/7; full suite 46/46 | d7720b4 |
| `prasan:tests/test_handoff_context.py` | Unit + `Runner` disk-backed integration tests | committed | 7/7 passed in 0.154s; full suite 46/46 | d7720b4 |
| `prasan:tests/test_app.py` | Update `test_context_rollover_and_direct_reply` for JSON handoff | committed | `discover -s tests` 46/46 passed in 27.095s | 7b0bb74 |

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

## Next
- Wait for GitHub `full-qc` + `auto-merge` on MICE PR #452 (`https://github.com/Mannaja78520/final_proj_mice/pull/452`).

## Blocked
- None.
