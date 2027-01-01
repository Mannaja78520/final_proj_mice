# Choose Codex and Claude effort by execution phase

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude_agy
ETA: 2027-01-02 06:30
Left: code, QC checks, rule sentence, changelog, PR
ETA-why: 5 source files plus 2 checks; similar ai-watch tier changes took ~1.5 h
Queue-reason: waiting for provider capacity
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270102045232
Lease-until: 2027-01-02 05:37 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 04:59 +0700
Branch: claude/ai-watch-effort-by-phase
Last commit: -
Plan: A53-6

## Goal
Choose Codex and Claude effort by execution phase.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Use medium for the initial Codex/native Claude implementation attempt (retain the configured model by difficulty), high for explicit planning and for evidence-triggered escalation. Retry with high after a real blocker or failed approach warrants it, preserve upgraded effort across handoff/wake, and honor explicit overrides, provider capability and safety. Keep approved Gemini behavior unchanged, and do not raise the backup Claude AGY pool by default.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Plan
1. Fetch and reconcile the live lease and origin baseline. Trace the affected state machine and independent entry points, record concrete file ownership before editing, and get independent plan review.
2. Trace new, handoff, wake and continued launches through tier/role resolution, direct gates, configured model aliases and usage accounting. Compare identical fixtures for normal/hard/architect workers, explicit planners/advisors, escalation, quota recovery and retry without progress. Test actual argv, tracking, forecast compatibility and independent review. Check canonical rule conflict against the new explicit user policy and keep any authorized rule update narrowly scoped.
3. Prove the regression with scoped checks and mutation, update one changelog entry, run changed QC, open a draft with auto-merge and follow exact-head independent review and GitHub QC through verified merge.

## Objections
- Rule conflict: `docs/ai_rules/packs/task_work.md:27` says hard and architect work starts at high effort (user 2026-12-23), and `qc/checks/check_ai_model_tiers.py:138` asserts it for Claude. The newer user order (2027-01-01) changes that for the first managed try, so that one rule sentence is updated narrowly (task plan step 2 authorizes it) and tier config `effort` stays high: advisors, planners and escalation keep reading it.
- A `## Tried` line records the tier but not the effort. `tools/escalate.py` `better()` must guess the effort of the failed try: the only Tried line ever = first try = first-try effort. A Tried line written by a person's chat is then a guess; it only matters for `own=True` (program-picked model).
- Scope limit: a hand-run `tools/codex_dispatch.py --tier hard` keeps high. Only AI Watch / `handoff.py send` launches are managed first tries. `claude_agy` (already medium at every tier) and Gemini get no `first_try_efforts`, so nothing changes for them.
- Quota wake/hand-over without a failed try stays medium (a limit is not a failed approach); any Tried line in the task keeps high across hand-over and wake because the phase is read from the task file, not the job.

## Facts found
- Native Claude effort: `config/ai_agents.json` `claude.tier_efforts` -> `AgentRegistry.resolve_tier` -> `format_argv` `{tier_effort}` in `tier_dispatch`.
- Codex effort: `tier_dispatch` passes only `--tier`; `tools/codex_dispatch.py resolve_model_effort` picks effort from `config/ai_model_tiers.json` (hard/architect high). Explicit `--effort` wins there.
- Launch sites: `lease_dispatch._dispatch_task` (new, completion RETRY/escalate), `_start_tracked` (reassign, return, fresh_resume/wake), `handoff.py send`. Tracking: `_track` / `hand_in` `requested_effort`.
- Failed-try writers: `handoff.py fail`, `yield --failed-way`, `completion.tried` (retry without progress); all call `escalate.fail`.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/ai-watch-effort-by-phase.md | User requirements, plan and acceptance | recorded | live board | uncommitted |
| config/ai_agents.json | `first_try_efforts` for claude and codex; codex `tier_dispatch` passes `--effort`; claude `plan` `--effort high` | planned | not run | - |
| tools/limitwatch/agents.py | `launch_effort()` | planned | not run | - |
| tools/escalate.py | `ever_failed()`; `better()` compares launch effort | planned | not run | - |
| tools/limitwatch/lease_dispatch.py | launches and tracking use phase effort | planned | not run | - |
| tools/handoff.py | `send` uses phase effort | planned | not run | - |
| qc/checks/check_ai_model_tiers.py, qc/checks/check_escalate.py | phase effort cases | planned | not run | - |
| docs/ai_rules/packs/task_work.md (+ generated) | one sentence | planned | not run | - |
| docs/changelog/entries/* | one entry | planned | not run | - |

## Next
1. Claim managed worktree, collect exact evidence and fill owned source/test paths.
