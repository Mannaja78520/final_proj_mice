# llm-runtimes-intel-1202 — Answer-LLM runtimes on the Intel side vs Ollama

Owner: codex
Status: doing
Lease-until: 2026-12-02 17:32 +0700
Conversation: 01a23625-faf1-7ee2-ab1b-feda56c0c0d7
Updated: 2026-12-02 16:47 +0700
Branch: claude/llm-runtimes-intel-1202
Last commit: fafbf017
Plan: A58-5 (system)

Test every alternative runtime for the Voice's answer LLM on the Intel parts of this PC (Core Ultra 9 275HX: CPU, Arc iGPU GPU.0, NPU; RTX hidden: OLLAMA_LLM_LIBRARY=cpu / CUDA_VISIBLE_DEVICES=-1), vs today's Ollama (llama.cpp CPU, and Vulkan iGPU with OLLAMA_VULKAN=1 OLLAMA_IGPU_ENABLE=1): (1) OpenVINO GenAI (openvino-genai, LLMPipeline) on CPU / GPU.0 / NPU, (2) IPEX-LLM (Intel's llama.cpp / Ollama build for Arc iGPU), (3) llama.cpp Vulkan build directly. Each in its OWN venv or folder on D:. Models: Typhoon 2.5 4B (current shipped) and, when the MoE round 2 (handoff/tasks/moe-round2-1202.md, another Codex task) names its best quant, the Typhoon 2.5 30B-A3B MoE. Same Thai question set and same scoring as PR #305 (15 quality + 5 turn questions, rubric in the records; add the blind second-judge check from moe-round2 if it exists by then). Measure first-token, tok/s write, total p50/p95 ALONE and WITH face (tools/face_ov_bench.py load-style 10 fps loop or perf_load) + Voice hearing load running, RAM/VRAM, and the NUC_H-mask estimate (mask 0x3FFF; scaling in the NUC record). NPU: check which LLM sizes/formats it supports (static shapes, int4) and report plainly if Typhoon 4B does not fit. A runtime is auto-picked per PC only if Thai quality is NOT worse than Ollama and it is faster; Ollama stays the fallback. Wire the verdict only as config + tool in the style of tools/stt_ov_bench.py and tools/face_ov_bench.py (opt-in, default unchanged). Table to the coordinator at the end.

## Doing now
Round 1 timing. Run Ollama CPU and Intel Vulkan, then direct Vulkan and IPEX-LLM as their installs finish. Reuse all 20 PR #305 prompts, greedy decode, 2048 context and 96 tokens. Measure ALL and 0x3FFF, alone and with isolated CPU face and Thai hearing load. Budget 8 minutes per phase; do not continue tuning at <2% gain.
Round 3, final compatibility and missing rows. Fix the GenAI Python result mode and use the shipped Voice hearing batch, beam and VAD with cached paths. Refill incomplete modes under BENCH_LOCK only. Hold 20 prompts, weights and greedy decode fixed. No extra tuning round. Stop at three rounds or under 2% gain.
Round 3 compatibility cases: IPEX FP16 KV after q8_0 warm-up assertion; NPU GGUF frontend with 1024 prompt and 96 response tokens after legacy static shape failure. One fallback each.
## Done
OpenVINO GPU.0 and Ollama CPU ALL finished all 20 prompts under the shipped hearing load. NPU FRONTEND with static 1024 prompt failed Level Zero compiler ZE_RESULT_ERROR_INVALID_NULL_POINTER. Stop NPU compatibility retries after legacy and frontend both failed.
Round 2: OpenVINO CPU loaded Typhoon GGUF and returned text. Script expected DecodedResults from string overload, corrected to batch-of-one. CPU loaded retry failed warm-up or import; use shipped hearing options and fixed import. Reused A58-4 peer blind evidence and rules. Auto-review rejected a new Gemini payload, so fresh blind scores remain unavailable.
Round 1 alone: Ollama CPU ALL and NUC_H exactly matched all 20 historical answers. Ollama Intel Vulkan ALL/NUC_H medians were slower. Loaded startup stalled on Thai tokenizer retrieval; preserve those failures. Downloaded/extracted llama.cpp b9994 and IPEX-LLM 2.3.0b20250729 to separate D: folders.
Opt-in selector and 14 direct assertions passed on the current selector. Separate app defaults untouched. OpenVINO 2026.5 enumerates CPU, Intel GPU.0, RTX GPU.1 and Intel NPU. Intel runs select explicit devices.
A58-5 claimed in system plan. Pinned runtime installs launched on D:. Local benchmark and load runner compile. Face service port 8000 is down, so use isolated FaceAnalysis stages and the Voice Thai model with cached clips. No timed call started.
Recovered PR #305 fixture, baseline evidence, model locations and NUC estimates. Existing face owner holds BENCH_LOCK. PC assistant check already on.
## Next
Fill missing matrix cells, rerun both masks as applicable, record exact errors and verdict, then run shared QC when its driver is free.
## Last commit
310e3bfa (full-PC selector gate)
## File status
Baseline: f73f64c2. Untracked tools/codex_dispatch.py pre-dates this session and is outside ownership.
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-intel-1202.md` | Claim and checkpoint | doing | not run | this checkpoint |
| `tools/llm_runtime_choice.py` | Opt-in decision from measured and scored evidence | implemented | direct selector checks passed; full QC pending | 310e3bfa |
| `config/llm_runtime_choice.json` | Candidate IDs and policy | implemented | direct selector checks passed; full QC pending | 310e3bfa |
| `qc/checks/check_llm_runtime_choice.py` | Quality, coverage and speed gate | implemented | direct selector checks passed; full QC pending | 310e3bfa |
| `docs/systems.json` | Own new tool and config | implemented | direct selector checks passed; full QC pending | 569e171d |
| `docs/systems/app-voice.md` | Generated ownership | implemented | direct selector checks passed; full QC pending | 569e171d |
| `docs/changelog/entries/2026-12-02-intel-llm-runtime-selector.md` | Changelog entry | implemented | direct selector checks passed; full QC pending | 569e171d |
| `docs/CHANGELOG.md` | Generated changelog | implemented | direct selector checks passed; full QC pending | 569e171d |
| `docs/experiments/experiment-records.md` | Intel benchmark report | implemented | direct selector checks passed; full QC pending | 569e171d |
| docs/systems/agents.md | Generated task ownership | implemented | full QC pending | 569e171d |
| docs/systems/qc.md | Generated check ownership | implemented | full QC pending | 569e171d |
## Facts found
IPEX r2 SYCL allocated all model layers but asserted K type F16/F32/I8 at warm-up. NPU r2 compiled up to Broadcast_196, then failed because target sequence size was zero. PR #305 replay prompt evaluations top out at 600 tokens.
tools/systems.py verify on the original tree flags the pre-existing untracked tools/codex_dispatch.py. Preserve it. Run the repository gate in a clean detached checkout of the exact tested commit.
PR #305 records at docs/experiments/experiment-records.md:1133. Prior local driver: ../moe-cpu-1202/.local/perf/moe-cpu-1202/bench_cpu.py. D:/local-ai/models has the 4B GGUF. MoE round 2 has no verdict yet.
## Blocked
NPU compilation failed with both GGUF readers. Fresh Gemini judging blocked by automatic approval review. Any MoE replay depends on the A58-4 quant verdict and fit.
## Result
Preliminary alone p50 (Thai quality / turn): CPU ALL 0.98 / 2.77 s, NUC_H 0.87 / 2.44 s. Ollama Intel Vulkan ALL 1.69 / 4.14 s, NUC_H 1.67 / 4.09 s. ALL loaded p50 (quality/turn): CPU 1.19/3.06 s, OpenVINO GPU.0 1.51/4.06 s. Face attempted 10 fps and completed about 0.6–1.4 fps in these phases. Hearing worker completed one clip in each phase. Remaining devices and masks queued.
