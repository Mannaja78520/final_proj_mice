# moe-round2-1202 — Make the Thai MoE (Typhoon 2.5 30B-A3B) good enough, or keep Typhoon 4B

Owner:
Branch: claude/moe-round2-1202
Plan: A58-4
Last commit: c2e0d84d
Updated: 2026-12-02 17:25 +0700
Status: doing
Lease-until:
Conversation: 01a23625-faf1-7d63-9c93-3e232a2111bc

Round 2 of PR #305 (docs/experiments/experiment-records.md section 2026-12-02 CPU-only MoE). Same setup: Ollama via tools/ollama_serve.py with OLLAMA_LLM_LIBRARY=cpu, NUC_H mask 0x3FFF, same 15 Thai quality questions + 5 turn questions, same grade rubric.
User asks: find WHY the 30B Thai is lower (16/30 vs 22/30 for Typhoon 4B) and why it invents event facts (venue opens Saturday, cafe location, 200-baht price), fix it, and CHECK THE SCORING ITSELF. Leads in order:
1. Quantization: IQ2_XXS (2-bit) is the most likely cause. Test Q4_K_M / IQ4_XS / Q3_K_M of the same Typhoon 2.5 30B-A3B (huggingface mradermacher/typhoon2.5-qwen3-30b-a3b-i1-GGUF). Record file size and RAM for each (this PC 31.4 GiB, NUC up to 64 GiB; say what fits with Voice + face running).
2. Prompt/template: chat template and stop tokens exactly as the model card (Ollama Modelfile TEMPLATE), thinking off the right way for Qwen3 (/no_think or enable_thinking false), same system prompt AND same FAQ/event grounding the Typhoon 4B gets (compare the real prompts Voice sends: apps/voice, think_prompts.jsonl), temperature/top_p/top_k per the model card.
3. Grounding: instruct answer only from the given event data and say ไม่ทราบ (do not know) otherwise; count invented facts per answer.
Scoring check: say who/what scored 22/30 vs 16/30 (rule-based or judge; it was manual by Codex), sample size (15+5 questions is small: add paraphrases to reach >=45 answers per model if time allows), then re-score blind: (a) exact-fact rules (regex/keyword per question on the FAQ facts: facts present / forbidden invented facts), (b) a second judge = Gemini 4 Neon through agy (agy -p with tools/ai_brief.txt style, no double quote chars in the prompt, plan mode, model gemini-4-neon-high; give it question + FAQ + answer, model names hidden), report agreement (Cohen kappa or % exact) between the three scorers.
Decision rule: switch the shipped default only if the MoE is BOTH faster AND equal or better in Thai by the blind scores; then as a config switch only. Otherwise keep Typhoon 4B and say why. Table to send to the coordinator: per quant: size GiB, RAM, first token, tok/s, total p50, quality score by each scorer, invented facts, agreement.

## Doing now
Benchmark and report complete. Draft PR #317 is waiting for the shared full QC slot.
## Done
- Recovered PR #305 raw evidence and harness. The 15-question fixture and five Voice turns used different system prompts within each model, identical across models. Voice already forbids invented venue facts but passes at most two nearest FAQs. BENCH_LOCK was held by the Face benchmark during preflight.
- Completed blind re-score of saved PR #305 answers. Quality scores (4B/IQ2) manual 22/16 out of 30, rules 26/16 out of 30, Gemini 18/11 out of 28 (Wi-Fi excluded). Exact agreement on the common 28 answers: manual/rules 20, manual/Gemini 23, all three 18. Rules/Gemini agree on 28/38 across both sets. The first Gemini call lacked the shopping-center persona and was corrected and retained as invalid evidence.
- Q3_K_M recovered from the range-download timeout. All 220 chunks assembled and verified against the pinned SHA-256.
- Round 1 lock acquired and released. Original fixture replay completed 20/20 per model. Quality rules 26/30 for 4B and 16/30 for IQ2, 2 vs 4 inventions. Total p50 0.913 vs 0.780 s. CPU buffers 2.55 vs 7.80 GiB, available before loads 13.25 and 14.55 GiB. See `round1.jsonl` and `round1-ollama.log` in the private evidence directory.
- Round 2 lock released. Official LF framing alone produced identical answers and prompt token counts on 20/20 IQ2 prompts. Sampling changed IQ2 from 16/30 to 12/30 with 4 inventions in both; the cap went from 1 to 0. Under the same sampling 4B scored 27/30 with 1 invention and IQ2 finished at 0.849 s versus 0.886 s for 4B.
- Q3 import initially failed because Ollama's show API returned Jinja for an existing GGUF. The actual model manifest stores a Go template. Reusing that blob with the original SHA-verified GGUF imported successfully. No Q3 inference has run yet.
- Recovered the original PR #305 runner from the prior Codex tool history after its worktree was removed. Both system prompt hashes and 12 saved question texts matched. Under BENCH_LOCK, completed the 33 remaining 4B cases. IQ2 was refused before load at 9,046,315,008 available bytes. Earlier Q3 was refused at 9,695,944,704 bytes. No more inference rounds.
- Finished Round 3 rules and blind Gemini scoring on 4B only. 28/30 rules and 22/28 Gemini on the originals, one invention each. Rules and Gemini agree on 33/44 exact grades. Keep 4B. Added 145 per-answer measurement rows to the experiment record.
- Verified all 145 published timing rows against the saved streams and all 20 LF framing answers against the old template. Systems verification, changelog and GitHub quick-qc passed. Added a verified pinned report link to the PC Results index.
- Full QC queue timed out after 1,500 seconds with zero checks started. The other install gate still held the machine lock (PID 60544).
## Next
- When the shared QC slot opens, run full QC under BENCH_LOCK on the current PR #317 tree. If green, mark ready, add auto-merge, and verify the merge. No further model trials.
## Blocked
- Higher-precision inference and paired Round 3 were blocked by the measured RAM guard. Another session still holds the shared QC driver. No Voice fix or config switch qualified.
## Facts found
- Original IQ2 tag template used `\r\r\n` at each boundary. The baseline tag and official tool-free template use one LF. The official 30B template contains no thinking mode. Blind judge logs and local score rules are in `.local/perf/moe-round2-1202/`.
- Real plan A58-4 is owned by the current Codex thread. Voice builds the prompt in apps/voice/answerer.py.
- Private evidence root .local/perf/moe-round2-1202 contains round1.jsonl, round2-template.jsonl, round2.jsonl, round3.jsonl, round3-resume.jsonl and parallel *-ollama.log server logs. Memory refusals are in round3-precision.jsonl and round3-resume.jsonl. Q3 import evidence is in import-Q3_K_M.log and Modelfile-Q3_K_M.
- Scoring evidence is in score.py, agreement.py, corrected-blind-map.json, sampling-blind-map.json, grounding-blind-map.json and their corresponding *-gemini-*.out files. Raw prompts and answers remain local.
## Last commit
c2e0d84d (handoff metadata and green CI quick QC on draft PR #317)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/moe-round2-1202.md | Record outcome and blocked full QC | Waiting for QC | required fields verified | this checkpoint |
| docs/experiments/experiment-records.md | Round 1?3 results, raw counters and gate status | Waiting for QC | 145 rows verified, full QC not run | this checkpoint |
| docs/CHANGELOG.md | Generated report entry | Ready for QC | changelog check passed, full QC pending | this checkpoint |
| docs/changelog/entries/2026-12-02-thai-voice-moe-followup.md | Report entry | Ready for QC | changelog check passed, full QC pending | this checkpoint |
| docs/systems/agents.md | Regenerate handoff inventory | Ready for QC | systems verify passed | this checkpoint |
| results/index.html | Pin the new Thai Voice report in the main PC tree | Done | HTML target and GitHub SHA verified | PC only |
| tools/codex_dispatch.py | Preserve incoming untracked version in private evidence | Done | archive hash f49b7a0f verified, upstream version merged | local archive |
## Result
Keep Typhoon 2.5 4B. The 30B IQ2 MoE was faster on the original set and weaker in Thai across all three historical scorers. The higher-precision and paired grounding tests could not run at the measured headroom.
