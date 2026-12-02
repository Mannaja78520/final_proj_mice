# FAQ-strict Voice system prompt for Typhoon 4B as a config switch

Owner: codex
Conversation: 01a23743-11c6-76e0-a2f3-e605259f34b4
Lease-until: 2026-12-02 22:47 +0700
Status: doing
Updated: 2026-12-02 22:02 +0700
Branch: claude/faq-strict-1202
Last commit: 850ae788
Plan: A60-FAQ-1202


## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
MoE round 2 (PR #317, docs/experiments/experiment-records.md section about why Thai Voice keeps Typhoon 4B) found a strict 'answer only from the given FAQ/event data, otherwise say ไม่ทราบ' prompt raised Typhoon 4B to 28/30 by the rules scorer and 22/28 by the Gemini blind judge. Make it a CONFIG-SWITCHABLE Voice system prompt (config/voice*.json, default = today's prompt), measure it on the full Voice question set: 30 Thai + other-language questions (reuse the 15 quality + 5 turn questions and add paraphrases and en/zh/ja ones), invented facts, ครับ/ค่ะ ending, answer time, versus today's prompt, same scoring (exact-fact rules + the Gemini blind judge from #317). Max 3 rounds. Adopt as the default ONLY if quality is equal or better everywhere (every language, no slower answers beyond noise); otherwise keep the switch off. Voice code under apps/voice/ (read apps/voice/answerer.py and the prompt builder first); Ollama via tools/ollama_serve.py. Help only if the switch is user-visible (Rule 11, 4 languages). Draft PR when done.

## Doing now
Round 2 of 3: run one paired suite of 30 Thai and 16 multilingual cases, score both arms, and run scoped QC when the lock is free.
## Done
- Added the default-off config switch, five language instructions, a prompt regression check, and a changelog entry.
- Claimed as codex in conversation 01a23743-11c6-76e0-a2f3-e605259f34b4.
## Next
- Judge the masked answers, compare each language, record the raw results, run sabotage, and open the draft PR.
- One cached Typhoon 4B tag, 92 paired primary requests plus language retries, 12 minutes total inference budget. Stop after this round if the promotion gate fails.
## Facts found
- Preflight found one withheld Wi-Fi ID absent from the #317 paraphrase set. The first ten available historical paraphrases now give 30 Thai cases, plus 4 cases each in English, Chinese, Japanese, and Korean. Thai female voice selects ??? with a 96-token budget.
- Timing promotion gate per language: both scorers must match or improve, with no extra inventions or lost Thai endings, and median answer time inside the larger of 100 ms or 5% of baseline. One paired warm replay, no prompt tuning after a clear regression.
- First scoped QC launch reached the machine lock while PID 53836 held it and ran zero checks.
- PR #317 retained the scorer, judge, fixtures and rule prompts in its local evidence directory. The Thai instruction applied only to venue and event facts.

## Last commit
- 850ae788 (initial switch, QC assertions, and changelog)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/faq-strict-1202.md | Lease and Round 1 plan | uncommitted | not run | uncommitted |
| apps/voice/answerer.py | Select configured instruction for generated non-verse replies | pushed | not run | 850ae788 |
| config/voice.json | Default-off switch and five localized instructions | uncommitted | not run | uncommitted |
| qc/checks/check_voice_answers.py | Exercise enabled, disabled, old config and verse paths | uncommitted | not run | uncommitted |
| docs/CHANGELOG.md | Regenerated changelog | pushed | not run | 850ae788 |
| docs/changelog/entries/2026-12-02-voice-faq-strict.md | Record switch | pushed | not run | 850ae788 |
| docs/system_integral.html | Plan entry | pushed | not run | 850ae788 |
| docs/system_integral_state.js | Generated plan state | pushed | not run | 850ae788 |
## Result
