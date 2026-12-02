# llm-runtimes-intel-1202 — Answer-LLM runtimes on the Intel side vs Ollama

Owner: codex:12021145-f8a5

Test every alternative runtime for the Voice's answer LLM on the Intel parts of this PC (Core Ultra 9 275HX: CPU, Arc iGPU GPU.0, NPU; RTX hidden: OLLAMA_LLM_LIBRARY=cpu / CUDA_VISIBLE_DEVICES=-1), vs today's Ollama (llama.cpp CPU, and Vulkan iGPU with OLLAMA_VULKAN=1 OLLAMA_IGPU_ENABLE=1): (1) OpenVINO GenAI (openvino-genai, LLMPipeline) on CPU / GPU.0 / NPU, (2) IPEX-LLM (Intel's llama.cpp / Ollama build for Arc iGPU), (3) llama.cpp Vulkan build directly. Each in its OWN venv or folder on D:. Models: Typhoon 2.5 4B (current shipped) and, when the MoE round 2 (handoff/tasks/moe-round2-1202.md, another Codex task) names its best quant, the Typhoon 2.5 30B-A3B MoE. Same Thai question set and same scoring as PR #305 (15 quality + 5 turn questions, rubric in the records; add the blind second-judge check from moe-round2 if it exists by then). Measure first-token, tok/s write, total p50/p95 ALONE and WITH face (tools/face_ov_bench.py load-style 10 fps loop or perf_load) + Voice hearing load running, RAM/VRAM, and the NUC_H-mask estimate (mask 0x3FFF; scaling in the NUC record). NPU: check which LLM sizes/formats it supports (static shapes, int4) and report plainly if Typhoon 4B does not fit. A runtime is auto-picked per PC only if Thai quality is NOT worse than Ollama and it is faster; Ollama stays the fallback. Wire the verdict only as config + tool in the style of tools/stt_ov_bench.py and tools/face_ov_bench.py (opt-in, default unchanged). Table to the coordinator at the end.

## Doing now
Round 1 timing. Run Ollama CPU and Intel Vulkan, then direct Vulkan and IPEX-LLM as their installs finish. Reuse all 20 PR #305 prompts, greedy decode, 2048 context and 96 tokens. Measure ALL and 0x3FFF, alone and with isolated CPU face and Thai hearing load. Budget 8 minutes per phase; do not continue tuning at <2% gain.
Build the opt-in evidence selector while the timed queue waits for BENCH_LOCK. Require complete same-PC timings and quality review.
## Done
A58-5 claimed in system plan. Pinned runtime installs launched on D:. Local benchmark and load runner compile. Face service port 8000 is down, so use isolated FaceAnalysis stages and the Voice Thai model with cached clips. No timed call started.
Recovered PR #305 fixture, baseline evidence, model locations and NUC estimates. Existing face owner holds BENCH_LOCK. PC assistant check already on.
## Next
Prepare isolated runtime installs on D:, then time under BENCH_LOCK.
## Last commit
612476e5 (runtime setup checkpoint)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-intel-1202.md` | Claim and checkpoint | doing | not run | this checkpoint |
| `tools/llm_runtime_choice.py` | Opt-in decision from measured and scored evidence | pending | not run | uncommitted |
| `config/llm_runtime_choice.json` | Candidate IDs and policy | pending | not run | uncommitted |
| `qc/checks/check_llm_runtime_choice.py` | Quality, coverage and speed gate | pending | not run | uncommitted |
| `docs/systems.json` | Own new tool and config | pending | not run | uncommitted |
| `docs/systems/app-voice.md` | Generated ownership | pending | not run | uncommitted |
| `docs/changelog/entries/2026-12-02-intel-llm-runtime-selector.md` | Changelog entry | pending | not run | uncommitted |
| `docs/CHANGELOG.md` | Generated changelog | pending | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Intel benchmark report | pending | not run | uncommitted |
## Facts found
PR #305 records at docs/experiments/experiment-records.md:1133. Prior local driver: ../moe-cpu-1202/.local/perf/moe-cpu-1202/bench_cpu.py. D:/local-ai/models has the 4B GGUF. MoE round 2 has no verdict yet.
## Result
