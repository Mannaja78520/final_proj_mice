# Pass selected rules to Prasan local AI

Owner: codex:local-rules
Updated: 2026-12-12 10:20 +0700
Conversation: prasan-local-rules
Lease-until: 2026-12-12 11:05 +0700
Status: doing
Branch: codex/prasan-local-rules-handoff
Last commit: -
Plan: -

## Goal
User: ensure local AI receives selected and project rules; use fake Ollama to verify actual payload.

## Doing now
Trace selected and project rules; edit only Prasan branch codex/prasan-local-rules core/chat.py and tests/test_app.py after checkpoint.

## File status
Baseline: origin/main 60763c54. Prasan baseline 04ad694.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-local-rules.md` | Handoff | uncommitted | not run | uncommitted |

## Facts found
- Prasan core/chat.py returns early for local provider and drops block; local has no CLI to autoload project rules.
- Prasan main checkout contains uncommitted work: do not edit.

## Done
- Created isolated Prasan and MICE worktrees from origin/main.

## Next
1. Verify rule semantics and implement fake-payload tests and fix.

## Blocked
- Nothing.
