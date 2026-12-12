# Pass selected rules to Prasan local AI

Owner: gemini
Tier: normal
Queue-reason: Codex quota low; review and deliver Prasan PR 6
Queue: auto
Updated: 2026-12-12 10:26 +0700
Conversation: send-202612121026
Lease-until: 2026-12-12 11:11 +0700
Status: doing
Branch: codex/prasan-local-rules-handoff
Last commit: -
Plan: -

## Goal
User: ensure local AI receives selected and project rules; use fake Ollama to verify actual payload.

## Doing now
Checkpoint: Prasan branch codex/prasan-local-rules commit 87e6862 pushed; review project rule scope and safe merge, then open PR.

## File status
Prasan branch files: README.md, config/localai.json, core/chat.py, core/rules.py, tests/test_app.py committed as 87e6862; tests above, browser not run.
Baseline: origin/main 60763c54. Prasan baseline 04ad694.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-local-rules.md` | Handoff | uncommitted | not run | uncommitted |

## Facts found
- Prasan core/chat.py returns early for local provider and drops block; local has no CLI to autoload project rules.
- Prasan main checkout contains uncommitted work: do not edit.

## Done
- Prasan commit 87e6862 pushed. Fake Ollama 41 tests passed in 22.973s; mutation dropping system block caught, restored focused test passed 1/1 in 1.648s. No real model quality benchmark.
- Created isolated Prasan and MICE worktrees from origin/main.

## Next
1. Review Prasan commit 87e6862, create PR, run any required checks; integrate real project rule hierarchy as needed.

## Blocked
- Nothing.
