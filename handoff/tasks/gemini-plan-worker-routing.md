# Route Gemini planning and execution to separate models

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 03:45
Left: changed QC, push, draft PR with auto-merge
ETA-why: changed QC took ~530s last run
Queue-reason: repair_pr
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270101024522
Lease-until: 2027-01-01 03:35 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 02:50 +0700
Branch: claude/gemini-plan-worker-routing
Last commit: 6915f236
Plan: gemini-plan-worker-routing

## Goal
Separate Gemini planning from execution in AI Watch, replay the two historical FaceReg routing incidents, and follow the change through verified PR merge.

## Requirements and decisions
- 2027-01-01 task scope and plan review: only explicit read-only split/--plan selects Carbon. Role: planner uses the ordinary managed writer (Neon if architect) since it can edit files. No automatic change to a tracked writer or grant of read-only status based on a role name.
- User chat 2027-01-01: Carbon only for explicit planning; Helium for routine execution, Neon for hard execution and advisors. Verify new dispatch, takeover, and wake after quota reset.
- Hard: several independently reached dispatch paths and compatibility with persisted tasks. Keep architectural task tier, ownership and hard review semantics; separate execution model/effort from task tier. Existing architect tasks must never execute on Carbon solely because of their tier.
- Preserve user authorization and app scope. Use fixtures and old events for replay, no additional paid Gemini work just to compare. Report selected model/role before and after and do not infer token savings or actual counterfactual charges.

## Plan
1. Check live lease and fetched baseline. Trace watcher's new dispatch, direct managed send, handoff, stall escalation, CI repair, wake, review, late challenge, advisor and split/planner through registry resolution and launch record. Ask an independent advisor to challenge the plan. Identify all callers that could still use Carbon in a writer. Confirm Carbon is actually chosen for explicit read-only planning and Neon for advisors.
2. Reuse the existing registry and model configuration to derive a launch model from phase. Routine writer Helium, hard and architect-tier implementation writer Neon, read-only planner Carbon, advisor/reviewer Neon. Refuse or handle explicit incompatible Carbon writer requests at the appropriate managed boundary. Keep config single source of truth. Quota forecast, usage records and run arguments must use consistent execution selection; avoid contaminating Neon evidence with legacy Carbon architect rounds. Other providers and worktree/lease semantics preserved.
3. Regression fixtures replay FaceReg hard -> architect and duplicate alert Codex architect -> Gemini after reset: old Carbon writer -> new Neon writer. Cover both old branches and fresh simple/normal dispatch, hard dispatch, explicit read-only planner, advisor, review, reset wake and already tracked tasks. Assert actual argv, model/role metadata and unchanged guards. Record before/after with no paid inference.
4. Mutation proof, changelog then changed QC, draft PR with auto-merge, independent review and full GitHub QC. Track until verified merge.

## Doing now
- qc/checks/check_models_list.py - assert configured_models includes planner. No model list calls.
2027-01-01 codex:send-20270101002431, 46d970ee, same branch as origin, clean at start. One coupled fix since registry, wrapper and quota must agree on every launch. No new worker, no changes to other providers, retry order, leases or calibration. Existing task authorization settles model, effort and draft review. Unknown merge time.
- config/ai_model_tiers.json - Move Carbon to planner, architect worker Neon
- config/ai_agents.json - Explicit --plan in Gemini split only
- tools/ai_advisor.py - Read-only plan selection distinct from raw review
- tools/check_models.py - Preserve planner model discovery
- tools/gemini_dispatch.py - Refuse explicit planner model before lease
- tools/limitwatch/lease_dispatch.py - Forecast by shared worker model
- tools/limitwatch/token_budget.py - Exclude incompatible historical rows when pooling
- qc/checks/check_ai_model_tiers.py - Test plan, review, advisor, writer argv and guard
- qc/checks/check_ai_completion.py - Replay stalled and waiting tasks plus takeover
- qc/checks/check_quota_share.py - Mixed model forecast fixtures
- docs/changelog/entries/2027-01-01-gemini-plan-worker-routing.md - Routing fix entry
- docs/CHANGELOG.md - Build changelog

- docs/PLAN.html and docs/plan_state.js via plan.py. promt.md is local Claude hook output only, exclude it.
- Keep existing tier field and requested/actual model metadata, planner role explicit in argv. Verify final agy command under mock, plus jobs after real completion transitions with fake processes. Use matching actual model or requested when absent, hard and architect pool only when both resolve alike. Keep unknown legacy architect rows out. Check disabled, paused, other providers via existing QC.
- Run scoped regressions, sabotage, changed QC, GitHub draft review and CI. Skills: mice-debugging, mice-contract-check, mice-verification, codebase-design, grill-me/grilling, plain-speak, caveman, token-thrift.

## Facts found
- 03:5x +0700 claude: PR #784 head 6915f236 Full QC GREEN (run 53027811683). quick-qc RED only at step "PR states what was not run": body had a bulleted "## Not run" list, tools/pr_body.py needs a `Not run:` line. Body fixed, local pr_body.gap returns ''. ci.yml reads the event payload, so a rerun keeps the old body; this handoff commit triggers a fresh run.
- 03:20 +0700 claude: committed check_worked stub fix (plan=False), merged origin/main 89dacfd7 clean. check_worked 92/0 in 272.9s. Changed QC 2030 passed 1 failed in 320.3s: only check_escalate (2 open failed tries). Codex advisor hit usage limit (reset 04:31). Gemini advisor APPROVE: stub is the only build_cmd stub, --plan skips with_failed (verified ai_advisor.py:179-184). check_escalate then 77/0 in 31.7s. No code changed after changed QC.
- 00:54 +0700 merged origin/main 8faea513 at 9ee1a5f2, only conflict was generated CHANGELOG, rebuilt, both entries present, plan_gate and changelog OK. Repeated sabotage proof 2/2 caught by correct assertions without crash. Green after restore.

- 00:52 +0700 quota_share 100/100 green in 3.4s, exit 0. ai_model_tiers 2/2 mutations caught and restored green (architect writer argv/tracking, raw planning argv). Missing flag also touched mock task, set its return to None for clean negative proof. Recheck before changed QC.

- 00:50 +0700 checkpoint 3818a6c7. Focused QC exit 1: 207 passed, quota fixture shadowed usage() with WindowsPath. Completion replay passed (check_ai_completion 229.8s), plan/review/worker argv and discovery passed. Second run unchanged after edit guard caught parse_token_usage, 12 passed, same error. Claude confirmed rename only 4 exact identifiers, now sample_usage. Automatic escalation to architect, draft review remains mandatory.

- 00:42 +0700 plan review 2 approved, plan checkpoint b251f86b, merged origin/main e1678734. Implementation and replay tests compile, git diff --check, plan_gate.py and changelog check green after correcting invalid area AI Watch to ai-watch. No app build needed. Focused QC next.

- 2027-01-01 reproduced before edits at 46d970ee: Gemini registry + wrapper simple Helium low, normal Helium medium, hard Neon high, architect Carbon high. Planner raw argv resolved Neon high. Main events.log lines 11672-73 and 12238/12370 match prior observations, token_usage.jsonl confirms actual Carbon architect on both, hard Neon control. No paid replay.
- Claude advisor via ai_advisor.py --provider claude (actual model unreported) confirmed separate planner block, explicit --plan, wrapper guard, check_models discovery and pooling. Keep existing escalation policy because changing provider selection would change the requested replay. escalate.better already compares model/effort. Calibration remains provider-wide. handoff.py:869-904 and lease_dispatch.py:737-818 share config, completion.py:1110 uses _dispatch_task. Both --raw and agy plan mode are also used for review.

- 2026-12-28 01:04 +0700 FaceReg dispatch hard Gemini. At 01:12:31 AI Watch escalated hard to architect after stall. Repeated Carbon worker requests followed. Actual completed 13.28M raw Carbon round observed about +52.49 percentage points in 5h pool (account-level).
- 2026-12-29 11:18:23 +0700 duplicate alert Codex hard -> architect; Codex near limit 12:45; wake 16:12:44 Codex -> Gemini. Usage record shows architect / actual gemini-4-carbon-high. Earlier hard run had actual gemini-4-neon-high. Original logs in the main checkout _out/ai_watch/events.log and ignored usage history.
- config/ai_model_tiers.json maps architect to Carbon, hard to Neon, normal to Helium and advisor to Neon. lease_dispatch.py:_start_tracked forwards persisted task tier to tier_dispatch and tracking. Root cause is task tier reused as role for model selection, not a provider-side change.
- Native Claude telemetry work has its own branch. Do not mix it or the merged calibration #767 into this PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 89dacfd7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | Explicit --plan in Gemini split only | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `config/ai_model_tiers.json` | Move Carbon to planner, architect worker Neon | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `docs/CHANGELOG.md` | Generated log | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `docs/PLAN.html` | Plan row | modified | focused checks + 2/2 mutations, changed QC pending | ab345daf |
| `docs/changelog/entries/2027-01-01-gemini-plan-worker-routing.md` | Routing fix entry | added | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `docs/plan_state.js` | Generated plan | modified | focused checks + 2/2 mutations, changed QC pending | ab345daf |
| `promt.md` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_completion.py` | Historical replay | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `qc/checks/check_ai_model_tiers.py` | Actual argv and refusal | modified | focused checks + 2/2 mutations, changed QC pending | e1df814f |
| `qc/checks/check_models_list.py` | Planner discovery | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `qc/checks/check_quota_share.py` | Mixed history | modified | focused checks + 2/2 mutations, changed QC pending | e1df814f |
| `qc/checks/check_worked.py` | - | modified | not run | 2d1f236a |
| `tools/ai_advisor.py` | Read-only plan selection distinct from raw review | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `tools/check_models.py` | Preserve planner model discovery | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `tools/gemini_dispatch.py` | Refuse explicit planner model before lease | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `tools/limitwatch/lease_dispatch.py` | Forecast by shared worker model | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |
| `tools/limitwatch/token_budget.py` | Exclude incompatible historical rows when pooling | modified | focused checks + 2/2 mutations, changed QC pending | 3818a6c7 |

## Next
PR #784 open as draft with label auto-merge (head ab345daf). AI Watch: independent review by another AI, then mark ready; track quick-qc/full-qc to squash merge and verify delivery.

## Plan review
- Round 1, gemini: CHANGES
  - `tools/limitwatch/token_budget.py:68-83` + `config/ai_agents.json:253-258` + `tools/limitwatch/jobs.py:267-271,302`: Claude `resolve_tier` returns alias `"opus"`/`"sonnet"` while `jobs.py` logs full `actual_model` IDs (e.g. `claude-opus-...`), so exact matching `actual_model` against the resolved tier model drops every reported Claude row and breaks Claude's forecast; also treat literal `"unreported"` (truthy) as absent and keep model-less non-architect rows working (`qc/checks/check_quota_share.py:387-395`).
  - `tools/gemini_dispatch.py:242-258` + `tools/check_models.py:135-144`: refusing only raw config `planner.model` before `enter()` misses per-PC upgraded Carbon IDs written to `_out/ai_watch/model_choice.json` by `check_models.py --update`; check both raw and `model_choice.apply`-mapped planner IDs for non-`--read-only` launches (and guard agents without a `planner` block like `claude_agy`).
  - `tools/ai_advisor.py:137-149,169`: `main()` skips `_open_task`/`write_answered` only when `a.raw` is set; an explicit `ai_advisor.py --provider gemini --plan` call without `--raw` would run Carbon and still record a `Stronger` advisor line clearing another vendor's open failed tries—gate `_open_task`/`with_tried` on `a.raw or a.plan`.
  - `qc/checks/check_models_list.py:60`: the plan edits `tools/check_models.py` (`configured_models`) to keep discovering `planner`, but omits `check_models_list.py` (which currently passes `tiers={}`) and names no `configured_models` test in the 3 planned QC files.
  - `config/ai_roles.json:4-7` + `tools/limitwatch/lease_dispatch.py:694`: `Role: planner` maps to `tier: architect` and dispatches as a writer (`tier_dispatch`), so it will now run on Neon rather than Carbon; record explicitly in `## Requirements and decisions
- 2027-01-01 task scope and plan review: only explicit read-only split/--plan selects Carbon. Role: planner uses the ordinary managed writer (Neon if architect) since it can edit files. No automatic change to a tracked writer or grant of read-only status based on a role name.` that `Role: planner` stays Neon (or handle it if read-only Carbon was intended).
  - Reply codex: accepted. Restrict forecast pooling to matching hard/architect for Gemini with configured planner, leave all other providers and routine tiers unchanged. Reject mismatched known models and unknown architect data, allow missing hard data labels from old logs, unreported means absent. Check original and per-PC planner IDs before claiming a direct lease. No --plan calls count as advisor answers, even without --raw. Added discovery test and recorded Role: planner as writer.
- Round 2, gemini: APPROVE
  - All five Round 1 findings are addressed in the updated plan and verified against the code:
  - `tools/limitwatch/token_budget.py` + `tools/limitwatch/lease_dispatch.py` restrict pooling to Gemini `hard`/`architect` with configured `planner`, leaving Claude aliases, other providers, and routine tiers untouched while treating `"unreported"` as absent and excluding legacy Carbon/unknown `architect` rows.
  - `tools/gemini_dispatch.py` refuses both raw and `model_choice`-mapped planner IDs for non-`--read-only` runs before `enter()` claims a lease.
  - `tools/ai_advisor.py` keeps `--plan` read-only and excluded from `_open_task`/`write_answered`, while `review`, `late_challenge`, `plan_gate`, and `web_look` stay on Neon (`--raw` without `--plan`).
  - `tools/check_models.py` and `qc/checks/check_models_list.py` preserve and test `planner` discovery, and `Role: planner` is recorded as an ordinary managed writer.
  - No remaining >80% defects, missed callers, or data-loss risks found.

## Tried
- Tried 2027-01-01 00:47:26 codex (hard): Focused QC with disk-based mixed Gemini forecast fixture - failed: 207 passed, 1 crashed in 284.7s. check_quota_share local Path usage shadows fixture function usage(). Rename the factory.
- Tried 2027-01-01 00:49:27 codex (architect): Rename quota fixture usage with guarded substring replacement - failed: Guard counted parse_token_usage too, edit aborted. PowerShell continued QC on unchanged source: 12 passed and same WindowsPath crash in 45.4s. Use exact identifier edit.
- Stronger 2027-01-01 00:50:29 claude (architect): claude answered as advisor, model opus
- Tried 2027-01-01 00:51:46 codex (architect): a code change - failed: still red: check_ai_model_tiers
- Tried 2027-01-01 00:53:48 codex (architect): a code change - failed: still red: check_ai_model_tiers
- Stronger 2027-01-01 01:09:37 claude_agy (architect): claude_agy works on it now, model claude-opus-5-5-medium, effort medium
- Tried 2027-01-01 01:19:05 codex (architect): a code change - failed: still red: check_worked
- Tried 2027-01-01 01:19:39 claude_agy (architect): changed QC after merging origin/main 70735696 - failed: check_worked fake_build stub lacked new plan kwarg of ai_advisor.build_cmd (TypeError); 1921 passed 1 failed 532.6s. Fix: stub accepts plan=False
- Stronger 2027-01-01 02:40:52 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
