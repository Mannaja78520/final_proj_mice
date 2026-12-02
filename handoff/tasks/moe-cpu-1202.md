# moe-cpu-1202 — MoE LLM on CPU only vs Typhoon 2.5 4B (MSI Cubi NUC AI, Core Ultra 7 155H, 28 W, no dGPU)

Owner: codex:12020954-a6b0
Updated: 2026-12-02T11:08:50+07:00
Branch: claude/moe-cpu-1202
Last commit: 45aad447
Plan: A58-3 (system)
Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Update this file's `## Doing now` / Done / Next / Last commit and push a WIP commit around every step. Maintain `## File status`.

## Goal
Spec copied from the user's STEP 2.
MoE LLM on CPU only (OLLAMA_LLM_LIBRARY=cpu, Ollama port 11435 via tools/ollama_serve.py, models on D:). Compare the current Typhoon 2.5 4B vs one or two small MoE models available in Ollama that speak Thai (e.g. qwen3:30b-a3b q4_K_M ~18 GB; gpt-oss:20b if Thai is OK; pick what fits RAM 31 GB with Voice + face running). Same Thai question set the Voice uses (tools/perf_turn.py / think_results), thinking OFF for a fair speed test. Measure: first token, tok/s while writing, total answer time, RAM, and Thai quality (exact facts, polite ending ครับ, invented facts) exactly as the earlier Typhoon tests did. The NUC has 28 W and up to 64 GB RAM: estimate with the same scaling as the NUC records in docs/experiments/experiment-records.md (search "Scaling to the real chips"; mask NUC_H = CPU affinity 0x3FFF = 6P+8E).
Max 3 rounds. Do NOT change the shipped default unless the MoE is BOTH faster AND equal or better in Thai quality; if it wins, make it a config switch only (default unchanged).

## Rules for this task
- NEVER run a timing benchmark while another one runs: they share the CPU. Lock file `.local/perf/BENCH_LOCK` in the MAIN repo folder E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK: before any timed run, wait until it does not exist, create it (write your name + time), delete it when the timed run ends (also on failure). The Claude face benchmarks use the same file. Model downloads (ollama pull) may run any time.
- All heavy jobs low priority (BelowNormal). No `--no-verify`. Do not touch the friend repos. Delete only your own temp files.
- Records: docs/experiments/experiment-records.md (raw numbers + table, include untested-on-real-NUC list), changelog entry via `python tools/changelog.py new moe-cpu "<title>" --kind new --area voice` then `python tools/changelog.py build`. Help only if user-visible. Run QC as the repo says (python qc/run_qc.py --quiet <checks>, full QC once before merge; Sonnet qc-runner is Claude-only, you run it yourself).
- Finish: ready PR from claude/moe-cpu-1202 with auto-merge after full green QC. Record results here.

## Doing now
Publish the ready PR from the exact full-QC-passing tree and wait for quick-qc and the auto-merge workflow.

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
- Focused QC on dd326d15: 245 passed, 2 failed. Required top-level task fields were missing and docs/systems/agents.md had not been regenerated after adding the task. Voice and changelog checks passed. Private evidence: .local/perf/moe-cpu-1202/focused-done.json and focused-first.log.

- Required fields restored and the generated agents header includes this task. No report, runtime, or changelog change since focused QC.

- Focused metadata rerun on 315462ac passed 194/194. Evidence: .local/perf/moe-cpu-1202/focused-meta-done.json and focused-meta.log.

- First full QC on acdac987: 11,468 passed, 1 failed. check_plan_live expected docs/PLAN.html and the wrapper supplied a private path. check_flash_remote and check_safe_motion were green on the suite's isolated retry. Evidence: .local/perf/moe-cpu-1202/full-first.log and full-done.json. Frozen report-only tree 4323e7f3590f82ec8307032fa1d3ba41ebada084.

- Full standard QC on 45aad447 passed 11,469/11,469 in 631.1 s. Private evidence: .local/perf/moe-cpu-1202/full-standard.log and full-standard-done.json. Resolved the plan-path failure by using the standard environment. BENCH_LOCK released.
- Results Voice card links to the GitHub-verified pinned report blob 2c04655dd47dd8ed5a051d1a1ca2832ce883a2e5.

## Next
1. Retire this handoff from the candidate and confirm the tree equals 4323e7f3590f82ec8307032fa1d3ba41ebada084.
2. Publish the ready PR with auto-merge, verify the squash merge, and mark live plan A58-3 done.

## Blocked
- No local blocker. Ready PR and CI quick-qc pending.

## File status
Baseline: 388e45c1 origin/main, incoming task checkpoint 6fc5f2c2.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/moe-cpu-1202.md | Round checkpoints and evidence | Doing | check_handoff_first passed on 315462ac | this checkpoint |
| docs/experiments/experiment-records.md | CPU-only MoE measurements and 28 W estimate | Done | all 180 timings match raw answers; full QC 11,469/0 on final tree | a120745f |
| docs/changelog/entries/2026-12-02-moe-cpu.md | Experiment entry | Done | check_changelog passed in focused and full QC | a120745f |
| docs/CHANGELOG.md | Generated changelog | Done | check_changelog passed in focused and full QC | a120745f |
| docs/systems/agents.md | Regenerated header while the handoff exists | Done | check_systems passed on 315462ac | 315462ac |
| results/index.html | Live results index link in the main PC tree | Done | exact HTML link and remote GitHub blob verified | PC only |
| tools/codex_dispatch.py | Incoming bootstrap excluded, original preserved | Done | exact original blob and archived byte hash confirmed | dd326d15 |

## Facts found
- The private November 4 bench.py defines the 15 Thai quality questions, one language retry, 96-token cap and 2/1/0 rubric.
- The private NUC ollama_raw.py uses the first five Thai perf_turn.py questions and the saved Voice prompt.
- docs/experiments/experiment-records.md:1010 gives the 155H scaling, with the upper halves applied to this MSI 28 W estimate.
- qc/checks/check_handoff_first.py:68 enforces all template fields. tools/systems.py verify checks generated headers against the exact tree.

## Result
- Typhoon 4B / LFM2 8B / Typhoon 30B IQ2: 15-question p50 TTFT 0.31 / 2.79 / 0.32 s, decode 7.61 / 25.71 / 21.70 tok/s, answer 2.37 / 6.39 / 1.15 s; llama CPU buffers 2.55 / 4.76 / 7.80 GiB.
- Thai quality 22 / 5 / 16 out of 30, exact FAQ 5 / 3 / 4 out of 5, polite ending 15 / 4 / 14 out of 15. Typhoon 30B is 51% quicker to finish with worse Thai facts. One round is sufficient to reject both candidates; keep Typhoon 4B.
