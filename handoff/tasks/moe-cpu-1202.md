# moe-cpu-1202 — MoE LLM on CPU only vs Typhoon 2.5 4B (MSI Cubi NUC AI, Core Ultra 7 155H, 28 W, no dGPU)

Owner: codex:12020954-a6b0
Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Update this file's `## Doing now` / Done / Next / Last commit and push a WIP commit around every step. Maintain `## File status`.

## Spec (copied from the user's STEP 2)
MoE LLM on CPU only (OLLAMA_LLM_LIBRARY=cpu, Ollama port 11435 via tools/ollama_serve.py, models on D:). Compare the current Typhoon 2.5 4B vs one or two small MoE models available in Ollama that speak Thai (e.g. qwen3:30b-a3b q4_K_M ~18 GB; gpt-oss:20b if Thai is OK; pick what fits RAM 31 GB with Voice + face running). Same Thai question set the Voice uses (tools/perf_turn.py / think_results), thinking OFF for a fair speed test. Measure: first token, tok/s while writing, total answer time, RAM, and Thai quality (exact facts, polite ending ครับ, invented facts) exactly as the earlier Typhoon tests did. The NUC has 28 W and up to 64 GB RAM: estimate with the same scaling as the NUC records in docs/experiments/experiment-records.md (search "Scaling to the real chips"; mask NUC_H = CPU affinity 0x3FFF = 6P+8E).
Max 3 rounds. Do NOT change the shipped default unless the MoE is BOTH faster AND equal or better in Thai quality; if it wins, make it a config switch only (default unchanged).

## Rules for this task
- NEVER run a timing benchmark while another one runs: they share the CPU. Lock file `.local/perf/BENCH_LOCK` in the MAIN repo folder E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK: before any timed run, wait until it does not exist, create it (write your name + time), delete it when the timed run ends (also on failure). The Claude face benchmarks use the same file. Model downloads (ollama pull) may run any time.
- All heavy jobs low priority (BelowNormal). No `--no-verify`. Do not touch the friend repos. Delete only your own temp files.
- Records: docs/experiments/experiment-records.md (raw numbers + table, include untested-on-real-NUC list), changelog entry via `python tools/changelog.py new moe-cpu "<title>" --kind new --area voice` then `python tools/changelog.py build`. Help only if user-visible. Run QC as the repo says (python qc/run_qc.py --quiet <checks>, full QC once before merge; Sonnet qc-runner is Claude-only, you run it yourself).
- Finish: PR from claude/moe-cpu-1202, ready (not draft), label auto-merge. Report numbers in the task file `| handoff/tasks/moe-cpu-1202.md | Round checkpoints and evidence | Doing | Git diff check | this checkpoint |
| docs/experiments/experiment-records.md | CPU-only MoE measurements and 28 W estimate | Done | 60 rows; grade and log reconciliation | this checkpoint |
| docs/changelog/entries/2026-12-02-moe-cpu.md | Experiment entry | Done | created by changelog tool | this checkpoint |
| docs/CHANGELOG.md | Generated changelog | Done | tools/changelog.py build | this checkpoint |
| results/index.html | Live results index link in the main PC tree | Pending | not run | uncommitted (PC only) |
| tools/codex_dispatch.py | Incoming bootstrap excluded, original preserved | Done | exact original blob and archived byte hash confirmed | this checkpoint |
## Facts found
- Main PC .local/think_bench_2026-11-04/bench.py: Thai fixture, one language retry, 96-token cap, manual 2/1/0 rubric. .local/perf/nuc/ollama_raw.py: first five Thai perf_turn questions and captured Voice system prompt.
- docs/experiments/experiment-records.md:1010: derive 28 W 155H from NUC_H using the upper half of the measured-reference ranges (compute 1.425-1.6x, decode time 1.1-1.2x).
## Result`.

## Doing now
Run focused quiet QC for the scoped tree under the claimed QC driver and shared BENCH_LOCK.
## Done
- Preflight: A58-3 in the live system plan; 275HX / 24 logical CPUs, 31.4 GiB RAM, 7.6-8.2 GiB available. Shared Ollama 0.34.2 on 127.0.0.1:11435; no CPU override found. Cached Thai 30B MoEs each have 17.3 GiB weights. Claude held BENCH_LOCK.
- Runner compiles and starts isolated CPU Ollama 0.34.2 in BelowNormal on 127.0.0.2:11435 with NUC_H inherited. LFM2 download started. Matched the existing 15 Thai prompts and original NUC perf_turn inputs.
- LFM2 Ollama pull produced HTTP 200 after 2m43s. Thai GGUF GET returned 206 with the expected 8,181,261,280 byte object. No inference yet.
- The Hugging Face client stalled after 1,163,919,360 bytes. A pinned 4 MiB request returned the expected 206 range.
- Both candidate files acquired. Typhoon GGUF 8,181,261,280 bytes and full SHA-256 ad5e5a4f2629298439dae97163af83ce106fd87e50f63a89aac067c0a10cf6a8 verified. Isolated import in progress. Scratch lock cleanup checks 3/3.
- Round 1: 60 timed first-pass answers, zero retries, one model at a time, lock released on exit. The two endpoint-specific model folders remained isolated from the default service. Evidence: .local/perf/moe-cpu-1202/r1.jsonl and r1-ollama.log (private, no raw credentials in Git).
- Experiment record has all 60 timing rows, manual grades and 28 W estimates. Built changelog. CPU memory comes from llama-server buffer logs plus measured system headroom; daemon RSS alone excluded the runner.
- Focused QC wrapper was stopped while Claude still held BENCH_LOCK. No QC checks started. Found that the initial 6fc5f2c2 checkpoint added the unowned bootstrap tool alongside the task file.
- Incoming bootstrap blob f49b7a0f preserved in 6fc5f2c2 and archived byte-for-byte at .local/perf/moe-cpu-1202/incoming-6fc5f2c2-codex_dispatch.py. No bootstrap code in final diff against main.
## Next
Run full quiet QC once after focused checks are green. Publish ready PR and label only after full QC.
## Last commit
1e9d0bba (scope plan); scoped tree in this checkpoint.
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/moe-cpu-1202.md | Round checkpoints and evidence | Doing | Git diff check | this checkpoint |
| docs/experiments/experiment-records.md | CPU-only MoE measurements and 28 W estimate | Done | 60 rows; grade and log reconciliation | this checkpoint |
| docs/changelog/entries/2026-12-02-moe-cpu.md | Experiment entry | Done | created by changelog tool | this checkpoint |
| docs/CHANGELOG.md | Generated changelog | Done | tools/changelog.py build | this checkpoint |
## Result
- Typhoon 4B / LFM2 8B / Typhoon 30B IQ2: 15-question p50 TTFT 0.31 / 2.79 / 0.32 s, decode 7.61 / 25.71 / 21.70 tok/s, answer 2.37 / 6.39 / 1.15 s; llama CPU buffers 2.55 / 4.76 / 7.80 GiB.
- Thai quality 22 / 5 / 16 out of 30, exact FAQ 5 / 3 / 4 out of 5, polite ending 15 / 4 / 14 out of 15. Typhoon 30B is 51% quicker to finish with worse Thai facts. One round is sufficient to reject both candidates; keep Typhoon 4B.
