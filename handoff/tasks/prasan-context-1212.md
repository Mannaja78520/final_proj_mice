# Preserve decisions across Prasan coordinator handoffs

Owner: gemini
Tier: normal
Queue-reason: Codex near limit; resume Prasan WIP 297b3b7
Queue: auto
Updated: 2026-12-12 10:35 +0700
Conversation: send-202612121024
Lease-until: 2026-12-12 11:10 +0700
Status: blocked
Branch: codex/prasan-context-handoff
Last commit: d7720b4 (prasan)
Plan: -

## Goal
Preserve the user's answers and constraints across Prasan context rollover and provider failover, within a safe bound; avoid restarting on guessed semantic drift.

## Doing now
Reviewed overflow, session resume, and failover in core/orchestrator.py; fixed rollover+failover double-wrapping; added Runner integration tests; pushed d7720b4 and opened draft PR Mannaja78520/prasan#7.

## File status
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| \handoff/tasks/prasan-context-1212.md\ | Task handoff | uncommitted | MICE QC pending | uncommitted |
| \docs/experiments/experiment-records.md\ | Add Prasan handoff test record | uncommitted | MICE QC pending | uncommitted |
| \prasan:config/tiers.json\ | Set handoff size bound | committed | \	est_handoff_context\ 7/7 | 297b3b7 |
| \prasan:core/handoff_context.py\ | Serialize complete bounded handoff | committed | \	est_handoff_context\ 7/7 | 297b3b7 |
| \prasan:core/orchestrator.py\ | Track raw \pending\ to avoid double-wrap on rollover+failover | committed | \	est_handoff_context\ 7/7 | d7720b4 |
| \prasan:tests/test_handoff_context.py\ | Unit + \Runner\ disk-backed integration tests | committed | 7/7 passed in 0.154s | d7720b4 |

## Facts found
- Original Prasan sends only latest user message and capped task results on rollover; provider failover has an even shorter handoff.
- New handoff serializes all user and coordinator messages, task records and pending instruction; if >48000 chars it pauses rather than silently discarding.
- Rollover (\context >= limit\) or \session unavailable\ followed by provider failover in the same \_run\ loop previously re-wrapped the JSON handoff inside \pending_instruction\; tracking \pending\ separately fixes it.
- Full Prasan suite (\python -m unittest discover -s tests -v\ on 97b3b7\) ran 42/43 passed; \	est_app.OrchestratorTest.test_context_rollover_and_direct_reply\ fails because it asserts legacy '## Handoff'\ and 'one | one | claude | done | result'\ (\	ests/test_app.py\ left untouched per ownership).

## Done
- Created isolated checkouts from origin/main without touching existing local modifications.
- Prasan \d7720b4\ pushed to \codex/preserve-context\ and opened draft PR \https://github.com/Mannaja78520/prasan/pull/7\.
- Added \Runner\ integration tests for stored transcript resume without \session\, \ContextOverflow\ preserving disk transcript and \session\, and rollover+failover without double-wrapping (\	est_handoff_context\: 7/7 passed in 0.154s).
- Recorded test numbers in \docs/experiments/experiment-records.md\.

## Next
1. Reconcile/update \	ests/test_app.py::OrchestratorTest::test_context_rollover_and_direct_reply\ (owned by another worker) for the new \uild_handoff\ format, re-run full Prasan tests (\discover -s tests\), and mark \Mannaja78520/prasan#7\ ready.

## Blocked
- \	ests/test_app.py\ is owned by another worker (\	est_context_rollover_and_direct_reply\ fails on legacy \## Handoff\ / \	ask_log\ assertions).
