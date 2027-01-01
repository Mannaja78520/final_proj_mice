# Any real gain counts: the 2 percent limit stays only for RL we train ourselves

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: rules
Conversation: e04f0e06
Lease-until: 2027-01-01 14:10 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 13:25 +0700
Branch: claude/no-min-gain-0101
Last commit: -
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
Baseline: 0709c6f7 (head of PR 786, this branch is stacked on it)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- apps/voice/ov_whisper.py:58 - the pass rule is part of the saved key, so each voice PC measures its speech model once more after this change.

## Done
- nothing merged yet

## Next
1. QC --changed, draft PR after PR 786 is merged, review by another vendor, auto-merge

## Blocked
- nothing
