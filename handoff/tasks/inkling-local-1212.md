# Evaluate Inkling local agents and model storage

Owner: codex
Queue-reason: Two trials exited 3221226505; diagnose runtime and template before retry
Queue: auto
Conversation: codex dispatch
Lease-until: 2026-12-13 20:13 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 19:28 +0700
Branch: codex/inkling-local-1212
Last commit: 2c7cd7ca
Plan: -

## Goal
Audit duplicate models, recover space safely, and evaluate Inkling for local agents with GPU/RAM expert offload and on-demand loading.

## Requirements and decisions
- User (2026-12-12, Codex thread 01a26a0c): evaluate coding, general agents and Prasan; consider GPU/RAM split, expert placement, and on-demand loading.
- User (2026-12-12, Codex thread 01a26ad1): benchmark performance and quality without changing production settings.
- User (2026-12-13, current thread 01a26e31): permits completing downloads and using GPU/RAM; continue testing without repeating answered questions. Storage cleanup was already handled according to user; do not repeat it.

## Doing now
Run trial 4 with the same model, prompts, context, threads and loopback server. Keep experts for the first 16 layers on CPU and allow the rest on GPU. Cap reasoning at 24 tokens so chat can finish within 128 tokens. Bound startup to 120 s and requests to 150 s. Use the same raw prompt for the placement comparison. Stop if raw inference fails or the throughput gain is below 2%; finish the chat checks if possible.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Evaluation entry | modified | earlier changed QC | 03b93fcd |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-inkling-evaluation.md` | Evaluation entry source | added | earlier changed QC | 03b93fcd |
| `docs/experiments/experiment-records.md` | Record bounded trials | modified | raw trial logs linked | 516ecd9d |
| `docs/plan_state.js` | - | modified | not run | uncommitted |

## Facts found
- Trials 1 and 2 used Ollama CUDA libraries. The official b13171 CUDA 12.4 dependency archive was verified against the GitHub release digest (SHA-256 8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6) and extracted into the isolated runtime. Microsoft identifies 0xC0000409 as a fast-fail exception. Upstream llama.cpp issue #32707 reports a similar IQ4_NL crash on another GPU, but does not establish the cause here. No matching Windows Event ID 1000 entry was found in the preceding 3 hours.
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
- Trial 3 started in 38.140 s under the shared lock. Raw generation worked (1.20 tok/s), coding and Thai context returned reasoning only, and mock weather produced the correct Bangkok tool call. Trial 3 process stopped and released the lock. Raw evidence in experiment records.
- Trial 2 automatic GPU fitting also exited 3221226505 in 34.563 s, no answer; raw D:/local-ai/inkling-eval-1212/trial-20261213-02.log. Same error twice: yield.
- Trial 1 forced 99 GPU layers exited 3221226505 in 115.610 s without an answer; 11,862 MiB VRAM observed. Cause unconfirmed; raw D:/local-ai/inkling-eval-1212/trial-20261213-01.log.
- 2026-12-13: IQ4_NL download completed (17,627,940,768 bytes), SHA-256 cbdf3fa9dc50a4124977980f37da4f1fa764b0cfe800d275cd43d26ce2a81af4 matches Hugging Face metadata. `llama-bench --list-devices` using installed Ollama CUDA libraries detected CUDA0 RTX 5070 Ti Laptop, 12,199 MiB total / 11,042 MiB free. CUDA archive download paused; partial preserved.
- Checked live board, storage, configuration, task history, and source file hashes. Created isolated worktree.
- Changed QC: 72 passed, 0 failed; task subsequently updated.

## Next
1. Investigate repeated Windows exit 3221226505 using preserved logs and runtime compatibility; follow stall rule before further trials.
2. Benchmark model safely and record raw evidence.
3. Evaluate Prasan tool calls and context, Thai and coding quality; report limits without changing production defaults.

## Blocked

- The prior pause was superseded by the user?s explicit unattended resume. No model answers have been collected yet.
