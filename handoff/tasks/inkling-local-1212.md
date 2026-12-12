# Evaluate Inkling local agents and model storage

Owner: codex
Conversation: 01a26a0c-c598-7033-8fe3-6858b1af46c2
Lease-until: 2026-12-12 19:43 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 18:58 +0700
Branch: codex/inkling-local-1212
Last commit: -
Plan: -

## Goal
Audit duplicate models, recover space safely, and evaluate Inkling for local agents with GPU/RAM expert offload and on-demand loading.

## Doing now
Paused at user request for grilling and agreement on priorities before further experiments.

## File status
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/inkling-local-1212.md` | Task and findings | modified | changed QC pending | uncommitted |

## Facts found
- D: has about 81 GiB free; E: about 28 GiB; GPU is RTX 5070 Ti Laptop 12 GiB; system RAM about 32 GiB.
- SHA-256 of both source Q4 GGUF files matches the model digest in the respective Ollama manifests: Qwen 6c997b8af17debdfb01d890214400ccbab00db6acc0ba8da5de1cc906c4774d0, Typhoon ad2a57641a15f4d8511301c41a141926b94098668448299640b87b08d6cd5b5f. Modelfiles refer to source paths. Do not delete protected models.
- Both Ollama blobs have now been independently SHA-256 checked and match their original files. Originals are referenced by Modelfiles, and models are protected by project rules.
- Installed E:/final_proj/prasan checkout is at 05d44d8 with unrelated uncommitted edits; core/chat.py local path sends only user text despite later merged PR #6. Do not alter that checkout.
- Official Inkling Ollama 0.40.17 initially required Apple Silicon; a compatible Windows GGUF plus a current llama.cpp is a separate path, to be validated on this PC.
- Prasan on the installed checkout defaults to qwen2.5-coder:7b on 11434; that server has the 7B model and 3B base.
- Downloaded llama.cpp b13171 CUDA archive and extracted it to D:/local-ai/inkling-eval-1212/runtime. IQ4_NL GGUF and CUDA dependency downloads interrupted for user-requested grilling, and are incomplete; preserve them. No model loaded or benchmarked.
- config/llm_nvidia_runtimes.json references the separate Typhoon 30B IQ2 tag for optional benchmarking; Voice default is typhoon25-4b.
- Existing Ollama 0.34.2; Prasan local adapter and selected rules documented in handoff/tasks/prasan-local-rules.md.
- PC assistant explicitly stopped by user; ensure respected that.

## Done
- Checked live board, storage, configuration, task history, and source file hashes. Created isolated worktree.
- Changed QC: 72 passed, 0 failed; task subsequently updated.

## Next
1. Complete grilling and obtain shared understanding; then resume interrupted downloads if agreed, using safe resume and size/hash validation.
2. Benchmark model safely and record raw evidence.
3. Evaluate Prasan tool calls and context, Thai and coding quality; report limits without changing production defaults.

## Blocked
- Awaiting user decisions in the grilling round; do not run benchmarks or make runtime changes until shared understanding is confirmed.
