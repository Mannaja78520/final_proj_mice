# Prasan local AI: Ollama, OpenAI-compatible, and parallel queue

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:ai-watch
Conversation: codex dispatch
Lease-until: 2026-12-12 23:03 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:18 +0700
Branch: gemini/prasan-local-ai-1212
Last commit: 3e912dae
Plan: -

## Goal
Focus on fixing Prasan Local AI: support Ollama + OpenAI-compatible APIs in Settings, per-project local model selection, and parallel local AI requests with memory-aware queuing.

## Doing now
Run MICE changed QC, commit and push both `Mannaja78520/prasan` and `Mannaja78520/final_proj_mice` branches, and open PRs.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453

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

## Next
1. Run `python qc/run_qc.py --changed --quiet` in MICE worktree, push both branches, and open PRs.

## Blocked
- nothing
