# Provider-neutral model telemetry and read-only advisor

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: model-telemetry-1221
Lease-until: 2026-12-21 19:58 +0700
Status: doing
Waiting-for:
Updated: 2026-12-21 19:13 +0700
Branch: codex/ai-workflow-model-telemetry
Last commit: -
Plan: ai-workflow-model-telemetry

## Goal
Implement approved decisions 26–37 and 87–92: provider-neutral advisor and exact requested model/effort, elapsed run time telemetry for all providers.

## Requirements and decisions
- User 2026-12-21 approved all workflow decisions; parent task delegates resolver, telemetry writer, Claude read-only advisor. Parent owns completion/dispatch wiring, not changed here. No guessed observed model/effort or tokens.

## Doing now
Implement AgentRegistry.resolve_tier and usage writer fields, Claude advisor plan-mode command from config; use synthetic QC assertions.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f304e527

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/limitwatch/agents.py` | tier request resolution | pending | not run | uncommitted |
| `tools/limitwatch/jobs.py` | structured run usage metadata | pending | not run | uncommitted |
| `tools/ai_advisor.py` | Claude plan-only advisor | pending | not run | uncommitted |
| `qc/checks/check_ai_model_tiers.py` | provider resolution and advisor assertions | pending | not run | uncommitted |
| `qc/checks/check_run_usage.py` | measured elapsed time and unknown fields | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- tools/limitwatch/agents.py:180 delegates Codex/Gemini model IDs to wrappers without resolving them; jobs.py:224 usage rows lack metadata; ai_advisor.py:31 currently supports only Codex and Gemini.

## Done
- Task created and leased.

## Next
1. Implement, run affected checks and changed QC, add changelog, open PR auto-merge.

## Blocked
- nothing
