# Prasan local AI: Ollama, OpenAI-compatible, and parallel queue

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 20:07 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 19:22 +0700
Branch: gemini/prasan-local-ai-1212
Last commit: -
Plan: -

## Goal
Focus on fixing Prasan Local AI: support Ollama + OpenAI-compatible APIs in Settings, per-project local model selection, and parallel local AI requests with memory-aware queuing.

## Doing now
Run MICE changed QC, commit and push both `Mannaja78520/prasan` and `Mannaja78520/final_proj_mice` branches, and open PRs.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453; Prasan baseline 0a127e4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-local-ai-1212.md` | Task handoff | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-local-ai.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `docs/experiments/experiment-records.md` | Local AI test evidence | modified | pending QC | uncommitted |
| `prasan:config/localai.json` | Add provider, request_timeout, max_parallel, min_free_gb defaults | modified | unit 52/0, LocalAITest 9/0 | uncommitted |
| `prasan:core/localai.py` | Support Ollama + OpenAI-compatible, configure(), list_models(), acquire()/release() queue | modified | unit 52/0, LocalAITest 9/0 | uncommitted |
| `prasan:core/settings.py` | Store and clean up per-project local_models | modified | unit 52/0, LocalAITest 9/0 | uncommitted |
| `prasan:core/providers.py` | Delegate Ollama.models() to localai.list_models() | modified | unit 52/0, LocalAITest 9/0 | uncommitted |
| `prasan:core/chat.py` | Use acquire/release slot, stream Ollama NDJSON & OpenAI SSE, use request_timeout | modified | unit 52/0, LocalAITest 9/0 | uncommitted |
| `prasan:core/server.py` | Add /api/localai/config, /api/project/local-model, default project local model | modified | unit 52/0, LocalAITest 9/0 | uncommitted |
| `prasan:web/index.html` | Add Local AI settings form in #settings dialog | modified | node --check 0 | uncommitted |
| `prasan:web/app.js` | Show provider/active/queue in drawLocal, populate & save Local AI & per-project model | modified | node --check 0 | uncommitted |
| `prasan:tests/test_app.py` | Add OpenAI-compatible, parallel/memory queue, and per-project model tests | modified | unit 52/0, LocalAITest 9/0 | uncommitted |

## Facts found
- `core/localai.py` previously only spoke Ollama (`/api/tags`, `/api/generate`, `/api/ps`) and `core/chat.py` used `start_timeout` for streaming reads and incremented `active` without memory or concurrency checks.

## Done
- Implemented Ollama + OpenAI-compatible settings, per-project local model selection, and parallel/memory-aware queuing in `E:\final_proj\mice\wt_prasan_repo_local_ai` (PR: https://github.com/Mannaja78520/prasan/pull/10).
- `python -m unittest discover -s tests -v`: 52/52 passed; `python -m unittest tests.test_app.LocalAITest -v`: 9/9 passed; `node --check web/app.js`: exit 0.

## Next
1. Run `python qc/run_qc.py --changed --quiet` in MICE worktree, push both branches, and open PRs.

## Blocked
- nothing
