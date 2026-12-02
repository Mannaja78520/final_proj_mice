# llm-runtimes-nvidia-1202 — NVIDIA answer-LLM runtimes vs Ollama

Owner: gemini:4b3bd76a-2d40-4ee6-ac96-431699369130
Branch: claude/llm-runtimes-nvidia-1202
Plan: -
Updated: 2026-12-02 16:10
Last commit: 59d76a03

Run the plan in .local_plan.md (written by you earlier: TensorRT-LLM via WSL2 if possible, ExLlamaV2, ExLlamaV3, ONNX Runtime GenAI CUDA and DirectML) on this PC (RTX 5070 Ti Laptop 12 GB, 31 GB RAM). Models: Typhoon 2.5 4B (shipped now) and the 30B-A3B MoE where a runtime can load it (best quant from handoff/tasks/moe-round2-1202.md when it exists). Baseline = Ollama llama.cpp CUDA as today (port 11435, tools/ollama_serve.py). Same Thai question set and same scoring rubric as PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE for Thai Voice: 15 quality + 5 turn questions, grade 2/1/0, ending ครับ, invented facts), thinking off. Measure first-token, tok/s, total p50/p95 ALONE and WITH face (python tools/face_ov_cams.py or face_ov_bench.py load style loop) + Voice hearing running, VRAM/RAM. Say plainly which runtime is impossible and why (WSL2, Blackwell, MoE). A runtime wins only if Thai quality is NOT worse and it is faster; Ollama stays the fallback. Config + opt-in tool in the style of tools/face_ov_bench.py; shipped default unchanged. Table to the coordinator at the end.

## Doing now
Done — opening PR ready for review/merge after `--quick` QC verifies `.local_plan.md` removal.

## Done
- Built ORT-GenAI INT4 (`t4b_ort_cuda_int4` 2.33 GB, `t4b_ort_dml_int4` 3.11 GB) and ExLlamaV3 4.0 bpw (`t4b_exl3_4bpw`); installed ExLlamaV2 `v0.3.2+cu128.torch2.9.0`.
- Added opt-in registry `config/llm_nvidia_runtimes.json`, selector `tools/llm_nvidia_bench.py` (fixed baseline model match for `--decide`), QC gate `qc/checks/check_llm_nvidia_bench.py`, registered in `docs/systems.json`.
- Completed Round 1 ALONE + WITH_LOAD (InsightFace 5 Hz + cached `Thaweewat/whisper-th-medium-ct2` CUDA fp16 0.5 Hz) and Round 2 ExLlamaV3 warm/`max_chunk_size=512` ALONE under `BENCH_LOCK`.
- Verified `tools/llm_nvidia_bench.py --decide` on real `r1_alone` and `r1_with_load`: `winner = ollama_cuda`, `passed = false` (shipped default unchanged).
- Recorded full results in `docs/experiments/experiment-records.md` and built changelog `docs/changelog/entries/2026-12-02-llm-runtimes-nvidia.md` -> `docs/CHANGELOG.md`.
- Ran full QC (`python qc/run_qc.py --quiet`): 11508 passed, 5 failed (1 was loose `.local_plan.md` at repo root -> removed; 4 were pre-existing `check_i18n` hits on physical `Logitech_BRIO` webcam name + `could_not_ask_this_PC_what_it_` on untouched `home`/`camera` pages).

## Next
- Coordinator: review PR and merge (or add `auto-merge` once `check_i18n` on PC webcam is cleared).

## Facts found
- `typhoon2.5-qwen3-4b/chat_template.jinja` is plain ChatML (`<|im_start|>role\ncontent<|im_end|>\n`, no `<think>` tags).
- `onnxruntime_genai.models.builder` lacks `qwen3_moe`; ExLlamaV2/ExLlamaV3/TensorRT-LLM have no MoE CPU expert offload on 12 GB VRAM.
- ExLlamaV3 `1.6.8+cu128` beats Ollama ALONE when warmed (0.232s vs 0.291s), but hits 2.0–2.4s Triton JIT stalls on unseen prompt lengths, drops Thai quality (26/30 vs 28/30, 2 vs 1 inv), and collapses to 10.7 tok/s (1.997s p50) under concurrent Face + Whisper CUDA load.
- ExLlamaV2 `0.3.2` blocks paged attention without FA2 (`paged=False` SDPA = 20 tok/s, 17/30, 10.1 GiB VRAM).
- ORT-CUDA `0.20.0` (`onnxruntime-gpu 1.32.0`) links CUDA 13 `cublasLt64_13.dll` (missing; 427 MB `nvidia-cublas` hit PyPI timeout/hash error on ~200 KB/s link); TensorRT-LLM `1.3.0` WSL2 stalled >45 min at 395 MB on `pypi.nvidia.com` timeouts (native Windows dropped in 0.17+/1.x).
- Owner: `gemini:4b3bd76a-2d40-4ee6-ac96-431699369130`.

## Last commit
05bef1df (experiment record + changelog)

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `handoff/tasks/llm-runtimes-nvidia-1202.md` | Final Result + full QC evidence | done | `check_handoff_first` PASS | this checkpoint |
| `.local_plan.md` | Deleted loose root plan file | done | `check_root_tidy` via `--quick` | this checkpoint |
| `config/llm_nvidia_runtimes.json` | Opt-in NVIDIA runtime registry (Ollama fallback) | done | full QC `check_llm_nvidia_bench` PASS | 19302456 |
| `tools/llm_nvidia_bench.py` | Opt-in evaluator + baseline-model `--decide` fix | done | full QC + `--decide` on real JSON PASS | 05bef1df |
| `qc/checks/check_llm_nvidia_bench.py` | QC gate for registry, rubric, decider, lock | done | full QC PASS | 19302456 |
| `docs/systems.json` | Registered new files + `tools/gemini_dispatch.py` | done | full QC `check_systems` PASS | 19302456 |
| `docs/systems/app-voice.md` | Rebuilt subsystem header | done | full QC `check_systems` PASS | 19302456 |
| `docs/systems/agents.md` | Rebuilt subsystem header | done | full QC `check_systems` PASS | 19302456 |
| `docs/systems/motion-smooth.md` | Rebuilt subsystem header | done | full QC `check_systems` PASS | 05bef1df |
| `docs/systems/qc.md` | Rebuilt subsystem header | done | full QC `check_systems` PASS | 05bef1df |
| `docs/systems/rl-compare.md` | Rebuilt subsystem header | done | full QC `check_systems` PASS | 05bef1df |
| `docs/experiments/experiment-records.md` | Added 2026-12-02 NVIDIA runtimes record | done | full QC PASS | 05bef1df |
| `docs/changelog/entries/2026-12-02-llm-runtimes-nvidia.md` | Added changelog entry | done | full QC `check_changelog` PASS | 05bef1df |
| `docs/CHANGELOG.md` | Rebuilt changelog | done | full QC `check_changelog` PASS | 05bef1df |

## Result
**Decision: KEEP Ollama llama.cpp CUDA (`typhoon25-4b:latest`, Q4_K_M) as shipped default and fallback.** No candidate matched or beat Ollama's Thai quality (28/30, 1 invented) and concurrent-load latency (0.434s p50).

| Runtime (RTX 5070 Ti 12 GB) | ALONE Q TTFT / tok/s / p50 (p95) | WITH_LOAD Q TTFT / tok/s / p50 | Thai /30 (inv) | Peak VRAM (ALONE / LOAD) | Status |
|---|---|---|---|---|---|
| Ollama CUDA 4B Q4_K_M (baseline) | 0.042s / 70.7 / 0.291s (0.928s) | 0.172s / 75.2 / 0.434s | 28/30 (1) | 3944 / 6517 MiB | **KEEP (default + fallback)** |
| Ollama CUDA 30B-A3B IQ2_XXS | 0.095s / 95.3 / 0.563s (7.148s) | 0.238s / 93.2 / 0.492s | 14/30 (4) | 9268 / 11841 MiB | Reject (quality collapse, VRAM ceiling) |
| ExLlamaV3 1.6.8 4B EXL3 (R1 cold / R2 warm) | 2.372s->0.064s / 93.7->89.8 / 2.477s->0.232s | 0.644s / 10.7 / 1.997s | 26/30 (2) | 3976 / 6525 MiB | Reject (JIT stalls, 4.6x slower under load, 26/30) |
| ExLlamaV2 0.3.2 4B BF16 (`paged=False`) | 0.079s / 20.0 / 0.421s (1.571s) | skipped (10.1 GiB VRAM) | 17/30 (1) | 10120 MiB | Reject (no Win11 FA2, slow, 17/30) |
| ORT-GenAI DirectML 0.13.1 4B INT4 | 0.539s / 30.3 / 1.127s (1.404s) | 5.322s / 4.0 / 9.881s | 22/30 (2) | 5468 / 8056 MiB | Reject (22.8x slower under load, 22/30, no MoE) |
| ORT-GenAI CUDA 0.20.0 4B INT4 | blocked (`cublasLt64_13.dll` missing) | blocked | (same INT4) | — | Blocked (CUDA 13 DLL PyPI timeout; no MoE) |
| TensorRT-LLM 1.3.0 (WSL2 Ubuntu) | blocked (WSL2 `pypi.nvidia.com` timeout) | blocked | — | — | Impossible native Win; blocked WSL2 install; no MoE offload |
