# Prasan local AI: Ollama, OpenAI-compatible, and parallel queue

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:ai-watch
Conversation: codex dispatch
Lease-until: 2026-12-12 23:04 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:19 +0700
Branch: gemini/prasan-local-ai-1212
Last commit: 64ef985e
Plan: -

## Goal
Focus on fixing Prasan Local AI: support Ollama + OpenAI-compatible APIs in Settings, per-project local model selection, and parallel local AI requests with memory-aware queuing.

## Doing now
Verify the reconciled PR heads. MICE changed QC runs in a clean worktree at 64ef985e.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e0459006

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | b7027978 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-local-ai.md` | Change log entry | added | pending QC | b7027978 |
| `docs/experiments/experiment-records.md` | Local AI test evidence | modified | pending QC | b7027978 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |

## Facts found
- `core/localai.py` previously only spoke Ollama (`/api/tags`, `/api/generate`, `/api/ps`) and `core/chat.py` used `start_timeout` for streaming reads and incremented `active` without memory or concurrency checks.

## Done
- Implemented Ollama + OpenAI-compatible settings, per-project local model selection, and parallel/memory-aware queuing in `E:\final_proj\mice\wt_prasan_repo_local_ai` (PR: https://github.com/Mannaja78520/prasan/pull/10).
- `python -m unittest discover -s tests -v`: 52/52 passed; `python -m unittest tests.test_app.LocalAITest -v`: 9/9 passed; `node --check web/app.js`: exit 0.

- MICE PR #461: merged current main into the topic branch at 64ef985e. Rebuilt the changelog and preserved both sets of experiment records.
- Prasan PR #10: merged current main at 10967b5. The Windows test suite passed 64/64 in 30.394 s using fake local providers. Both changed JavaScript files passed node --check.

## Next
1. Record MICE changed QC and confirm GitHub checks for both PRs.

## Blocked
- nothing
