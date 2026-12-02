# FAQ-strict Voice system prompt for Typhoon 4B as a config switch

Owner: codex
Conversation: 01a23743-11c6-76e0-a2f3-e605259f34b4
Lease-until: 2026-12-02 23:16 +0700
Status: doing
Updated: 2026-12-02 22:31 +0700
Branch: claude/faq-strict-1202
Last commit: 72e72682
Plan: A60-FAQ-1202


## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
MoE round 2 (PR #317, docs/experiments/experiment-records.md section about why Thai Voice keeps Typhoon 4B) found a strict 'answer only from the given FAQ/event data, otherwise say ไม่ทราบ' prompt raised Typhoon 4B to 28/30 by the rules scorer and 22/28 by the Gemini blind judge. Make it a CONFIG-SWITCHABLE Voice system prompt (config/voice*.json, default = today's prompt), measure it on the full Voice question set: 30 Thai + other-language questions (reuse the 15 quality + 5 turn questions and add paraphrases and en/zh/ja ones), invented facts, ครับ/ค่ะ ending, answer time, versus today's prompt, same scoring (exact-fact rules + the Gemini blind judge from #317). Max 3 rounds. Adopt as the default ONLY if quality is equal or better everywhere (every language, no slower answers beyond noise); otherwise keep the switch off. Voice code under apps/voice/ (read apps/voice/answerer.py and the prompt builder first); Ollama via tools/ollama_serve.py. Help only if the switch is user-visible (Rule 11, 4 languages). Draft PR when done.

## Doing now
Round 3 of 3: complete the final scoped gate and record evidence on draft PR #334.
## Done
- Opened [draft PR #334](https://github.com/Mannaja78520/final_proj_mice/pull/334) for the measured switch.
- Completed the paired replay and masked grading. Removed the config comment and changelog placeholders. Compared complete parsed config and normalized answerer source against 531e1ac5 before reusing the timed evidence.
- Added the default-off config switch, five language instructions, a prompt regression check, and a changelog entry.
- Claimed as codex in conversation 01a23743-11c6-76e0-a2f3-e605259f34b4.
## Next
- Repeat quick Voice/changelog QC after the format corrections and demonstrate three mutations. Build an isolated package if the checks are green. Publish a draft and leave full QC to Claude.
## Facts found
- GitHub light QC had 454 passes and one stale generated header. Regenerated the agent subsystem file list for the tracked FAQ handoff. Restored generator-only line-ending churn in other subsystem headers.
- Draft #334 encountered one experiment-record conflict when main advanced to 9924c62b. The merge keeps the complete upstream record and appends this task?s unchanged replay section. The queued QC was withdrawn before it started and requeued against the reconciled tree.
- The first corrected-tree queue timed out after 600 seconds behind a live full QC driver. It started zero checks. The same scoped verification is queued again after confirmed progress of the live driver. No further prompt trials.
- Local evidence: [paired JSONL](../../.local/perf/faq-strict-1202/paired-1.jsonl), [grading log](../../.local/perf/faq-strict-1202/grading.log), [judge IDs](../../.local/perf/faq-strict-1202/blind-map.json), and [initial QC](../../.local/perf/faq-strict-1202/qc-format-failure.log). The numeric measurements are in the [experiment record](../../docs/experiments/experiment-records.md#2026-12-02-faq-strict-voice-switch).
- 92/92 paired requests, 90/90 masked Gemini grades. Stop prompt tuning: Japanese fell from 8/8 to 6/8 rules and 7/8 to 6/8 Gemini. Thai median rose from 1.131 s to 2.490 s and strict was slower in every language. Default remains disabled.
- Scoped QC ran 58 passing assertions and found 2 failures in 5.3 s. The new comment must be removed from strict JSON and changelog placeholders must be filled. Neither correction changes the evaluated prompt text.
- Preflight found one withheld Wi-Fi ID absent from the #317 paraphrase set. The first ten available historical paraphrases now give 30 Thai cases, plus 4 cases each in English, Chinese, Japanese, and Korean. Thai female voice selects ??? with a 96-token budget.
- Timing promotion gate per language: both scorers must match or improve, with no extra inventions or lost Thai endings, and median answer time inside the larger of 100 ms or 5% of baseline. One paired warm replay, no prompt tuning after a clear regression.
- First scoped QC launch reached the machine lock while PID 53836 held it and ran zero checks.
- PR #317 retained the scorer, judge, fixtures and rule prompts in its local evidence directory. The Thai instruction applied only to venue and event facts.

## Last commit
- 531e1ac5 (timed prompt, test, and fixed evaluation inputs)
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/faq-strict-1202.md | Lease and Round 1 plan | uncommitted | not run | uncommitted |
| apps/voice/answerer.py | Select configured instruction for generated non-verse replies | pushed | not run | 850ae788 |
| config/voice.json | Default-off switch and five localized instructions | uncommitted | not run | uncommitted |
| qc/checks/check_voice_answers.py | Exercise enabled, disabled, old config and verse paths | uncommitted | not run | uncommitted |
| docs/CHANGELOG.md | Regenerated changelog | uncommitted | not run | uncommitted |
| docs/changelog/entries/2026-12-02-voice-faq-strict.md | Record switch | uncommitted | not run | uncommitted |
| docs/system_integral.html | Plan entry | pushed | not run | 850ae788 |
| docs/system_integral_state.js | Generated plan state | pushed | not run | 850ae788 |
| docs/experiments/experiment-records.md | Paired results and 46 raw measurement rows | uncommitted | 92/92 replay and 90/90 judge outcomes | uncommitted |
| docs/systems/agents.md | Register this task in the generated agent subsystem file list | uncommitted | GitHub recheck pending | uncommitted |
## Result
- FAQ-strict remains opt-in. The paired replay failed the promotion gate.
