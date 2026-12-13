# Evaluate Inkling local agents and model storage

Owner: codex
Queue-reason:
Queue:
Conversation: codex dispatch
Lease-until: 2026-12-13 20:17 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 19:32 +0700
Branch: codex/inkling-local-1212
Last commit: a009b5dd
Plan: -

## Goal
Audit duplicate models, recover space safely, and evaluate Inkling for local agents with GPU/RAM expert offload and on-demand loading.

## Requirements and decisions
- User (2026-12-12, Codex thread 01a26a0c): evaluate coding, general agents and Prasan; consider GPU/RAM split, expert placement, and on-demand loading.
- User (2026-12-12, Codex thread 01a26ad1): benchmark performance and quality without changing production settings.
- User (2026-12-13, current thread 01a26e31): permits completing downloads and using GPU/RAM; continue testing without repeating answered questions. Storage cleanup was already handled according to user; do not repeat it.

## Doing now

Evaluation finished. No further model runs queued.

## File status

Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Evaluation entry | done | Earlier changed QC | 03b93fcd |
| `docs/changelog/entries/2026-12-13-inkling-evaluation.md` | Evaluation entry source | done | Earlier changed QC | 03b93fcd |
| `docs/experiments/experiment-records.md` | Four trials, results, and limitations | done | Raw logs and scoring cross-checked | this checkpoint |
| `handoff/tasks/inkling-local-1212.md` | Final evaluation and handoff | done | Exact owned diff checked | this checkpoint |

The existing worktree changes to Plan files and built web files are outside this checkpoint.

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
- Trial 4 started in 31.422 s and raised matched raw decode from 1.20 to 2.70 tok/s. Coding passed 4/4 assertions, Thai recall passed, and the mock weather call passed. Both trial processes exited and released the shared lock.
- Evaluated the installed Prasan request path. It sends only the newest user message to Ollama and supplies no tools, so the loopback checks do not establish Prasan integration. Leave production settings alone.
- Trial 3 started in 38.140 s under the shared lock. Raw generation worked (1.20 tok/s), coding and Thai context returned reasoning only, and mock weather produced the correct Bangkok tool call. Trial 3 process stopped and released the lock. Raw evidence in experiment records.
- Trial 2 automatic GPU fitting also exited 3221226505 in 34.563 s, no answer; raw D:/local-ai/inkling-eval-1212/trial-20261213-02.log. Same error twice: yield.
- Trial 1 forced 99 GPU layers exited 3221226505 in 115.610 s without an answer; 11,862 MiB VRAM observed. Cause unconfirmed; raw D:/local-ai/inkling-eval-1212/trial-20261213-01.log.
- 2026-12-13: IQ4_NL download completed (17,627,940,768 bytes), SHA-256 cbdf3fa9dc50a4124977980f37da4f1fa764b0cfe800d275cd43d26ce2a81af4 matches Hugging Face metadata. `llama-bench --list-devices` using installed Ollama CUDA libraries detected CUDA0 RTX 5070 Ti Laptop, 12,199 MiB total / 11,042 MiB free. CUDA archive download paused; partial preserved.
- Checked live board, storage, configuration, task history, and source file hashes. Created isolated worktree.
- Changed QC: 72 passed, 0 failed; task subsequently updated.

## Next

No further evaluation requested. Keep the logs and verified model. The PR is a draft. The current main branch conflicts in the generated changelog and shared experiment records. Resolve those conflicts before any future merge.

## Blocked

No blocker for the requested evaluation and WIP push. End-to-end Prasan testing needs a checkout or isolated adapter that sends chat history and tool definitions to a compatible endpoint.
