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
Inspect model usage and identify a compatible isolated runtime before downloading or running a model.

## File status
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/inkling-local-1212.md` | Task and findings | modified | changed QC pending | uncommitted |

## Facts found
- D: has about 81 GiB free; E: about 28 GiB; GPU is RTX 5070 Ti Laptop 12 GiB; system RAM about 32 GiB.
- SHA-256 of both source Q4 GGUF files matches the model digest in the respective Ollama manifests: Qwen 6c997b8af17debdfb01d890214400ccbab00db6acc0ba8da5de1cc906c4774d0, Typhoon ad2a57641a15f4d8511301c41a141926b94098668448299640b87b08d6cd5b5f. Blob contents not independently hashed yet; Modelfiles refer to source paths. Do not delete protected models.
- config/llm_nvidia_runtimes.json references the separate Typhoon 30B IQ2 tag for optional benchmarking; Voice default is typhoon25-4b.
- Existing Ollama 0.34.2; Prasan local adapter and selected rules documented in handoff/tasks/prasan-local-rules.md.
- PC assistant explicitly stopped by user; ensure respected that.

## Done
- Checked live board, storage, configuration, task history, and source file hashes. Created isolated worktree.
- First changed QC: 72 passed, 0 failed; task subsequently updated.

## Next
1. Verify the two blob hashes and find all relevant callers, including Prasan and local machine configuration.
2. Check GPU/QC lock, choose compatible runtime and isolated model download location; benchmark safely and record raw evidence.
3. Evaluate Prasan tool calls and context, Thai and coding quality; report limits without changing production defaults.

## Blocked
- Nothing.
