# Codex uses less quota per task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue: auto
Tier: normal
Kind: project
Conversation: send-202612270100
Lease-until: 2026-12-27 01:45 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 01:00 +0700
Branch: claude/codex-quota-save
Last commit: -
Plan: -

## Goal
The user asked why Codex hit its limit so fast (2026-12-26). Make managed Codex jobs use less quota.

## Requirements and decisions
- 2026-12-26, project chat via the coordinator: do fixes 1 to 3 proposed in the thread, without using Codex.
  1 no frequent polling while a command runs; 2 compact the context earlier; 3 one heavy Codex job at a time.
- Choice by claude: compaction at 120000 tokens (largest context seen was 232353). A guess, not yet measured.
- Read-only reviews are not held back by the one-heavy-job rule.

## Doing now
QC, changelog, PR. Files: tools/codex_dispatch.py, tools/limitwatch/direct_gate.py, lease_dispatch.py,
config/ai_model_tiers.json, qc/checks/check_ai_dispatch.py.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- AI Watch starts Codex through tools/codex_dispatch.py for both of its start commands (config/ai_agents.json).
- Measured 2026-12-26: calls that only waited were 44 of 143 and 59 of 121 (32% and 50% of input tokens).

## Done
- Code and tests written; 2026-12-26 changed QC: every check passed except 'this branch has the plan it needs' (no other-AI plan review yet). Draft PR, not merged.

## Next
1. Plan review by another AI (required: touches config/ai_model_tiers.json): python tools/plan_gate.py review codex-quota-save
2. python qc/run_qc.py --changed --quiet, push, mark the draft PR ready, add label auto-merge.
3. After the next real Codex job, count the waiting calls and the largest context again.

## Before leaving the old computer (2026-12-26)
Not on GitHub, so copy these if they are wanted:
- The project folder E:/final_proj as a whole (uncommitted files in the main checkout and worktrees, _out, .local, local data).
- The user's .claude and .codex folders (memory and chat history).
- AI Watch is OFF. Turn it on by hand on the new computer.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - `tools/limitwatch/lease_dispatch.py:734` claims and pushes before the wrapper takes the heavy-job lock. If a direct start wins that race, the wrapper exits and AI Watch tracks a job that never started. Handle a busy slot as queueing and test that contention leaves no live lease or failure count.
  - `tools/plan_gate.py:222` tries Codex first for a Claude-authored plan when Codex is enabled. The task records a no-Codex requirement. Route this review to Gemini or a fresh Claude session.
  - `handoff/tasks/codex-quota-save.md:52` measures wait calls and peak context. Neither establishes quota savings, and QC only checks the arguments and prompt. Compare quota used for equivalent completed work and verify that compaction actually occurs.
