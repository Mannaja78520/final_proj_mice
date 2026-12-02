# llm-runtimes-nvidia-1202 — NVIDIA answer-LLM runtimes vs Ollama

Owner: gemini:4b3bd76a-2d40-4ee6-ac96-431699369130

Run the plan in .local_plan.md (written by you earlier: TensorRT-LLM via WSL2 if possible, ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI CUDA and DirectML) on this PC (RTX 5070 Ti Laptop 12 GB, 31 GB RAM). Models: Typhoon 2.5 4B (shipped now) and the 30B-A3B MoE where a runtime can load it (best quant from handoff/tasks/moe-round2-1202.md when it exists). Baseline = Ollama llama.cpp CUDA as today (port 11435, tools/ollama_serve.py). Same Thai question set and same scoring rubric as PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE for Thai Voice: 15 quality + 5 turn questions, grade 2/1/0, ending ครับ, invented facts), thinking off. Measure first-token, tok/s, total p50/p95 ALONE and WITH face (python tools/face_ov_cams.py or face_ov_bench.py load style loop) + Voice hearing running, VRAM/RAM. Say plainly which runtime is impossible and why (WSL2, Blackwell, MoE). A runtime wins only if Thai quality is NOT worse and it is faster; Ollama stays the fallback. Config + opt-in tool in the style of tools/face_ov_bench.py; shipped default unchanged. Table to the coordinator at the end.

## Doing now
Step 3 (Complete Round 1 for `ort_cuda_4b` + `trt_wsl_4b` & Round 2 optimization): installing CUDA 13 runtime DLLs for `venv_ort_cuda` and resuming WSL2 `tensorrt-llm==1.3.0` install; then run `ort_cuda_4b` (+ `trt_wsl_4b` if install completes) ALONE and WITH_LOAD, and run Round 2 to test whether ExLlamaV3's per-length Triton JIT stall can be eliminated.

## Done
- Built ORT-GenAI INT4 models (`t4b_ort_cuda_int4` 2.33 GB, `t4b_ort_dml_int4` 3.11 GB), ExLlamaV3 4.0 bpw (`t4b_exl3_4bpw`), installed ExLlamaV2 `v0.3.2+cu128.torch2.9.0`.
- Added opt-in registry `config/llm_nvidia_runtimes.json`, selector `tools/llm_nvidia_bench.py`, QC check `qc/checks/check_llm_nvidia_bench.py`, registered in `docs/systems.json` (`19302456`, targeted QC 54/54 PASS).
- Completed Round 1 ALONE (20 PR #305 prompts, `BENCH_LOCK` held and released):
  - `ollama_4b` (baseline): Q ttft 0.042s, 70.7 tok/s, p50 0.291s, p95 0.928s, **28/30**, FAQ 5/5, ครับ 15/15, inv 1, VRAM 3944 MiB. Turn p50 0.888s, ค่ะ 3/5.
  - `exl3_4b`: Q ttft 2.372s (Triton JIT per unseen prompt length; 0.037s cached), **93.7 tok/s**, p50 2.477s, **26/30**, FAQ 5/5, ครับ 15/15, inv 2, VRAM 3976 MiB. Turn p50 1.044s, ค่ะ 5/5.
  - `ollama_30b_iq2`: Q ttft 0.095s, **95.3 tok/s**, p50 0.563s, p95 7.148s, **14/30**, FAQ 4/5, inv 4, VRAM 9268 MiB. Turn p50 0.666s, ค่ะ 4/5.
  - `exl2_4b` (BF16, `paged=False` SDPA because no FA2 Win11 wheel): Q ttft 0.079s, 20.0 tok/s, p50 0.421s, **17/30**, VRAM 10120 MiB. Turn p50 5.146s, ค่ะ 0/5.
  - `ort_dml_4b`: Q ttft 0.539s, 30.3 tok/s, p50 1.127s, **22/30**, FAQ 4/5, inv 2, VRAM 5468 MiB. Turn p50 2.200s, ค่ะ 1/5.
- Completed Round 1 WITH_LOAD (InsightFace `buffalo_l` 5 Hz + `Thaweewat/whisper-th-medium-ct2` CUDA fp16 0.5 Hz, `BENCH_LOCK` held and released):
  - `ollama_4b`: Q ttft 0.172s, **75.2 tok/s**, p50 **0.434s**, p95 0.955s, **28/30**, VRAM 6517 MiB. Turn p50 0.792s.
  - `ollama_30b_iq2`: Q ttft 0.238s, 93.2 tok/s, p50 0.492s, **14/30**, VRAM 11841 MiB (near 12227 MiB limit).
  - `exl3_4b`: Q ttft 0.644s, decode collapsed 93.7 -> **10.7 tok/s**, p50 **1.997s** (4.6x slower than Ollama), **26/30**, VRAM 6525 MiB. Turn p50 4.676s.
  - `ort_dml_4b`: Q ttft 5.322s, decode collapsed 30.3 -> **4.0 tok/s**, p50 **9.881s** (22.8x slower than Ollama), **22/30**, VRAM 8056 MiB.

## Next
- Run `ort_cuda_4b` (ALONE + WITH_LOAD) once CUDA 13 DLLs finish installing in `venv_ort_cuda`.
- Run `trt_wsl_4b` (ALONE + WITH_LOAD) if WSL2 `tensorrt-llm==1.3.0` finishes installing; otherwise document exact WSL2/PyPI blocker.
- Round 2: evaluate whether any runtime can beat `ollama_4b` (28/30, 0.291s alone / 0.434s with load); stop if gain < 2% or quality drops.
- Record full tables in `docs/experiments/experiment-records.md`, add changelog, run full QC, open PR with `auto-merge`.

## Facts found
- `E:` has only 1.1 GB free; all venvs, HF downloads, and exports MUST live on `D:\llm-runtimes-nvidia-1202`.
- `typhoon2.5-qwen3-4b/chat_template.jinja` is plain ChatML (`<|im_start|>role\ncontent<|im_end|>\n`, no `<think>` tags).
- `onnxruntime-gpu 1.32.0` / `onnxruntime-genai-cuda 0.20.0` requires CUDA 13 `cublasLt64_13.dll` (not bundled by `onnxruntime-genai-cuda`).
- ExLlamaV2 `v0.3.2` `ExLlamaV2DynamicGenerator` asserts Flash Attention >= 2.5.7 for paged attention; `paged=False` SDPA falls back to 20 tok/s and 17/30 quality.
- ExLlamaV3 `1.6.8+cu128` hits ~2.4s Triton JIT recompile on every unseen prompt token length, AND under concurrent Face + Whisper CUDA load its Python/PyTorch decode loop collapses from 93.7 to 10.7 tok/s.
- Owner: `gemini:4b3bd76a-2d40-4ee6-ac96-431699369130`.

## Last commit
19302456 (opt-in config, selector, QC)

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-nvidia-1202.md` | Round 1 ALONE + WITH_LOAD results | doing | not run | this checkpoint |
| `config/llm_nvidia_runtimes.json` | Opt-in NVIDIA runtime registry (Ollama fallback) | done | `check_llm_nvidia_bench` PASS (54/54) | 19302456 |
| `tools/llm_nvidia_bench.py` | Opt-in NVIDIA runtime evaluator & selector | done | `check_llm_nvidia_bench` PASS (54/54) | 19302456 |
| `qc/checks/check_llm_nvidia_bench.py` | QC gate for registry, rubric, decider, lock | done | `check_llm_nvidia_bench` PASS (54/54) | 19302456 |
| `docs/systems.json` | Registered new files + `tools/gemini_dispatch.py` | done | `check_systems` PASS (54/54) | 19302456 |
| `docs/systems/app-voice.md` | Rebuilt subsystem header | done | `check_systems` PASS (54/54) | 19302456 |
| `docs/systems/agents.md` | Rebuilt subsystem header | done | `check_systems` PASS (54/54) | 19302456 |
| `docs/experiments/experiment-records.md` | Planned NVIDIA runtime benchmark section | pending | not run | uncommitted |

## Result
(pending)
