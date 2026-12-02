# FAQ-strict Voice system prompt for Typhoon 4B as a config switch

Owner: codex
Conversation: 01a23743-11c6-76e0-a2f3-e605259f34b4
Lease-until: 2026-12-02 23:16 +0700
Status: doing
Updated: 2026-12-02 22:31 +0700
Branch: claude/faq-strict-1202
Last commit: 1cec5d2d
Plan: A60-FAQ-1202


## Goal
BUDGET: one task file, max 3 rounds, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once per PR), read log tails only, short heartbeats, stop and hand back at the stop rule. Every measurement goes to docs/experiments/experiment-records.md with raw numbers + setup + date + verdict; every fix needs a QC check proven by tools/sabotage.py; changelog entry via tools/changelog.py new/build; one timing run at a time via .local/perf/BENCH_LOCK of the main repo folder.
MoE round 2 (PR #317, docs/experiments/experiment-records.md section about why Thai Voice keeps Typhoon 4B) found a strict 'answer only from the given FAQ/event data, otherwise say ไม่ทราบ' prompt raised Typhoon 4B to 28/30 by the rules scorer and 22/28 by the Gemini blind judge. Make it a CONFIG-SWITCHABLE Voice system prompt (config/voice*.json, default = today's prompt), measure it on the full Voice question set: 30 Thai + other-language questions (reuse the 15 quality + 5 turn questions and add paraphrases and en/zh/ja ones), invented facts, ครับ/ค่ะ ending, answer time, versus today's prompt, same scoring (exact-fact rules + the Gemini blind judge from #317). Max 3 rounds. Adopt as the default ONLY if quality is equal or better everywhere (every language, no slower answers beyond noise); otherwise keep the switch off. Voice code under apps/voice/ (read apps/voice/answerer.py and the prompt builder first); Ollama via tools/ollama_serve.py. Help only if the switch is user-visible (Rule 11, 4 languages). Draft PR when done.

## Doing now
Draft delivery complete. Full QC and release belong to review after this draft.

## Done
- Claimed the task with conversation 01a23743-11c6-76e0-a2f3-e605259f34b4 and pushed WIP checkpoints to `claude/faq-strict-1202`.
- Added the default-off Voice switch and proved enabled, disabled, missing-config and verse paths. Preserved all upstream experiment entries when reconciling main.
- Measured 92/92 paired replies across 46 questions and obtained 90/90 masked Gemini grades. Kept the switch off after the measured regression. Published [draft PR #334](https://github.com/Mannaja78520/final_proj_mice/pull/334).
- Local QC passed 81 assertions and caught all 3 mutations. GitHub quick QC passed 455 assertions.
- An initial isolated package attempt was cancelled during analysis after QC found a config format error. The final isolated PyInstaller build timed out after 240 s while analyzing dependencies, before producing MiceHub.exe. The package is pending for release.

## Next
- Claude runs full QC once before readying the draft. Use the release build environment to rebuild MiceHub.exe with MiceHub.spec before deployment. The opt-in default remains disabled.

## Facts found
- Strict increased median reply time in all five languages. Thai went from 1.131 s to 2.490 s. Japanese quality fell 8/8 to 6/8 by rules and 7/8 to 6/8 by Gemini. Chinese improved under both scorers.
- Timing and grading inputs stayed fixed after the replay. The compared config is equivalent after JSON parsing and the answerer source is identical after line-ending normalization.
- See [public numeric record](../../docs/experiments/experiment-records.md#2026-12-02-faq-strict-voice-switch) and local [paired JSONL](../../.local/perf/faq-strict-1202/paired-1.jsonl), [grading log](../../.local/perf/faq-strict-1202/grading.log), [blind mapping](../../.local/perf/faq-strict-1202/blind-map.json), [QC log](../../.local/perf/faq-strict-1202/qc-final.log), [sabotage log](../../.local/perf/faq-strict-1202/sabotage.log), and [packaging log](../../.local/perf/faq-strict-1202/package/build.log).

## Last commit
- 1cec5d2d for the verified input tree. The delivery checkpoint records the final evidence and plan.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/voice/answerer.py | Select configured strict instruction | pushed | 81 scoped QC, 3 mutations caught | 850ae788 |
| config/voice.json | Default-off switch and five localized instructions | pushed | strict JSON and paired replay | e0360120 |
| qc/checks/check_voice_answers.py | Enabled, disabled, missing-config and verse assertions | pushed | 81 scoped QC, 3 mutations caught | e0360120 |
| docs/CHANGELOG.md | Generated changelog | pushed | changelog and GitHub QC passed | 72e72682 |
| docs/changelog/entries/2026-12-02-voice-faq-strict.md | Switch and comparison entry | pushed | changelog and GitHub QC passed | e0360120 |
| docs/systems/agents.md | Generated file list includes the task | pushed | GitHub QC passed | 1cec5d2d |
| docs/experiments/experiment-records.md | 46 raw pairs and verification | uncommitted | 92/92 replies and 90/90 grades | uncommitted |
| docs/system_integral.html | Plan status for A60-FAQ-1202 | uncommitted | updated with plan.py | uncommitted |
| docs/system_integral_state.js | Generated plan state | uncommitted | generated with plan.py | uncommitted |
| handoff/tasks/faq-strict-1202.md | Delivery and evidence pointers | uncommitted | reviewed | uncommitted |

## Result
[Draft PR #334](https://github.com/Mannaja78520/final_proj_mice/pull/334) contains the verified opt-in switch. The default stays off.
