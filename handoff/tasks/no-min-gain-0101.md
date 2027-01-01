# Any real gain counts: the 2 percent limit stays only for RL we train ourselves

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: rules
Conversation: e04f0e06
Lease-until: 2027-01-01 14:18 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 13:33 +0700
Branch: claude/no-min-gain-0101
Last commit: f29be7a5
Plan: -

## Goal
Remove the minimum-gain limit (2%) everywhere; keep it only for RL training that we run ourselves.

## Requirements and decisions
- 2027-01-01, user in chat: "เอาออกๆ ให้ใส่เฉพาะเรื่อง RL ที่เราต้องเทรนเอง". Any real gain, even 1%, is taken when quality is not worse. Real = it shows again in repeated, alternated runs.
- Recorded results in docs/experiments and old change-log entries stay as they are.

## Doing now
Plan: reword the rule in docs/ai_rules/start_here.md, docs/ai_rules/packs/task_work.md, docs/ai_rules/packs/rl_experiments.md, HANDOFF.md, handoff/memory/token-saving-rules.md, handoff/tasks/triage-router-1210.md and handoff/tasks/camera-speed.md; build CLAUDE.md, AGENTS.md, GEMINI.md, AI_RULES.md; drop the setting from config/ai_jobs.json, config/llm_runtime_choice.json, config/llm_nvidia_runtimes.json and from apps/voice/ov_whisper.py, tools/stt_ov_bench.py, tools/ollama_backend.py, tools/llm_runtime_choice.py, tools/llm_nvidia_bench.py, tools/ai_latency.py. The pickers then ask only: faster, and quality not worse. Checks: qc/checks/check_llm_nvidia_bench.py and qc/checks/check_llm_runtime_choice.py get a 1% case that must win and an equal-speed case that must not.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c4f1c2c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | 65423d10 |
| `AGENTS.md` | - | modified | not run | f29be7a5 |
| `AI_RULES.md` | - | modified | not run | f29be7a5 |
| `CLAUDE.md` | - | modified | not run | f29be7a5 |
| `GEMINI.md` | - | modified | not run | f29be7a5 |
| `HANDOFF.md` | - | modified | not run | f29be7a5 |
| `apps/voice/ov_whisper.py` | - | modified | not run | f29be7a5 |
| `config/ai_jobs.json` | - | modified | not run | f29be7a5 |
| `config/llm_nvidia_runtimes.json` | - | modified | not run | f29be7a5 |
| `config/llm_runtime_choice.json` | - | modified | not run | f29be7a5 |
| `config/shared_rules.json` | - | modified | not run | 65423d10 |
| `docs/CHANGELOG.md` | - | modified | not run | f29be7a5 |
| `docs/ai_rules/lean_code.md` | - | added | not run | a552a050 |
| `docs/ai_rules/manifest.json` | - | modified | not run | 65423d10 |
| `docs/ai_rules/packs/rl_experiments.md` | - | modified | not run | f29be7a5 |
| `docs/ai_rules/packs/task_work.md` | - | added | not run | f29be7a5 |
| `docs/ai_rules/start_here.md` | - | modified | not run | f29be7a5 |
| `docs/ai_rules/subsystem_and_reading.md` | - | modified | not run | 65423d10 |
| `docs/ai_rules/vendor/agents.md` | - | modified | not run | 65423d10 |
| `docs/ai_rules/vendor/claude.md` | - | modified | not run | 65423d10 |
| `docs/ai_rules/vendor/gemini.md` | - | modified | not run | 65423d10 |
| `docs/ai_rules/workflow_plan_qc.md` | - | modified | not run | a552a050 |
| `docs/changelog/entries/2027-01-01-no-min-gain-0101.md` | - | added | not run | f29be7a5 |
| `docs/changelog/entries/2027-01-01-rules-slim-0101.md` | - | added | not run | a552a050 |
| `docs/experiments/experiment-records.md` | - | modified | not run | 842f4d0c |
| `docs/systems/agents.md` | - | modified | not run | 6c06e5fb |
| `docs/systems/hub-always-on.md` | - | modified | not run | 65423d10 |
| `handoff/memory/token-saving-rules.md` | - | modified | not run | f29be7a5 |
| `handoff/tasks/camera-speed.md` | - | modified | not run | f29be7a5 |
| `handoff/tasks/rules-slim-0101.md` | - | added | not run | 9c9ea658 |
| `handoff/tasks/triage-router-1210.md` | - | modified | not run | f29be7a5 |
| `qc/checks/check_llm_nvidia_bench.py` | - | modified | not run | f29be7a5 |
| `qc/checks/check_llm_runtime_choice.py` | - | modified | not run | f29be7a5 |
| `qc/checks/check_memory.py` | - | modified | not run | a552a050 |
| `qc/checks/check_onefile.py` | - | modified | not run | 65423d10 |
| `qc/checks/check_plan_updates.py` | - | modified | not run | 2bd450cb |
| `qc/checks/check_read_rules.py` | - | modified | not run | 2bd450cb |
| `qc/checks/check_split_app.py` | - | modified | not run | 65423d10 |
| `qc/checks/check_start_note.py` | - | modified | not run | 65423d10 |
| `tools/ai_latency.py` | - | modified | not run | f29be7a5 |
| `tools/gemini_guard.py` | - | modified | not run | a552a050 |
| `tools/llm_nvidia_bench.py` | - | modified | not run | f29be7a5 |
| `tools/llm_runtime_choice.py` | - | modified | not run | f29be7a5 |
| `tools/ollama_backend.py` | - | modified | not run | f29be7a5 |
| `tools/shared_rules/checked.txt` | - | modified | not run | f29be7a5 |
| `tools/split_app.py` | - | modified | not run | 65423d10 |
| `tools/start_note.py` | - | modified | not run | a552a050 |
| `tools/stt_ov_bench.py` | - | modified | not run | f29be7a5 |

## Facts found
- apps/voice/ov_whisper.py:58 - the pass rule is part of the saved key, so each voice PC measures its speech model once more after this change.

## Done
- PR 786 merged 2027-01-01 13:37; origin/main merged into this branch.
- Review by Gemini 2027-01-01 13:37: two findings, both fixed: one timed answer could pick the GPU on noise (tools/ollama_backend.py and tools/ollama_serve.py now time two alternated rounds and the GPU must win both), and a sentence in HANDOFF.md pointed at the wrong thing.

## Next
1. QC --changed, draft PR after PR 786 is merged, review by another vendor, auto-merge

## Blocked
- nothing
