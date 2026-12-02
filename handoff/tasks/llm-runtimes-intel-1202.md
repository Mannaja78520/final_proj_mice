# llm-runtimes-intel-1202 — Answer-LLM runtimes on the Intel side vs Ollama

Owner: codex
Status: doing
Lease-until: 2026-12-02 18:54 +0700
Conversation: 01a23625-faf1-7ee2-ab1b-feda56c0c0d7
Updated: 2026-12-02 18:09 +0700
Branch: claude/llm-runtimes-intel-1202
Last commit: 0fc4c6c9
Plan: A58-5 (system)

Test every alternative runtime for the Voice's answer LLM on the Intel parts of this PC (Core Ultra 9 275HX: CPU, Arc iGPU GPU.0, NPU; RTX hidden: OLLAMA_LLM_LIBRARY=cpu / CUDA_VISIBLE_DEVICES=-1), vs today's Ollama (llama.cpp CPU, and Vulkan iGPU with OLLAMA_VULKAN=1 OLLAMA_IGPU_ENABLE=1): (1) OpenVINO GenAI (openvino-genai, LLMPipeline) on CPU / GPU.0 / NPU, (2) IPEX-LLM (Intel's llama.cpp / Ollama build for Arc iGPU), (3) llama.cpp Vulkan build directly. Each in its OWN venv or folder on D:. Models: Typhoon 2.5 4B (current shipped) and, when the MoE round 2 (handoff/tasks/moe-round2-1202.md, another Codex task) names its best quant, the Typhoon 2.5 30B-A3B MoE. Same Thai question set and same scoring as PR #305 (15 quality + 5 turn questions, rubric in the records; add the blind second-judge check from moe-round2 if it exists by then). Measure first-token, tok/s write, total p50/p95 ALONE and WITH face (tools/face_ov_bench.py load-style 10 fps loop or perf_load) + Voice hearing load running, RAM/VRAM, and the NUC_H-mask estimate (mask 0x3FFF; scaling in the NUC record). NPU: check which LLM sizes/formats it supports (static shapes, int4) and report plainly if Typhoon 4B does not fit. A runtime is auto-picked per PC only if Thai quality is NOT worse than Ollama and it is faster; Ollama stays the fallback. Wire the verdict only as config + tool in the style of tools/stt_ov_bench.py and tools/face_ov_bench.py (opt-in, default unchanged). Table to the coordinator at the end.

## Doing now
Finish the remaining compatible Mask/Mode cases inside one shared QC exclusion window. Each timed case still takes BENCH_LOCK. The IPEX FP16 full-PC run failed Thai quality, and its q8_0 NUC_H startup already failed. Stop that approach without further FP16 IPEX timing.
Finish round 3 under BENCH_LOCK. Hypothesis: FP16 avoids the IPEX warm-up assertion and batched OpenVINO can return CPU metrics. Fixed inputs: 4B GGUF, 20 Thai prompts, greedy decode, 2048 context/96 output tokens. One try per missing phase, at most 480 seconds per phase. Stop on preflight failure or no model verdict, and stop after round 3.

## Done
- Both direct Vulkan mask phases and full-PC Ollama Vulkan load completed. OpenVINO CPU NUC_H completed alone and hit the 8-minute/1 GiB phase guard after 11 of 20 loaded prompts. Retain all partial rows and exclude them from complete-phase comparisons.
- The reserved batch started. Direct Vulkan proved Intel(R) Graphics and 37/37 offloaded layers. Both ALL phases finished 20/20, with Thai p50 1.84/1.93 s, turn p50 4.88/4.53 s, and manual Thai 25/30 in each phase. Selector CLI replay still chose Ollama CPU. A58-4 kept 4B after IQ2 quality loss and measured IQ2/Q3 RAM refusals.
- OpenVINO CPU ALL loaded finished 20/20, with identical answers to its alone phase. Thai/turn p50 was 17.69/40.30 s; peak process-tree RSS 8.66 GiB. No runtime with complete scored full-PC evidence has qualified.
- OpenVINO CPU ALL alone finished 20/20. Thai/turn p50 was 1.91/3.93 s, manual Thai 23/30, five exact facts and 5/5 polite turns. The loaded phase is still running. Recalculated archived p50 from the ordered raw cohorts and clarified the 15-answer/5-turn fixture.
- Direct Vulkan b9994 warmed up in 8.351 s (586 input and 7 generated tokens), then failed Intel placement proof because the server did not log model residency. No Vulkan sample was accepted. Use higher logging for device proof within the same round, with the model and decode settings held fixed.
- Published the in-progress report, per-prompt Markdown download and matching front-page link under the real Hub's results folder. The local links and generated report were checked. Hub port 8642 refused the live route; leave the running services alone during shared QC and timing.
- IPEX ALL loaded exceeded the 120-second per-request limit. The benchmark released BENCH_LOCK. The opt-in CLI replayed the current scored full-PC file and saved Ollama CPU as both runtime and fallback.
- Draft PR #318 opened. IPEX FP16 ran all 20 full-PC alone prompts. It scored 0/30 on Thai answers and 0/5 polite turns. Median totals were 7.49 s for Thai answers and 7.33 s for turns. The timing traces and OpenVINO's NPU format documentation are in the experiment record.
- Merged origin/main at cc7072cd as 49aa1821. Resolved generated-file conflicts from merged sources, and preserved the pre-existing untracked dispatcher in a temp backup. Claimed lease in 4531ba6c.
- Saved eight completed 4B phases, raw prompt counters and failed rounds in the experiment record. Recovered the PR #305 driver from A58-4; first resumed preflight ran zero inference requests because the retired worktree path no longer existed. Last round now queues around shared QC and BENCH_LOCK.
OpenVINO GPU.0 and Ollama CPU ALL finished all 20 prompts under the shipped hearing load. NPU FRONTEND with static 1024 prompt failed Level Zero compiler ZE_RESULT_ERROR_INVALID_NULL_POINTER. Stop NPU compatibility retries after legacy and frontend both failed.
Round 2: OpenVINO CPU loaded Typhoon GGUF and returned text. Script expected DecodedResults from string overload, corrected to batch-of-one. CPU loaded retry failed warm-up or import; use shipped hearing options and fixed import. Reused A58-4 peer blind evidence and rules. Auto-review rejected a new Gemini payload, so fresh blind scores remain unavailable.
Round 1 alone: Ollama CPU ALL and NUC_H exactly matched all 20 historical answers. Ollama Intel Vulkan ALL/NUC_H medians were slower. Loaded startup stalled on Thai tokenizer retrieval; preserve those failures. Downloaded/extracted llama.cpp b9994 and IPEX-LLM 2.3.0b20250729 to separate D: folders.
Opt-in selector and 14 direct assertions passed on the current selector. Separate app defaults untouched. OpenVINO 2026.5 enumerates CPU, Intel GPU.0, RTX GPU.1 and Intel NPU. Intel runs select explicit devices.
A58-5 claimed in system plan. Pinned runtime installs launched on D:. Local benchmark and load runner compile. Face service port 8000 is down, so use isolated FaceAnalysis stages and the Voice Thai model with cached clips. No timed call started.
Recovered PR #305 fixture, baseline evidence, model locations and NUC estimates. Existing face owner holds BENCH_LOCK. PC assistant check already on.
## Next
Fill missing matrix cells, rerun both masks as applicable, record exact errors and verdict, then run shared QC when its driver is free.
## Last commit
910fe859 (FP16 SYCL alone and NPU format evidence)
## File status
Baseline: cc7072cd after merge. The pre-existing dispatcher was copied out of the tree before Git installed the tracked version.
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
| `docs/experiments/experiment-records.md` | Intel benchmark report with complete and partial measurements | committed | generator checked; shared QC pending | this checkpoint |
| docs/systems/agents.md | Generated task ownership | implemented | full QC pending | 569e171d |
| docs/systems/qc.md | Generated check ownership | implemented | full QC pending | 569e171d |
| `results/index.html` (real root) | Latest-results link to Intel report | PC-local | local route and target checked; Hub offline | local |
| `results/intel-answer-runtime-1202/index.html` (real root) | Report summary | PC-local | HTML and link checked | local |
| `results/intel-answer-runtime-1202/measurements.md` (real root) | Downloadable timings | PC-local | file checked | local |
| `.local/latest-results-1105/build_catalog.py` (real root) | Preserve report link in normal rebuild | PC-local | matching link verified | local |
## Facts found
IPEX r2 SYCL allocated all model layers but asserted K type F16/F32/I8 at warm-up. NPU r2 compiled up to Broadcast_196, then failed because target sequence size was zero. PR #305 replay prompt evaluations top out at 600 tokens.
tools/systems.py verify on the original tree flags the pre-existing untracked tools/codex_dispatch.py. Preserve it. Run the repository gate in a clean detached checkout of the exact tested commit.
PR #305 records at docs/experiments/experiment-records.md:1133. Prior local driver: ../moe-cpu-1202/.local/perf/moe-cpu-1202/bench_cpu.py. D:/local-ai/models has the 4B GGUF. MoE round 2 has no verdict yet.
## Blocked
NPU compilation failed with both GGUF readers. Fresh Gemini judging blocked by automatic approval review. Any MoE replay depends on the A58-4 quant verdict and fit.
## Result
Preliminary alone p50 (Thai quality / turn): CPU ALL 0.98 / 2.77 s, NUC_H 0.87 / 2.44 s. Ollama Intel Vulkan ALL 1.69 / 4.14 s, NUC_H 1.67 / 4.09 s. ALL loaded p50 (quality/turn): CPU 1.19/3.06 s, OpenVINO GPU.0 1.51/4.06 s. Face attempted 10 fps and completed about 0.6–1.4 fps in these phases. Hearing worker completed one clip in each phase. Remaining devices and masks queued.
