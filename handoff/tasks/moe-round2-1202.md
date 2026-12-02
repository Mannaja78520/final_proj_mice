# moe-round2-1202 — Make the Thai MoE (Typhoon 2.5 30B-A3B) good enough, or keep Typhoon 4B

Owner: codex (gpt-6.2-sol medium). Coordinator: Claude. Read CLAUDE.md, HANDOFF.md, tools/ai_brief.txt first. Update this file (## Doing now / Done / Next / Last commit / File status) and push a WIP commit around every step. Standing user approvals: run anything, build, QC, install into separate venvs (heavy files on D:), delete only your own temp files, merge via PR with label auto-merge after full QC is green. NEVER run two timing benchmarks at once: before any timed run wait until E:/final_proj/mice/mice_system/.local/perf/BENCH_LOCK does not exist, create it (name+time), delete it after (also on failure); downloads/installs may run any time. Low priority (BelowNormal) for heavy jobs. Do not touch friend repos or the shipped defaults unless the task says so. Records: docs/experiments/experiment-records.md; changelog: python tools/changelog.py new <slug> "<title>" --kind new --area <area> then build; Help parity rule (CLAUDE.md Rule 11) if user-visible. Max 3 rounds, stop if gain < 2%. Report numbers in ## Result.

Round 2 of PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE). Same setup: Ollama via tools/ollama_serve.py with OLLAMA_LLM_LIBRARY=cpu, NUC_H mask 0x3FFF, same 15 Thai quality questions + 5 turn questions, same grade rubric.
User asks: find WHY the 30B Thai is lower (16/30 vs 22/30 for Typhoon 4B) and why it invents event facts (venue opens Saturday, cafe location, 200-baht price), fix it, and CHECK THE SCORING ITSELF. Leads in order:
1. Quantization: IQ2_XXS (2-bit) is the most likely cause. Test Q4_K_M / IQ4_XS / Q3_K_M of the same Typhoon 2.5 30B-A3B (huggingface mradermacher/typhoon2.5-qwen3-30b-a3b-i1-GGUF). Record file size and RAM for each (this PC 31.4 GiB, NUC up to 64 GiB; say what fits with Voice + face running).
2. Prompt/template: chat template and stop tokens exactly as the model card (Ollama Modelfile TEMPLATE), thinking off the right way for Qwen3 (/no_think or enable_thinking false), same system prompt AND same FAQ/event grounding the Typhoon 4B gets (compare the real prompts Voice sends: apps/voice, think_prompts.jsonl), temperature/top_p/top_k per the model card.
3. Grounding: instruct answer only from the given event data and say ไม่ทราบ (do not know) otherwise; count invented facts per answer.
Scoring check: say who/what scored 22/30 vs 16/30 (rule-based or judge; it was manual by Codex), sample size (15+5 questions is small: add paraphrases to reach >=45 answers per model if time allows), then re-score blind: (a) exact-fact rules (regex/keyword per question on the FAQ facts: facts present / forbidden invented facts), (b) a second judge = Gemini 4 Neon through agy (agy -p with tools/ai_brief.txt style, no double quote chars in the prompt, plan mode, model gemini-4-neon-high; give it question + FAQ + answer, model names hidden), report agreement (Cohen kappa or % exact) between the three scorers.
Decision rule: switch the shipped default only if the MoE is BOTH faster AND equal or better in Thai by the blind scores; then as a config switch only. Otherwise keep Typhoon 4B and say why. Table to send to the coordinator: per quant: size GiB, RAM, first token, tok/s, total p50, quality score by each scorer, invented facts, agreement.

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
