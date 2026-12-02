# llm-runtimes-nvidia-1202 — NVIDIA answer-LLM runtimes vs Ollama

Owner: gemini (Gemini 4 Neon High via tools/gemini_dispatch.py). Coordinator: Claude. Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Keep THIS file current at every step (## Doing now / Done / Next / Last commit / File status) and push a WIP commit around every step. Standing user approvals: run anything, install into separate venvs (heavy files on D:\), delete only your own temp files, PR with label auto-merge after full QC green. NEVER run two timing benchmarks at once: before any timed run wait until E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK does not exist, create it (name+time), delete it after (also on failure), and ALSO check python tools/plan.py show for a RUNNING camcaps timing line. Low priority for heavy jobs. Do not touch friend repos or shipped defaults. Records: docs/experiments/experiment-records.md; changelog: python tools/changelog.py new <slug> "<title>" --kind new --area <area>, then build. Max 3 rounds, stop if gain < 2%. Report in ## Result.

Run the plan in .local_plan.md (written by you earlier: TensorRT-LLM via WSL2 if possible, ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI CUDA and DirectML) on this PC (RTX 5070 Ti Laptop 12 GB, 31 GB RAM). Models: Typhoon 2.5 4B (shipped now) and the 30B-A3B MoE where a runtime can load it (best quant from handoff/tasks/moe-round2-1202.md when it exists). Baseline = Ollama llama.cpp CUDA as today (port 11435, tools/ollama_serve.py). Same Thai question set and same scoring rubric as PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE for Thai Voice: 15 quality + 5 turn questions, grade 2/1/0, ending ครับ, invented facts), thinking off. Measure first-token, tok/s, total p50/p95 ALONE and WITH face (python tools/face_ov_cams.py or face_ov_bench.py load style loop) + Voice hearing running, VRAM/RAM. Say plainly which runtime is impossible and why (WSL2, Blackwell, MoE). A runtime wins only if Thai quality is NOT worse and it is faster; Ollama stays the fallback. Config + opt-in tool in the style of tools/face_ov_bench.py; shipped default unchanged. Table to the coordinator at the end.

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
