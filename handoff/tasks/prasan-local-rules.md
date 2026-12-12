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
Review complete for Prasan commit 87e6862; Prasan PR #6 marked ready with `auto-merge`.

## File status
Prasan branch files: README.md, config/localai.json, core/chat.py, core/rules.py, tests/test_app.py committed as 87e6862; 41/41 unit tests pass, browser not run.
Baseline: origin/main 60763c54. Prasan baseline 04ad694.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-local-rules.md` | Handoff | uncommitted | not run | uncommitted |

## Facts found
- Prasan core/chat.py returns early for local provider and drops block; local has no CLI to autoload project rules.
- Prasan main checkout contains uncommitted work: do not edit.
- Verified commit 87e6862: `core/rules.py` `local_project_rules` reads first existing `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` + `HANDOFF.md` under `cwd`, enforces symlink containment and `rules_limit_bytes` (131072, covering MICE `AGENTS.md` + `HANDOFF.md` = 34,604 bytes), and `core/chat.py` prepends project + selected rules as `system` message.

## Done
- Prasan commit 87e6862 pushed. Fake Ollama 41 tests passed in 22.973s; mutation dropping system block caught, restored focused test passed 1/1 in 1.648s. No real model quality benchmark.
- Created isolated Prasan and MICE worktrees from origin/main.
- Re-verified all 41 Prasan unit tests (`python -m unittest discover -s tests -v`, 22.286s, OK), marked https://github.com/Mannaja78520/prasan/pull/6 ready, and added `auto-merge`.

## Next
- Wait for GitHub Actions `tests and auto-merge` on Prasan PR #6 and `full-qc` + `auto-merge` on MICE PR.

## Blocked
- Nothing.
