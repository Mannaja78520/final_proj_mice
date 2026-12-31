# Route Gemini planning and execution to separate models

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: send-20270101002431
Lease-until: 2027-01-01 01:09 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 00:24 +0700
Branch: claude/gemini-plan-worker-routing
Last commit: -
Plan: gemini-plan-worker-routing

## Goal
Separate Gemini planning from execution in AI Watch, replay the two historical FaceReg routing incidents, and follow the change through verified PR merge.

## Requirements and decisions
- User chat 2027-01-01: Carbon only for explicit planning; Helium for routine execution, Neon for hard execution and advisors. Verify new dispatch, takeover, and wake after quota reset.
- Hard: several independently reached dispatch paths and compatibility with persisted tasks. Keep architectural task tier, ownership and hard review semantics; separate execution model/effort from task tier. Existing architect tasks must never execute on Carbon solely because of their tier.
- Preserve user authorization and app scope. Use fixtures and old events for replay, no additional paid Gemini work just to compare. Report selected model/role before and after and do not infer token savings or actual counterfactual charges.

## Plan
1. Check live lease and fetched baseline. Trace watcher's new dispatch, direct managed send, handoff, stall escalation, CI repair, wake, review, late challenge, advisor and split/planner through registry resolution and launch record. Ask an independent advisor to challenge the plan. Identify all callers that could still use Carbon in a writer. Confirm Carbon is actually chosen for explicit read-only planning and Neon for advisors.
2. Reuse the existing registry and model configuration to derive a launch model from phase. Routine writer Helium, hard and architect-tier implementation writer Neon, read-only planner Carbon, advisor/reviewer Neon. Refuse or handle explicit incompatible Carbon writer requests at the appropriate managed boundary. Keep config single source of truth. Quota forecast, usage records and run arguments must use consistent execution selection; avoid contaminating Neon evidence with legacy Carbon architect rounds. Other providers and worktree/lease semantics preserved.
3. Regression fixtures replay FaceReg hard -> architect and duplicate alert Codex architect -> Gemini after reset: old Carbon writer -> new Neon writer. Cover both old branches and fresh simple/normal dispatch, hard dispatch, explicit read-only planner, advisor, review, reset wake and already tracked tasks. Assert actual argv, model/role metadata and unchanged guards. Record before/after with no paid inference.
4. Mutation proof, changelog then changed QC, draft PR with auto-merge, independent review and full GitHub QC. Track until verified merge.

## Facts found
- 2026-12-28 01:04 +0700 FaceReg dispatch hard Gemini. At 01:12:31 AI Watch escalated hard to architect after stall. Repeated Carbon worker requests followed. Actual completed 13.28M raw Carbon round observed about +52.49 percentage points in 5h pool (account-level).
- 2026-12-29 11:18:23 +0700 duplicate alert Codex hard -> architect; Codex near limit 12:45; wake 16:12:44 Codex -> Gemini. Usage record shows architect / actual gemini-4-carbon-high. Earlier hard run had actual gemini-4-neon-high. Original logs in the main checkout _out/ai_watch/events.log and ignored usage history.
- config/ai_model_tiers.json maps architect to Carbon, hard to Neon, normal to Helium and advisor to Neon. lease_dispatch.py:_start_tracked forwards persisted task tier to tier_dispatch and tracking. Root cause is task tier reused as role for model selection, not a provider-side change.
- Native Claude telemetry work has its own branch. Do not mix it or the merged calibration #767 into this PR.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/gemini-plan-worker-routing.md | Requirements, routing plan and replay evidence | recorded | local history | uncommitted |
| config/ai_model_tiers.json | Planning versus worker policy as needed | pending | not run | uncommitted |
| tools/limitwatch/lease_dispatch.py | Managed writer and resume routes | pending | not run | uncommitted |
| tools/limitwatch/agents.py | Shared role-aware selection as needed | pending | not run | uncommitted |
| tools/limitwatch/planner.py | Explicit read-only planning as needed | pending | not run | uncommitted |
| tools/gemini_dispatch.py | Writer/planner entrypoint as needed | pending | not run | uncommitted |
| qc/checks/check_auto_dispatch.py | Regression and fixtures as needed | pending | not run | uncommitted |

## Next
1. Claim managed worktree, consult advisor and prove the failing writer routes with historical fixture inputs.
