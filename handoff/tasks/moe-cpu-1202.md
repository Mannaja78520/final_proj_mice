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
- Finish: PR from claude/moe-cpu-1202, ready (not draft), label auto-merge. Report numbers in the task file `| handoff/tasks/moe-cpu-1202.md | Claim and preflight checkpoint | Doing | not run | this checkpoint |
## Result`.

## Doing now
Prepare task-only launcher, scorer inputs and raw logging. Try a low-priority pull of the non-reasoning LFM2-8B-A1B tag. No timed inference yet.
## Done
- Preflight: A58-3 in the live system plan; 275HX / 24 logical CPUs, 31.4 GiB RAM, 7.6-8.2 GiB available. Shared Ollama 0.34.2 on 127.0.0.1:11435; no CPU override found. Cached Thai 30B MoEs each have 17.3 GiB weights. Claude held BENCH_LOCK.
## Next
Round 1: Typhoon 2.5 4B vs LFM2-8B-A1B if the pull succeeds and RAM allows. Benchmark on the isolated loopback binding 127.0.0.2:11435.
## Last commit
505b5f15 (preflight start); preflight evidence in this checkpoint.
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/moe-cpu-1202.md | Claim and preflight checkpoint | Doing | not run | this checkpoint |
## Result
