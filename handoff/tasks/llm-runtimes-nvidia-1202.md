# llm-runtimes-nvidia-1202 — NVIDIA answer-LLM runtimes vs Ollama

Owner: gemini (Gemini 4 Neon High via tools/gemini_dispatch.py). Coordinator: Claude. Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Keep THIS file current at every step (## Doing now / Done / Next / Last commit / File status) and push a WIP commit around every step. Standing user approvals: run anything, install into separate venvs (heavy files on D:\), delete only your own temp files, PR with label auto-merge after full QC green. NEVER run two timing benchmarks at once: before any timed run wait until E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK does not exist, create it (name+time), delete it after (also on failure), and ALSO check python tools/plan.py show for a RUNNING camcaps timing line. Low priority for heavy jobs. Do not touch friend repos or shipped defaults. Records: docs/experiments/experiment-records.md; changelog: python tools/changelog.py new <slug> "<title>" --kind new --area <area>, then build. Max 3 rounds, stop if gain < 2%. Report in ## Result.

Run the plan in .local_plan.md (written by you earlier: TensorRT-LLM via WSL2 if possible, ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI CUDA and DirectML) on this PC (RTX 5070 Ti Laptop 12 GB, 31 GB RAM). Models: Typhoon 2.5 4B (shipped now) and the 30B-A3B MoE where a runtime can load it (best quant from handoff/tasks/moe-round2-1202.md when it exists). Baseline = Ollama llama.cpp CUDA as today (port 11435, tools/ollama_serve.py). Same Thai question set and same scoring rubric as PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE for Thai Voice: 15 quality + 5 turn questions, grade 2/1/0, ending ครับ, invented facts), thinking off. Measure first-token, tok/s, total p50/p95 ALONE and WITH face (python tools/face_ov_cams.py or face_ov_bench.py load style loop) + Voice hearing running, VRAM/RAM. Say plainly which runtime is impossible and why (WSL2, Blackwell, MoE). A runtime wins only if Thai quality is NOT worse and it is faster; Ollama stays the fallback. Config + opt-in tool in the style of tools/face_ov_bench.py; shipped default unchanged. Table to the coordinator at the end.

## Doing now
Step 1 (Preflight & Runtime Feasibility Probe): probe installability and wheel/model support on this PC (RTX 5070 Ti 12 GB sm_120, Win11 Py3.12, WSL2 Ubuntu Py3.12, no Windows MSVC/nvcc) for TensorRT-LLM (WSL2), ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI (CUDA EP + DirectML EP), plus inspect HuggingFace `scb10x/typhoon2.5-qwen3-4b` and `moe-round2-1202` best MoE quant. Put all venvs/models under `D:\llm-runtimes-nvidia-1202`. No timed runs while `BENCH_LOCK` is held.

## Done
- Read `CLAUDE.md`, `HANDOFF.md`, `tools/ai_brief.txt`, `.local_plan.md`, `docs/systems/app-voice.md`, PR #305 record, `moe-cpu-1202/bench_cpu.py`, `moe-round2-1202/score.py`, `tools/stt_ov_bench.py`, `tools/perf_load.py`.
- Preflight hardware/OS check: RTX 5070 Ti Laptop GPU (12227 MiB VRAM, driver 621.40, CUDA UMD 13.5); 5413 MiB currently used by resident `apps/voice/service.py` (PID 45284), 6532 MiB free; Win11 Python 3.12; NO Windows `nvcc`/`cl.exe`/Visual Studio; WSL2 Ubuntu 24.04/Py3.12 available with `nvidia-smi` GPU passthrough; free disk C: 36.2 GB, D: 113.9 GB, E: 1.1 GB.
- Checked `BENCH_LOCK`: currently held by `codex:12021146-9413` (moe-round2-1202). Checked `D:\local-ai\ollama-models`: `typhoon25-4b`, `typhoon25-30b`, `moe-cpu-1202-typhoon30b`, `qwen3-30b-a3b` present.

## Next
- Probe PyPI/GitHub wheels & WSL2/Win11 installs for ORT-GenAI CUDA, ORT-GenAI DirectML, ExLlamaV2, ExLlamaV3, and TensorRT-LLM (WSL2) into separate venvs under `D:\llm-runtimes-nvidia-1202`.
- Download/convert Typhoon 2.5 4B (and 30B-A3B where loadable) for each feasible runtime; confirm exact ChatML template + thinking off.
- Wait for `BENCH_LOCK` free, then run Round 1 timed benchmarks (20 PR #305 prompts, ALONE and WITH face+hearing load), score with PR #305 rubric, iterate up to max 3 rounds (stop if gain < 2%).
- Ship opt-in config + tool + QC check + subsystem build + experiment record + changelog + full QC + PR with `auto-merge`.

## Facts found
- `E:` has only 1.1 GB free; all venvs, HF downloads, and exports MUST live on `D:\llm-runtimes-nvidia-1202` (113.9 GB free).
- `D:\local-ai\models\typhoon4b.Modelfile` uses plain ChatML `<|im_start|>role\ncontent<|im_end|>\n` with `temperature 0`, `num_ctx 2048`.
- `tools/stt_ov_bench.py` + `config/stt_openvino.json` belong to `app-voice` subsystem; `docs/experiments/experiment-records.md` belongs to `rl-compare`.
- `llm-runtimes-intel-1202` uses `config/llm_runtime_choice.json` + `tools/llm_runtime_choice.py`; NVIDIA opt-in config/tool will use distinct filenames (`config/llm_nvidia_runtimes.json`, `tools/llm_nvidia_bench.py`) to avoid merge clashes.
- Session id: `gemini:12021232-3159`.

## Last commit
033ea5af (handoff claim pending)

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-nvidia-1202.md` | Preflight + Step 1 claim | doing | not run | this checkpoint |
| `config/llm_nvidia_runtimes.json` | Planned opt-in NVIDIA runtime registry | pending | not run | uncommitted |
| `tools/llm_nvidia_bench.py` | Planned opt-in NVIDIA runtime benchmark & selector | pending | not run | uncommitted |
| `qc/checks/check_llm_nvidia_bench.py` | Planned QC gate for config + selector | pending | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Planned NVIDIA runtime benchmark section | pending | not run | uncommitted |

## Result
(pending)
