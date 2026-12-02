# llm-runtimes-nvidia-1202 — NVIDIA answer-LLM runtimes vs Ollama

Owner: gemini:4b3bd76a-2d40-4ee6-ac96-431699369130

Run the plan in .local_plan.md (written by you earlier: TensorRT-LLM via WSL2 if possible, ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI CUDA and DirectML) on this PC (RTX 5070 Ti Laptop 12 GB, 31 GB RAM). Models: Typhoon 2.5 4B (shipped now) and the 30B-A3B MoE where a runtime can load it (best quant from handoff/tasks/moe-round2-1202.md when it exists). Baseline = Ollama llama.cpp CUDA as today (port 11435, tools/ollama_serve.py). Same Thai question set and same scoring rubric as PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE for Thai Voice: 15 quality + 5 turn questions, grade 2/1/0, ending ครับ, invented facts), thinking off. Measure first-token, tok/s, total p50/p95 ALONE and WITH face (python tools/face_ov_cams.py or face_ov_bench.py load style loop) + Voice hearing running, VRAM/RAM. Say plainly which runtime is impossible and why (WSL2, Blackwell, MoE). A runtime wins only if Thai quality is NOT worse and it is faster; Ollama stays the fallback. Config + opt-in tool in the style of tools/face_ov_bench.py; shipped default unchanged. Table to the coordinator at the end.

## Doing now
Step 2 (Model Export & Runtime Setup): build/convert `typhoon2.5-qwen3-4b` (from `D:\llm-runtimes-nvidia-1202\hf\typhoon2.5-qwen3-4b`) for ORT-GenAI CUDA (INT4), ORT-GenAI DirectML (INT4), ExLlamaV3 (4.0 bpw), ExLlamaV2 (check `v0.3.2+cu128.torch2.9.0` wheel + Qwen3-4B support), and TensorRT-LLM 1.3.0 in WSL2. Wait for `BENCH_LOCK` free before heavy builds or any timed run.

## Done
- Read `CLAUDE.md`, `HANDOFF.md`, `tools/ai_brief.txt`, `.local_plan.md`, `docs/systems/app-voice.md`, PR #305 record, `moe-round2-1202/score.py` + `run.py`, `.local/think_bench_2026-11-04/bench.py`, `.local/perf/nuc/think_prompts.jsonl`, `tools/stt_ov_bench.py`, `tools/perf_load.py`.
- Preflight hardware/OS check: RTX 5070 Ti Laptop GPU (12227 MiB VRAM, sm_120, driver 621.40, CUDA UMD 13.5); Win11 Python 3.12; NO Windows `nvcc`/`cl.exe`/Visual Studio; WSL2 Ubuntu 24.04/Py3.12 with `nvidia-smi`; free disk C: 36.2 GB, D: 113.9 GB, E: 1.1 GB.
- Runtime feasibility probed in separate venvs under `D:\llm-runtimes-nvidia-1202`:
  - `venv_exl3`: `exllamav3 1.6.8+cu128.torch2.9.0`, `torch 2.9.0+cu128`, CUDA `sm_120` OK, architectures include `qwen3.py` and `qwen3_moe.py`, `conversion/convert_model.py` present.
  - `venv_ort_cuda`: `onnxruntime-genai-cuda 0.20.0`, `onnxruntime-gpu 1.32.0`, `onnx-ir` installed; builder supports `qwen3` (`True`) but NOT `qwen3_moe` (`False`).
  - `venv_ort_dml`: `onnxruntime-genai-directml 0.13.1`, `onnxruntime-directml 1.24.4`, `onnx-ir` installed; builder supports `qwen3` (`True`) but NOT `qwen3_moe` (`False`).
  - `ExLlamaV2`: PyPI 0.3.2 has no Windows wheels, but GitHub release `v0.3.2` has `exllamav2-0.3.2+cu128.torch2.9.0-cp312-cp312-win_amd64.whl` (to test for 4B; Qwen3MoE unsupported).
  - `TensorRT-LLM`: WSL2 script `D:\llm-runtimes-nvidia-1202\setup_wsl_trt.sh` prepared for `tensorrt-llm==1.3.0`.
  - HF weights `D:\llm-runtimes-nvidia-1202\hf\typhoon2.5-qwen3-4b` (8.0 GB BF16) already downloaded; no prebuilt EXL2/EXL3/ONNX Typhoon 2.5 models on HF.
  - Local Ollama tags on `D:\local-ai\ollama-models`: `typhoon25-4b:latest`, `typhoon25-30b:latest`, `moe-cpu-1202-typhoon30b:iq2_xxs`.

## Next
- Wait for `BENCH_LOCK` (currently held by `gemini:camcaps-range-sim`), then export/convert Typhoon 2.5 4B for ORT-CUDA, ORT-DML, ExLlamaV3, install ExLlamaV2 wheel + WSL2 TensorRT-LLM 1.3.0.
- Run Round 1 timed benchmarks (20 PR #305 prompts, ALONE and WITH face+hearing load) under `BENCH_LOCK`, score with PR #305 rubric, iterate up to max 3 rounds (stop if gain < 2%).
- Ship opt-in config (`config/llm_nvidia_runtimes.json`) + tool (`tools/llm_nvidia_bench.py`) + QC check (`qc/checks/check_llm_nvidia_bench.py`) + subsystem build + experiment record + changelog + full QC + PR with `auto-merge`.

## Facts found
- `E:` has only 1.1 GB free; all venvs, HF downloads, and exports MUST live on `D:\llm-runtimes-nvidia-1202`.
- Exact PR #305 fixtures: 15 quality prompts in `E:\final_proj\mice\mice_system\.local\think_bench_2026-11-04\bench.py` (`th01..th15`, `system_for("th")`); 5 turn prompts in `E:\final_proj\mice\mice_system\.local\perf\nuc\think_prompts.jsonl` (`turn01..turn05`); exact rubric in `moe-round2-1202/.local/perf/moe-round2-1202/score.py`.
- `moe-round2-1202` confirmed `typhoon25-30b` Q4_K_M (17.3 GiB) and IQ4_XS (16.7 GiB) exceed PC headroom on CPU; IQ2_XXS (7.8 GiB) fits. None of ORT-GenAI CUDA/DML, ExLlamaV2, ExLlamaV3, or TensorRT-LLM support MoE CPU expert offload on 12 GB VRAM.
- `tools/stt_ov_bench.py` + `config/stt_openvino.json` belong to `app-voice` subsystem; `docs/experiments/experiment-records.md` belongs to `rl-compare`.
- Owner resumed under agy conversation id `gemini:4b3bd76a-2d40-4ee6-ac96-431699369130`.

## Last commit
ae92675a (preflight checkpoint)

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-nvidia-1202.md` | Claimed + Step 1 preflight findings | doing | not run | this checkpoint |
| `config/llm_nvidia_runtimes.json` | Planned opt-in NVIDIA runtime registry | pending | not run | uncommitted |
| `tools/llm_nvidia_bench.py` | Planned opt-in NVIDIA runtime benchmark & selector | pending | not run | uncommitted |
| `qc/checks/check_llm_nvidia_bench.py` | Planned QC gate for config + selector | pending | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Planned NVIDIA runtime benchmark section | pending | not run | uncommitted |

## Result
(pending)
