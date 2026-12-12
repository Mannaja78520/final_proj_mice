# Prasan local AI: Ollama, OpenAI-compatible, and parallel queue

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: codex dispatch
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-12 22:21 +0700
Branch: gemini/prasan-local-ai-1212
Last commit: 64ef985e
Plan: -

## Goal
Focus on fixing Prasan Local AI: support Ollama + OpenAI-compatible APIs in Settings, per-project local model selection, and parallel local AI requests with memory-aware queuing.

## Doing now
Both branches are pushed and local verification is complete.

## File status
Baseline: MICE e0459006; Prasan 8a4280b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | pushed | 72/0 | 64ef985e |
| `docs/changelog/entries/2026-12-12-prasan-local-ai.md` | Document Local AI | pushed | 72/0 | b7027978 |
| `docs/experiments/experiment-records.md` | Preserve and append measurements | pushed | 72/0 before append | 9775f515 |
| `handoff/tasks/prasan-local-ai-1212.md` | Handoff and verification | pushed | 72/0 before update | 9775f515 |
| `prasan:config/localai.json` | Provider, timeout and queue defaults | pushed | 64/0 suite | 10967b5 |
| `prasan:core/chat.py` | Stream provider responses and release queue slots | pushed | 64/0 suite | 10967b5 |
| `prasan:core/localai.py` | Provider settings and memory-aware queue | pushed | 64/0 suite | 10967b5 |
| `prasan:core/providers.py` | Discover local models through the selected provider | pushed | 64/0 suite | 10967b5 |
| `prasan:core/server.py` | Config and project-model APIs | pushed | 64/0 suite | 10967b5 |
| `prasan:core/settings.py` | Persist project model and language settings | pushed | 64/0 suite | 10967b5 |
| `prasan:tests/test_app.py` | Cover provider, queue and project settings | pushed | 64/0 suite | 10967b5 |
| `prasan:web/app.js` | Wire settings and localized queue status | pushed | 64/0; JS syntax passed | 10967b5 |
| `prasan:web/i18n.js` | Translate queue and active counts | pushed | 64/0; JS syntax passed | 10967b5 |
| `prasan:web/index.html` | Add Local AI settings | pushed | 64/0 suite | 10967b5 |

## Facts found
- `core/localai.py` previously only spoke Ollama (`/api/tags`, `/api/generate`, `/api/ps`) and `core/chat.py` used `start_timeout` for streaming reads and incremented `active` without memory or concurrency checks.

## Done
- Implemented Ollama + OpenAI-compatible settings, per-project local model selection, and parallel/memory-aware queuing in `E:\final_proj\mice\wt_prasan_repo_local_ai` (PR: https://github.com/Mannaja78520/prasan/pull/10).
- `python -m unittest discover -s tests -v`: 52/52 passed; `python -m unittest tests.test_app.LocalAITest -v`: 9/9 passed; `node --check web/app.js`: exit 0.

- MICE PR #461: merged current main into the topic branch at 64ef985e. Rebuilt the changelog and preserved both sets of experiment records.
- Prasan PR #10: merged current main at 10967b5. The Windows test suite passed 64/64 in 30.394 s using fake local providers. Both changed JavaScript files passed node --check.

- MICE changed QC: 72 passed, 0 failed in 21.3 s on clean tree 64ef985e.

## Next
GitHub runs the remaining checks and handles auto-merge on MICE #461 and Prasan #10.

## Blocked
- nothing
