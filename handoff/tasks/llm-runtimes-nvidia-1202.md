# llm-runtimes-nvidia-1202 — NVIDIA answer-LLM runtimes vs Ollama

Owner: gemini:4b3bd76a-2d40-4ee6-ac96-431699369130

Run the plan in .local_plan.md (written by you earlier: TensorRT-LLM via WSL2 if possible, ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI CUDA and DirectML) on this PC (RTX 5070 Ti Laptop 12 GB, 31 GB RAM). Models: Typhoon 2.5 4B (shipped now) and the 30B-A3B MoE where a runtime can load it (best quant from handoff/tasks/moe-round2-1202.md when it exists). Baseline = Ollama llama.cpp CUDA as today (port 11435, tools/ollama_serve.py). Same Thai question set and same scoring rubric as PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE for Thai Voice: 15 quality + 5 turn questions, grade 2/1/0, ending ครับ, invented facts), thinking off. Measure first-token, tok/s, total p50/p95 ALONE and WITH face (python tools/face_ov_cams.py or face_ov_bench.py load style loop) + Voice hearing running, VRAM/RAM. Say plainly which runtime is impossible and why (WSL2, Blackwell, MoE). A runtime wins only if Thai quality is NOT worse and it is faster; Ollama stays the fallback. Config + opt-in tool in the style of tools/face_ov_bench.py; shipped default unchanged. Table to the coordinator at the end.

## Doing now
Step 2 (Model Export & Runtime Setup): waiting for ExLlamaV3 4.0 bpw conversion (`t4b_exl3_4bpw`) and WSL2 TensorRT-LLM 1.3.0 install to finish; then run Round 1 timed benchmarks (20 PR #305 prompts, ALONE and WITH face+hearing load) under `BENCH_LOCK`.

## Done
- Read `CLAUDE.md`, `HANDOFF.md`, `tools/ai_brief.txt`, `.local_plan.md`, `docs/systems/app-voice.md`, PR #305 record, `moe-round2-1202/score.py` + `run.py`, `.local/think_bench_2026-11-04/bench.py`, `.local/perf/nuc/think_prompts.jsonl`, `tools/stt_ov_bench.py`, `tools/perf_load.py`.
- Preflight hardware/OS check: RTX 5070 Ti Laptop GPU (12227 MiB VRAM, sm_120, driver 621.40, CUDA UMD 13.5); Win11 Python 3.12; NO Windows `nvcc`/`cl.exe`/Visual Studio; WSL2 Ubuntu 24.04/Py3.12 with `nvidia-smi`; free disk C: 36.2 GB, D: 113.9 GB, E: 1.1 GB.
- Built ORT-GenAI INT4 models from `D:\llm-runtimes-nvidia-1202\hf\typhoon2.5-qwen3-4b`:
  - `D:\llm-runtimes-nvidia-1202\models\t4b_ort_cuda_int4` (2.33 GB, CUDA EP INT4, `onnxruntime-genai-cuda 0.20.0`).
  - `D:\llm-runtimes-nvidia-1202\models\t4b_ort_dml_int4` (3.11 GB, DirectML EP INT4, `onnxruntime-genai-directml 0.13.1`).
  - Confirmed both ORT builders support `qwen3` (`True`) and NOT `qwen3_moe` (`False`).
- Installed `ExLlamaV2 v0.3.2+cu128.torch2.9.0` into `D:\llm-runtimes-nvidia-1202\venv_exl2` (`EXL2_OK 0.3.2 2.9.0+cu128 True`); confirmed `architecture.py` supports `Qwen3ForCausalLM` + `Qwen3MoeForCausalLM` (no CPU expert offload).
- Started ExLlamaV3 4.0 bpw conversion (`-cr 32 -cc 1024`) to `D:\llm-runtimes-nvidia-1202\models\t4b_exl3_4bpw` and WSL2 `tensorrt-llm==1.3.0` install (`~/trt_tmp_1202/root/envs/trt`).
- Built modular benchmark harness in `D:\llm-runtimes-nvidia-1202\bench\` (`fixtures.py`, `worker_ollama.py`, `worker_ort.py`, `worker_exl3.py`, `worker_exl2.py`, `worker_trt.py`, `load_face.py`, `load_voice.py`, `run_bench.py`) using exact 20 PR #305 prompts + rubric + `BENCH_LOCK`.
- Added opt-in registry `config/llm_nvidia_runtimes.json`, selector `tools/llm_nvidia_bench.py`, QC check `qc/checks/check_llm_nvidia_bench.py`, registered in `docs/systems.json` (`app-voice` + `agents` for `tools/gemini_dispatch.py`), rebuilt `docs/systems/`, verified targeted QC (`54 passed, 0 failed in 11.6s`).

## Next
- Once ExLlamaV3 conversion + WSL2 TRT-LLM install complete, run Round 1 timed benchmarks (ALONE + WITH face+hearing load) under `BENCH_LOCK`.
- Score all outputs with PR #305 rubric, iterate up to max 3 rounds (stop if gain < 2%).
- Update `config/llm_nvidia_runtimes.json` notes with measured verdict, record full results in `docs/experiments/experiment-records.md`, add changelog, run full QC, open PR with `auto-merge`.

## Facts found
- `E:` has only 1.1 GB free; all venvs, HF downloads, and exports MUST live on `D:\llm-runtimes-nvidia-1202`.
- `typhoon2.5-qwen3-4b/chat_template.jinja` is plain ChatML (`<|im_start|>role\ncontent<|im_end|>\n`, no `<think>` tags), matching `typhoon4b.Modelfile`.
- Exact PR #305 fixtures: 15 quality prompts in `.local/think_bench_2026-11-04/bench.py` (`th01..th15`), 5 turn prompts in `.local/perf/nuc/think_prompts.jsonl` (`turn01..turn05`), rubric in `moe-round2-1202/.local/perf/moe-round2-1202/score.py`.
- `moe-round2-1202` confirmed `typhoon25-30b` Q4_K_M (17.3 GiB) and IQ4_XS (16.7 GiB) exceed PC headroom on CPU; IQ2_XXS (7.8 GiB) fits. None of ORT-GenAI, ExLlamaV2, ExLlamaV3, or TensorRT-LLM support MoE CPU expert offload on 12 GB VRAM.
- Owner resumed under agy conversation id `gemini:4b3bd76a-2d40-4ee6-ac96-431699369130`.

## Last commit
ae2192b4 (preflight & feasibility)

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-nvidia-1202.md` | Step 2 checkpoint + harness/QC done | doing | not run | this checkpoint |
| `config/llm_nvidia_runtimes.json` | Opt-in NVIDIA runtime registry (Ollama fallback) | done | `check_llm_nvidia_bench` PASS (54/54) | this checkpoint |
| `tools/llm_nvidia_bench.py` | Opt-in NVIDIA runtime evaluator & selector | done | `check_llm_nvidia_bench` PASS (54/54) | this checkpoint |
| `qc/checks/check_llm_nvidia_bench.py` | QC gate for registry, rubric, decider, lock | done | `check_llm_nvidia_bench` PASS (54/54) | this checkpoint |
| `docs/systems.json` | Registered new files + `tools/gemini_dispatch.py` | done | `check_systems` PASS (54/54) | this checkpoint |
| `docs/systems/app-voice.md` | Rebuilt subsystem header | done | `check_systems` PASS (54/54) | this checkpoint |
| `docs/systems/agents.md` | Rebuilt subsystem header | done | `check_systems` PASS (54/54) | this checkpoint |
| `docs/experiments/experiment-records.md` | Planned NVIDIA runtime benchmark section | pending | not run | uncommitted |

## Result
(pending)
