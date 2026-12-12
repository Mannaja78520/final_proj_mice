# Preserve a worker waiting state and block dependent work

Owner:
Conversation: prasan-wait-contract
Lease-until:
Status: blocked
Branch: codex/prasan-wait-contract
Last commit: -
Plan: -

## Goal
User wants tasks awaiting an answer to stay parked while unrelated ready work continues. A completed CLI call must not be mistaken for a completed task. Parent requested planning only until Prasan rollover work is delivered; no unused module or integration PR.

## Doing now
Record the implementation and test plan. Do not touch Prasan core/orchestrator.py or tests/test_app.py while other workers own them.

## File status
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-wait-contract.md` | Implementation and test plan | uncommitted | changed QC 72 passed before release checkpoint | uncommitted |

## Facts found
- Prasan core/orchestrator.py:252-274 starts every batch task, passes dependencies without checking prior status, and sets task done on any worker response without error.
- Runner.turn returns the last plain assistant message; a successful process exit alone does not establish work completion.
- Existing tests cover a failed task but do not assert that failed or waiting prerequisites prevent a dependent task.
- User approved phase 2b including GPT/Gemini/Claude and phase 3 when the entire machine is idle; this task does not own that work.

## Done
- Read-only diagnosis and independent design sent to parent. No product code changed.

## Next
1. Wait for Prasan rollover work to land and coordinate ownership of core/orchestrator.py; do not begin a competing branch against an in-flight change.
2. Define versioned, validated worker outcomes: done, waiting_person with question, and failed. Preserve raw output. Legacy free text must stay compatible and must never be guessed as waiting merely from words such as OK.
3. Persist waiting state and question. Associate an explicit user reply with its task, resume at most once per new answer, and never send parked tasks repeatedly. Define a safe malformed-contract path before integration.
4. Schedule a dependent only after all dependencies are done; retain blocked or failed dependents while independent ready tasks continue. Preserve state on restart, coordinator rollover, and provider failover.
5. Fake-worker tests: waiting does not become done or re-dispatch after restart; independent task runs; dependent does not; failed prerequisite does not run dependent; only matching new answer resumes once; valid completion unlocks dependent; malformed/legacy payload behavior is explicit; user answers and state survive rollover/failover. Include saved-state migrations and cycle/idempotence cases. No real model or user data.
6. Integrate with the rollover branch, run targeted tests, QC and sabotage, record test numbers and open PR under repo rules.

## Blocked
- Waiting for rollover implementation and explicit file ownership coordination. Do not mark done or auto-dispatch until ready.
