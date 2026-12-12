# Preserve decisions across Prasan coordinator handoffs

Owner: gemini
Tier: normal
Queue-reason: Codex near limit; resume Prasan WIP 297b3b7
Queue: auto
Updated: 2026-12-12 10:24 +0700
Conversation: send-202612121024
Lease-until: 2026-12-12 11:09 +0700
Status: doing
Branch: codex/prasan-context-handoff
Last commit: -
Plan: -

## Goal
Preserve the user's answers and constraints across Prasan context rollover and provider failover, within a safe bound; avoid restarting on guessed semantic drift.

## Doing now
WIP pushed to Prasan branch codex/preserve-context at 297b3b7. Resume review and verification in C:/Users/manma/.codex/worktrees/prasan-context-handoff/prasan; avoid core/chat.py and tests/test_app.py owned by another worker.

## File status
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-context-1212.md` | Task handoff | uncommitted | MICE QC not rerun; driver busy | uncommitted |
| `prasan:config/tiers.json` | Set handoff size bound | committed | focused tests 4/4 | 297b3b7 |
| `prasan:core/handoff_context.py` | Serialize complete bounded handoff | committed | focused tests 4/4 | 297b3b7 |
| `prasan:core/orchestrator.py` | Use handoff on rollover and failover | committed | focused tests 4/4 | 297b3b7 |
| `prasan:tests/test_handoff_context.py` | Fake-provider regression tests | committed | 4/4 passed | 297b3b7 |

## Facts found
- Original Prasan sends only latest user message and capped task results on rollover; provider failover has an even shorter handoff.
- New handoff serializes all user and coordinator messages, task records and pending instruction; if >48000 chars it pauses rather than silently discarding. Need assess usability and risk, especially the protected raw saved timeline and scope of condition.

## Done
- Created isolated checkouts from origin/main without touching existing local modifications.
- Prasan WIP 297b3b7 pushed: config/tiers.json, core/orchestrator.py, core/handoff_context.py, tests/test_handoff_context.py. Focused fake-provider unit tests: 4 passed, 0 failed in 0.000s; git diff --check exit 0. Full Prasan tests and browser not run.

## Next
1. Review overflow behavior and session resume; add integration cases for overflow, stored transcript and provider failover, and ensure constraints are not silently dropped. Run full Prasan tests when QC driver is free; update experiment record, push and open Prasan PR. MICE changed QC has not been run after this checkpoint because another agent holds QC; coordinate first.

## Blocked
- Codex near limit; yield to Gemini. No MICE QC run after these task-file changes; another QC driver is active.
