# Evaluate Inkling local agents and model storage

Owner: codex:inkling
Conversation: 01a26e31-fe3d-7460-807d-74fac07b322c
Lease-until: 2026-12-13 15:35 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 14:50 +0700
Branch: codex/inkling-local-1212
Last commit: 5a76b8c6
Plan: -

## Goal
Audit duplicate models, recover space safely, and evaluate Inkling for local agents with GPU/RAM expert offload and on-demand loading.

## Requirements and decisions
- User (2026-12-12, Codex thread 01a26a0c): evaluate coding, general agents and Prasan; consider GPU/RAM split, expert placement, and on-demand loading.
- User (2026-12-12, Codex thread 01a26ad1): benchmark performance and quality without changing production settings.
- User (2026-12-13, current thread 01a26e31): permits completing downloads and using GPU/RAM; continue testing without repeating answered questions. Storage cleanup was already handled according to user; do not repeat it.

## Doing now
Run a bounded first inference and timing measurement under the shared benchmark lock: IQ4_NL, 4096 context, GPU/RAM split, one short fixed prompt; stop on OOM, failure or 10 minutes. Hypothesis: the model loads and generates using GPU plus RAM. Keep raw output on D:.

## File status
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/inkling-local-1212.md` | Mark blocked awaiting user grilling; release lease | done | changed QC PASS (72 passed, 0 failed, 18.0s) | this checkpoint |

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
- 2026-12-13: IQ4_NL download completed (17,627,940,768 bytes), SHA-256 cbdf3fa9dc50a4124977980f37da4f1fa764b0cfe800d275cd43d26ce2a81af4 matches Hugging Face metadata. `llama-bench --list-devices` using installed Ollama CUDA libraries detected CUDA0 RTX 5070 Ti Laptop, 12,199 MiB total / 11,042 MiB free. CUDA archive download paused; partial preserved.
- Checked live board, storage, configuration, task history, and source file hashes. Created isolated worktree.
- Changed QC: 72 passed, 0 failed; task subsequently updated.

## Next
1. Resume interrupted downloads safely and validate size/hash, then test compatibility.
2. Benchmark model safely and record raw evidence.
3. Evaluate Prasan tool calls and context, Thai and coding quality; report limits without changing production defaults.

## Blocked
- Awaiting user decisions in the grilling round; do not run benchmarks or make runtime changes until shared understanding is confirmed.
- Unattended `gemini:ai-watch` checked live board/task, respected the pause (no downloads, benchmarks, or runtime changes), set `Status: doing` and `Waiting-for:`, and released the lease so it is not re-dispatched until unblocked.
