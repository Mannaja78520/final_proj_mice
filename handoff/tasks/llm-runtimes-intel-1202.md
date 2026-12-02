# llm-runtimes-intel-1202 — Answer-LLM runtimes on the Intel side vs Ollama

Owner: codex:12021145-f8a5

Test every alternative runtime for the Voice's answer LLM on the Intel parts of this PC (Core Ultra 9 275HX: CPU, Arc iGPU GPU.0, NPU; RTX hidden: OLLAMA_LLM_LIBRARY=cpu / CUDA_VISIBLE_DEVICES=-1), vs today's Ollama (llama.cpp CPU, and Vulkan iGPU with OLLAMA_VULKAN=1 OLLAMA_IGPU_ENABLE=1): (1) OpenVINO GenAI (openvino-genai, LLMPipeline) on CPU / GPU.0 / NPU, (2) IPEX-LLM (Intel's llama.cpp / Ollama build for Arc iGPU), (3) llama.cpp Vulkan build directly. Each in its OWN venv or folder on D:. Models: Typhoon 2.5 4B (current shipped) and, when the MoE round 2 (handoff/tasks/moe-round2-1202.md, another Codex task) names its best quant, the Typhoon 2.5 30B-A3B MoE. Same Thai question set and same scoring as PR #305 (15 quality + 5 turn questions, rubric in the records; add the blind second-judge check from moe-round2 if it exists by then). Measure first-token, tok/s write, total p50/p95 ALONE and WITH face (tools/face_ov_bench.py load-style 10 fps loop or perf_load) + Voice hearing load running, RAM/VRAM, and the NUC_H-mask estimate (mask 0x3FFF; scaling in the NUC record). NPU: check which LLM sizes/formats it supports (static shapes, int4) and report plainly if Typhoon 4B does not fit. A runtime is auto-picked per PC only if Thai quality is NOT worse than Ollama and it is faster; Ollama stays the fallback. Wire the verdict only as config + tool in the style of tools/stt_ov_bench.py and tools/face_ov_bench.py (opt-in, default unchanged). Table to the coordinator at the end.

## Doing now
Round 1, baseline and feasibility. Inventory cached models, runtime binaries, Intel devices and existing PR #305 evidence. Fixed Thai prompts and generation options from #305. No timing before atomic BENCH_LOCK acquisition. Stop after three rounds or measured gain below 2%.
## Done
Recovered PR #305 fixture, baseline evidence, model locations and NUC estimates. Existing face owner holds BENCH_LOCK. PC assistant check already on.
## Next
Prepare isolated runtime installs on D:, then time under BENCH_LOCK.
## Last commit
d0fd041f (claim)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-intel-1202.md` | Claim and checkpoint | doing | not run | this checkpoint |
## Facts found
PR #305 records at docs/experiments/experiment-records.md:1133. Prior local driver: ../moe-cpu-1202/.local/perf/moe-cpu-1202/bench_cpu.py. D:/local-ai/models has the 4B GGUF. MoE round 2 has no verdict yet.
## Result
