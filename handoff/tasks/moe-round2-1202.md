# moe-round2-1202 — Make the Thai MoE (Typhoon 2.5 30B-A3B) good enough, or keep Typhoon 4B

Owner: codex:12021146-9413

Round 2 of PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE). Same setup: Ollama via tools/ollama_serve.py with OLLAMA_LLM_LIBRARY=cpu, NUC_H mask 0x3FFF, same 15 Thai quality questions + 5 turn questions, same grade rubric.
User asks: find WHY the 30B Thai is lower (16/30 vs 22/30 for Typhoon 4B) and why it invents event facts (venue opens Saturday, cafe location, 200-baht price), fix it, and CHECK THE SCORING ITSELF. Leads in order:
1. Quantization: IQ2_XXS (2-bit) is the most likely cause. Test Q4_K_M / IQ4_XS / Q3_K_M of the same Typhoon 2.5 30B-A3B (huggingface mradermacher/typhoon2.5-qwen3-30b-a3b-i1-GGUF). Record file size and RAM for each (this PC 31.4 GiB, NUC up to 64 GiB; say what fits with Voice + face running).
2. Prompt/template: chat template and stop tokens exactly as the model card (Ollama Modelfile TEMPLATE), thinking off the right way for Qwen3 (/no_think or enable_thinking false), same system prompt AND same FAQ/event grounding the Typhoon 4B gets (compare the real prompts Voice sends: apps/voice, think_prompts.jsonl), temperature/top_p/top_k per the model card.
3. Grounding: instruct answer only from the given event data and say ไม่ทราบ (do not know) otherwise; count invented facts per answer.
Scoring check: say who/what scored 22/30 vs 16/30 (rule-based or judge; it was manual by Codex), sample size (15+5 questions is small: add paraphrases to reach >=45 answers per model if time allows), then re-score blind: (a) exact-fact rules (regex/keyword per question on the FAQ facts: facts present / forbidden invented facts), (b) a second judge = Gemini 4 Neon through agy (agy -p with tools/ai_brief.txt style, no double quote chars in the prompt, plan mode, model gemini-4-neon-high; give it question + FAQ + answer, model names hidden), report agreement (Cohen kappa or % exact) between the three scorers.
Decision rule: switch the shipped default only if the MoE is BOTH faster AND equal or better in Thai by the blind scores; then as a config switch only. Otherwise keep Typhoon 4B and say why. Table to send to the coordinator: per quant: size GiB, RAM, first token, tok/s, total p50, quality score by each scorer, invented facts, agreement.

## Doing now
Resume only the missing Q3_K_M download chunks once, with a three-minute transfer budget. Prepare the Round 2 template-only ablation while the Round 1 replay waits for BENCH_LOCK. Round 1 preparation and execution. Hypothesis: more quantization bits recover exact Thai facts. Hold PR #305 prompts, scoring, and temperature 0 fixed. Replay at most one 20-question pass per fitting precision; allow 7 minutes per model and wait up to 45 minutes for BENCH_LOCK. Preserve errors and stop the precision approach if gain is under 2%. Run the cached-answer scoring audit while weights or the lock are pending.
## Done
- Recovered PR #305 raw evidence and harness. The 15-question fixture and five Voice turns used different system prompts within each model, identical across models. Voice already forbids invented venue facts but passes at most two nearest FAQs. BENCH_LOCK was held by the Face benchmark during preflight.
- Completed blind re-score of saved PR #305 answers. Quality scores (4B/IQ2) manual 22/16 out of 30, rules 26/16 out of 30, Gemini 18/11 out of 28 (Wi-Fi excluded). Exact agreement on the common 28 answers: manual/rules 20, manual/Gemini 23, all three 18. Rules/Gemini agree on 28/38 across both sets. The first Gemini call lacked the shopping-center persona and was corrected and retained as invalid evidence.
- Q3_K_M range download reached at least 192 of 220 verified-length chunks before the 15-minute transfer cap. No quant has been loaded. Keep the chunks and verify the assembled GGUF SHA-256 before use.
## Next
- Checkpoint the precision comparison and blind baseline audit, then test card template/sampling and strict grounding if evidence and budget allow.
## Blocked
- More-precise models must fit the available physical RAM. Benchmark start waits for the shared lock.
## Facts found
- Original IQ2 tag template used `\r\r\n` at each boundary. The baseline tag and official tool-free template use one LF. The official 30B template contains no thinking mode. Blind judge logs and local score rules are in `.local/perf/moe-round2-1202/`.
- Real plan A58-4 is owned by this session.
- `apps/voice/answerer.py:390?511` builds the real Voice prompt. Prior private replay harness and raw streams live in worktree moe-cpu-1202 under `.local/perf/moe-cpu-1202/`.
## Last commit
60d23764 (blind-scoring audit)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/moe-round2-1202.md | Round 1 checkpoint | Doing | not run | this checkpoint |
## Result
