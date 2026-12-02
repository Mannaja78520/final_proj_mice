---
date: 2026-12-02
kind: new
prs: -
area: voice
title: Evaluate NVIDIA answer-LLM runtimes vs Ollama CUDA and add opt-in selector
---
Problem: Needed measured evidence on whether ExLlamaV3, ExLlamaV2, ONNX Runtime GenAI (CUDA/DirectML), or TensorRT-LLM beats Ollama llama.cpp CUDA for Thai Voice on RTX 5070 Ti 12 GB.
Method: Added opt-in registry `config/llm_nvidia_runtimes.json`, evaluator `tools/llm_nvidia_bench.py`, and QC gate `qc/checks/check_llm_nvidia_bench.py`; benchmarked 20 PR #305 Thai prompts ALONE and WITH Face + Whisper CUDA load.
Numbers: Ollama CUDA 4B stayed best (28/30 Thai, 0.291s ALONE / 0.434s WITH_LOAD); ExLlamaV3 dropped to 26/30 and 1.997s WITH_LOAD, DirectML 22/30 and 9.881s, ExLlamaV2 17/30; shipped default unchanged (`docs/experiments/experiment-records.md`).
