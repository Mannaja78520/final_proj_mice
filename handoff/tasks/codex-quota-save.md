# Codex uses less quota per task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: repair_pr
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612261807
Lease-until: 2026-12-27 01:52 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 01:07 +0700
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
tools/limitwatch/completion.py, config/ai_model_tiers.json, qc/checks/check_ai_dispatch.py.
Handle heavy-slot contention via BUSY_CODE (75) and heavy_busy() so AI Watch defers/requeues without
counting a failure or keeping a live lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ecbd0bda (origin/main merged at e174c922)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_model_tiers.json` | Add codex session auto-compact and timeout settings | done | codex_dispatch 50/50 PASS (GIT_CEILING_DIRECTORIES) | 1f5af7d0 |
| `docs/CHANGELOG.md` | Rebuilt to include codex-quota-save and resolve merge conflict with origin/main | done | changelog 12/12 PASS | this checkpoint |
| `docs/changelog/entries/2026-12-26-codex-quota-save.md` | Add changelog entry for Codex quota savings | done | changelog 12/12 PASS | 1f5af7d0 |
| `handoff/tasks/codex-quota-save.md` | Task plan, review rounds, and file status table | done | handoff_first 167/167 PASS, plan_gate ok | this checkpoint |
| `qc/checks/check_ai_dispatch.py` | Test session args, wait note, heavy slot, BUSY_CODE, and rc=None deferral | done | codex_dispatch 50/50 PASS (GIT_CEILING_DIRECTORIES) | 1f5af7d0 |
| `tools/codex_dispatch.py` | Send session args/WAIT_NOTE and guard heavy slots with BUSY_CODE/BUSY_MSG | done | codex_dispatch 50/50 PASS (GIT_CEILING_DIRECTORIES) | 1f5af7d0 |
| `tools/limitwatch/completion.py` | Defer heavy-slot contention (rc=75 or rc=None with BUSY_MSG) without failure | done | codex_dispatch 50/50 PASS (GIT_CEILING_DIRECTORIES) | 1f5af7d0 |
| `tools/limitwatch/direct_gate.py` | Add BUSY_CODE, BUSY_MSG, one_at_a_time(), heavy_busy() | done | codex_dispatch 50/50 PASS (GIT_CEILING_DIRECTORIES) | 1f5af7d0 |
| `tools/limitwatch/lease_dispatch.py` | Gate heavy Codex capacity on active heavy jobs and heavy_busy() | done | codex_dispatch 50/50 PASS (GIT_CEILING_DIRECTORIES) | 1f5af7d0 |

## Facts found
- AI Watch starts Codex through tools/codex_dispatch.py for both of its start commands (config/ai_agents.json).
- Note: config/ai_watch.json `providers.codex.start` and `resume` still run raw `codex exec` directly (separate follow-up).
- Measured 2026-12-26: calls that only waited were 44 of 143 and 59 of 121 (32% and 50% of input tokens).

## Done
- Code and tests written; 2026-12-26 changed QC: every check passed except 'this branch has the plan it needs' (no other-AI plan review yet). Draft PR, not merged.

## Next
1. Plan review round 2 by a fresh non-Codex AI (required: touches config/ai_model_tiers.json; task forbids Codex).
2. python qc/run_qc.py --changed --quiet, push, mark the draft PR ready, add label auto-merge.
3. After the next real Codex job, verify: (a) auto-compaction actually fires near 120k tokens in the rollout/events,
   (b) waiting calls and largest context vs baseline (44/143 = 32%, 59/121 = 50%, peak 232353 tokens), and
   (c) quota % and input tokens used per equivalent completed task.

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
- Round 2, gemini: CHANGES
  - `_dispatch_task` pushes the live lease to `origin/<branch>`, then `BUSY_CODE` calls `_requeue_task` which only releases locally uncommitted; `handoff_live.resolve_copy` may flag `unsure` unless release is pushed or check is serialized before claim.
  - `handoff.py send` / watcher-reloaded jobs have `rc=None` and discarded wrapper stderr; write `BUSY_MSG` to `log.err` and check it when `rc is None`.
  - `heavy_slot` checked only `--tier` / task `Tier`, ignoring `--model` (`direct_gate.model_tier`).
  - `config/ai_watch.json` `providers.codex.start` and `resume` still invoke raw `codex exec` directly (bypassing `codex_dispatch.py`).
  - `_check_heavy_slot` missed empty-`active` `heavy_busy` test, `--model`-only test, and `rc=None` `log.err` test.
Plan decision: gemini - Addressed Round 2 code and test findings in this PR: BUSY_CODE + BUSY_MSG written to log.err and handled for both rc=75 and rc=None, model_tier fallback in heavy_slot, heavy_busy check in has_capacity, and tests covering --model-only, empty-active heavy_busy, and rc=None deferral. Corrected ## Facts found and ## Next for compaction/quota measurement. Deferred config/ai_watch.json legacy start/resume and remote lease release-push on the rare <1s race to follow-up PRs so this PR stays small and does not alter unrelated legacy watcher behavior.
