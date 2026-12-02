# FAQ-strict Voice system prompt for Typhoon 4B as a config switch

Owner: codex
Conversation: 01a23743-11c6-76e0-a2f3-e605259f34b4
Lease-until: 2026-12-02 22:44 +0700
Status: doing
Updated: 2026-12-02 21:59 +0700
Branch: claude/faq-strict-1202
Last commit: a2f3808d
Plan: A60-FAQ-1202


## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
MoE round 2 (PR #317, docs/experiments/experiment-records.md section about why Thai Voice keeps Typhoon 4B) found a strict 'answer only from the given FAQ/event data, otherwise say ไม่ทราบ' prompt raised Typhoon 4B to 28/30 by the rules scorer and 22/28 by the Gemini blind judge. Make it a CONFIG-SWITCHABLE Voice system prompt (config/voice*.json, default = today's prompt), measure it on the full Voice question set: 30 Thai + other-language questions (reuse the 15 quality + 5 turn questions and add paraphrases and en/zh/ja ones), invented facts, ครับ/ค่ะ ending, answer time, versus today's prompt, same scoring (exact-fact rules + the Gemini blind judge from #317). Max 3 rounds. Adopt as the default ONLY if quality is equal or better everywhere (every language, no slower answers beyond noise); otherwise keep the switch off. Voice code under apps/voice/ (read apps/voice/answerer.py and the prompt builder first); Ollama via tools/ollama_serve.py. Help only if the switch is user-visible (Rule 11, 4 languages). Draft PR when done.

## Doing now
Round 1 of 3: add the default-off prompt and a behavior check. Prepare one paired suite of 30 Thai and 12 multilingual cases.
## Done
- Claimed as codex in conversation 01a23743-11c6-76e0-a2f3-e605259f34b4.
## Next
- Run matched Typhoon 4B prompts with one cached model and fixed inputs. Budget 84 timed requests and 12 minutes; stop on a quality regression or if the matched evidence cannot be completed.
## Facts found
- PR #317 retained the scorer, judge, fixtures and rule prompts in its local evidence directory. The Thai instruction applied only to venue and event facts.

## Last commit
- a2f3808d (lease claim)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/faq-strict-1202.md | Lease and Round 1 plan | uncommitted | not run | uncommitted |
## Result
