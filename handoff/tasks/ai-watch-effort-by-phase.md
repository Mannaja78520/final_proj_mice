# Choose Codex and Claude effort by execution phase

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Late: missed 2027-01-02 06:30: baseline QC found 7 failures and Claude advisor reviewed the simpler plan; ~30 min for edits, QC, rule check and draft PR (was left: code, QC checks, rule sentence, changelog, PR) / missed 2027-01-02 07:10: Merge preview reported three conflicts; similar changed QC took 12–15 minutes; independent review and CI ETA unknown (was left: revert escalate.better, add Role:planner and no-progress escalation effort, add fixture tests, run scoped QC and open draft PR) / missed 2027-01-02 10:25: Changed QC previously took 9.5 minutes. Independent review and merge time are unknown. (was left: Reconcile main, run changed QC, open labeled draft; AI Watch reviews and marks ready)
ETA: unknown
Left: GitHub quick-qc, full-qc, and squash-merge on repaired PR #828 (already approved/ready by AI Watch)
ETA-why: Merge conflict resolved and --changed QC passed (2797/0 in 752.9s); GitHub CI and merge timing are external/unknown
Queue-reason: repair_pr
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102121314
Lease-until: 2027-01-02 13:06 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 12:37 +0700
Branch: claude/ai-watch-effort-by-phase
Last commit: 1df2bd77
Plan: A53-6

## Goal
Choose Codex and Claude effort by execution phase.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Use medium for the initial Codex/native Claude implementation attempt (retain the configured model by difficulty), high for explicit planning and for evidence-triggered escalation. Retry with high after a real blocker or failed approach warrants it, preserve upgraded effort across handoff/wake, and honor explicit overrides, provider capability and safety. Keep approved Gemini behavior unchanged, and do not raise the backup Claude AGY pool by default.
- Independent plan review 2027-01-02 (`tools/ai_advisor.py --provider claude`, after Codex hit usage limit until 09:43): keep `first_try_efforts`, revert `escalate.better()` change, add `full_effort: true` to `planner` in `config/ai_roles.json` routed through one helper, drop unnecessary `Effort:` header. Kept `job["high_effort"]` for evidence-triggered no-progress escalation (`ESCALATE`/`RESCUE`) because Codex/Claude share the same hard/architect model so escalating tier without raising effort would be a no-op.

## Done
Implemented phase-based effort for Codex and native Claude across:
- `config/ai_agents.json`, `config/ai_roles.json`, `tools/limitwatch/agents.py`, `tools/limitwatch/roles.py`: `first_try_efforts` (hard/architect medium) for codex/claude, `--effort {tier_effort}` on codex `tier_dispatch`, `--effort high` on claude `plan`, `full_effort: true` on planner role.
- `tools/escalate.py`, `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/completion.py`, `tools/handoff.py`: keep `escalate.better()` unchanged so 2-failure and SAME_ERROR guards hold; add `escalate.ever_failed()`, `LeaseDispatcher.launch_effort_for/launch_effort`, and persist `state["token_budget"][name]["high_effort"] = True` directly in `completion._again()` so escalation survives handoff, wake, `BUSY_CODE` requeue, `_start_tracked`, `handoff.py send`, and `fold()`, and clears on `budget_done()`.
- `docs/ai_rules/packs/task_work.md`, `docs/changelog/entries/2027-01-02-ai-watch-effort-by-phase.md`, `docs/CHANGELOG.md`: narrow rule update and changelog entry.
- `qc/checks/check_ai_model_tiers.py`, `qc/checks/check_escalate.py`, `qc/checks/check_ai_completion.py`: fixed-fixture and replay checks for argv, tracking, model aliases, planner role, no-progress escalation (including `new_budget`/fold, `BUSY_CODE` requeue, and `_start_tracked`), quota wake, Gemini/claude_agy invariance, and forecast compatibility.
Prior checkpoint: changed QC 2632/0 and 3/3 mutations caught. Gemini caught stale task status cells; the trial row records the correction.
- 09:59 +0700: reconciled `c098509be` (generated changelog rebuilt, current local-model rule retained, all trial rows retained). `tools/systems.py verify`, `build_ai_rules.py --check` and staged whitespace check passed. Initial merge refusal cleared after an index refresh confirmed the generated web/system files had no content edits; unowned `promt.md` remains unstaged.

- 10:10 +0700: `python qc/run_qc.py --changed --quiet` passed 2797 assertions, 0 failed, 568.2 s on `a33c2ac3f`. Local log: `qc/last_run.log`. Only the handoff evidence changed for publication. Unowned local `promt.md`; unstaged `docs/PLAN.html` and `docs/plan_state.js` appeared during QC and are outside the PR.
- 10:25 +0700: Reproduced the sole full-QC failure on PR #828 with `python qc/run_qc.py --quiet check_share_rules` (70 passed, 1 failed, 73.9 s). The stale friend-rules confirmation is the failing assertion. Used `mice-debugging`, `mice-contract-check`, `mice-verification` and `token-thrift` for this repair.
- 10:38 +0700: Gemini's ETA challenge agreed with the small confirmation repair. `share_rules.py confirm` changed only the expected digest. The focused rerun passed 71/0 in 73.9 s (`.local/ai-scratch/wait_for_qnd4gnws.log`), and pre-push changed QC passed 2,797/0 in 518.2 s (`.local/ai-scratch/wait_for_hzprp825.log`). The repair includes only the digest and this checkpoint. `docs/PLAN.html`, `docs/plan_state.js`, and `promt.md` are unowned local edits and excluded.
- PR #828 at `606694d67`: quick QC and the original failing shard 6 passed (2,572/0 in 109.8 s). Linux shard 7 failed `check_plan_first` (3,944/1 in 117.0 s) because I moved `tools/shared_rules/checked.txt` out of `Doing now` before the checkpoint. The gate reads committed `Plan`, `Doing now`, and `Next` sections, so the file-table row alone did not cover it. Restore coverage and run the gate directly on the committed checkpoint.
- 10:58 +0700: `plan_gate.branch_gap()` reproduced the missing-file failure before the plan edit and passed after it was committed. `check_plan_first` passed 79/0 in 37.1 s (`.local/ai-scratch/wait_for_b0wbhyz6.log`). Changed QC passed 2,797/0 in 511.7 s (`.local/ai-scratch/wait_for_f8f71mv1.log`).
- 12:36 +0700: Merged `origin/main` (`38bcdaeda`, PR #829) at `1df2bd77d` to resolve PR #828 conflict in `docs/experiments/rule_check_trial.md` (both rows retained) and rebuilt `docs/CHANGELOG.md`. Verified `systems.py verify`, `build_ai_rules.py --check`, `plan_gate.py` (`plan: ok`), `git diff --check`, unchanged `ReviewGate.mark` (`b545b9a24918ac18515ed020c10524b45b8b809a`, already approved/ready), and `python qc/run_qc.py --changed --quiet` (2,797 passed, 0 failed, 752.9 s, `qc/last_run.log`). Used `mice-verification`. Unowned `docs/PLAN.html`, `docs/plan_state.js`, `promt.md` remain excluded.

## Doing now
- Refresh `tools/shared_rules/checked.txt` with `python tools/share_rules.py confirm` after verifying the short friend rules still fit the scoped task-work change. Verify with `check_share_rules` and check that the committed plan names the confirmation file with `check_plan_first`.
- PR #828 (`auto-merge`, already approved & marked ready by AI Watch at matching mark `b545b9a24918ac18515ed020c10524b45b8b809a`) awaits GitHub `quick-qc`, `full-qc`, and squash-merge on the conflict-repaired head.

## Objections
- Rule conflict: `docs/ai_rules/packs/task_work.md:27` said hard/architect starts at high (user 2026-12-23). Updated that single sentence for the 2027-01-01 order; tier config `effort` stays `high` for planners, advisors, reviews, and escalation.
- Guard regression caught in prior WIP (`fc032b268`): changing `escalate.better()` to treat same-model medium->high as Stronger broke `check_escalate` (`order` no longer preferred another vendor) and 4 `check_ai_completion` `SAME_ERROR` tests (`claude -> claude` instead of handing off). Reverted `better()` so guards stay intact; `launch_effort()` handles phase effort cleanly without weakening escalation.
- Checked `config/ai_roles.json` + `tools/handoff.py:934`: `Role: planner` uses `tier_dispatch` (`architect`) and would have started at medium without `full_effort: true` + unified `dispatcher.launch_effort_for`.
- Scope limit: hand-run `tools/codex_dispatch.py --tier hard` keeps `high` and honors explicit `--effort`. `claude_agy` and `gemini` have no `first_try_efforts`, so nothing changes for them. Quota wake/hand-over before failure stays `medium`; any `## Tried` line or no-progress escalation keeps `high` across hand-over, wake, and fold.
- PR #828 exact head `d35dfcc19df5`: quick QC passed, Windows and seven Linux shards passed, Linux shard 6 finished 2,571/1 in 105.8 s. `check_share_rules` compares `tools/shared_rules/checked.txt` (`1ee03736c6bfd15e`, same as main) with the digest of the current packs (`ad875d946beb539a`). Read `tools/shared_rules/friend_rules.md` and its three entry points. The shared advice does not specify managed MICE worker effort. Refresh the confirmation with `tools/share_rules.py confirm` and rerun the existing check.
- PR #828 conflict after `#829` (`38bcdaeda`) merged to `origin/main`: only `docs/experiments/rule_check_trial.md` conflicted (plus auto-merged `docs/CHANGELOG.md`). Verified via `git merge-tree` and `ReviewGate.mark`; no code, rule, or test edits needed—merge main, rebuild changelog, run `--changed` QC, and push.

## Facts found
- Native Claude effort: `config/ai_agents.json` `claude.tier_efforts` -> `AgentRegistry.resolve_tier` -> `format_argv` `{tier_effort}` in `tier_dispatch`.
- Codex effort: `tier_dispatch` passes only `--tier`; `tools/codex_dispatch.py resolve_model_effort` picks effort from `config/ai_model_tiers.json` (hard/architect high). Explicit `--effort` wins there.
- Launch sites: `lease_dispatch._dispatch_task` (new, completion RETRY/escalate), `_start_tracked` (reassign, return, fresh_resume/wake), `handoff.py send`. Tracking: `_track` / `hand_in` `requested_effort`.
- Failed-try writers: `handoff.py fail`, `yield --failed-way`, `completion.tried` (retry without progress); all call `escalate.fail`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 38bcdaed

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | `first_try_efforts` for claude and codex; codex `tier_dispatch` passes `--effort`; claude `plan` `--effort high` | modified | --changed QC 2797/0 | fc032b26 |
| `config/ai_roles.json` | `full_effort: true` on `planner` role | modified | --changed QC 2797/0 | 9dba7571 |
| `docs/CHANGELOG.md` | Built changelog page (rebuilt on `38bcdaed` merge `1df2bd77d`) | modified | --changed QC 2797/0; check_changelog pass | 9dba7571 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/task_work.md` | Narrow rule update for managed first-try medium and high on planning/advisors/escalation | modified | build_ai_rules --check ok; --changed QC | 9dba7571 |
| `docs/changelog/entries/2027-01-02-ai-watch-effort-by-phase.md` | One changelog entry + Late plan note | added | check_changelog pass | 9dba7571 |
| `docs/experiments/rule_check_trial.md` | Recorded before-delivery rule_check trial row, retained alongside `38bcdaed` main rows (`1df2bd77d`) | modified | --changed QC 2797/0; rule_check.py record ok | 6b321898 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems/nong-sim.md` | Rebuilt generated subsystem header (`tools/systems.py build`) | modified | systems.py verify ok | 6b321898 |
| `promt.md` | unowned live prompt log from advisor hook; do not commit | modified | not committed | uncommitted |
| `qc/checks/check_ai_completion.py` | `_phase_effort_replay`: first-try, wake, worked=True/transient, no-progress escalation, fold/BUSY requeue, planner, gemini/claude_agy, forecast | modified | --changed QC 2797/0; mutation 3/3 caught | 9dba7571 |
| `qc/checks/check_ai_model_tiers.py` | Phase-effort, alias, planner, gemini/claude_agy assertions | modified | --changed QC 2797/0 | 9dba7571 |
| `qc/checks/check_escalate.py` | Restored `better()` guard; added `ever_failed()` assertion | modified | --changed QC 2797/0 | 9dba7571 |
| `tools/escalate.py` | Added `ever_failed()`; kept `better()` guard unchanged | modified | --changed QC 2797/0 | 9dba7571 |
| `tools/handoff.py` | `send` dry-run and launch use unified `dispatcher.launch_effort_for/launch_effort` | modified | --changed QC 2797/0 | 9dba7571 |
| `tools/limitwatch/agents.py` | `launch_effort()` | modified | --changed QC 2797/0 | fc032b26 |
| `tools/limitwatch/completion.py` | Persist `state["token_budget"][name]["high_effort"]` in `_again()` on no-progress escalation | modified | --changed QC 2797/0 | 9dba7571 |
| `tools/limitwatch/lease_dispatch.py` | `launch_effort_for/launch_effort` and tracking use phase effort | modified | --changed QC 2797/0 | 9dba7571 |
| `tools/limitwatch/roles.py` | `Roles.full_effort()` | modified | --changed QC 2797/0 | 9dba7571 |
| `tools/shared_rules/checked.txt` | Refresh existing confirmation after rereading the short friend rules against the managed effort change | modified | check_share_rules 71/0; changed QC 2,797/0; GitHub Linux shard 6 2,572/0 | 606694d6 |

## Next
1. GitHub runs `quick-qc` and `full-qc` on repaired PR #828 (`auto-merge`, review mark `b545b9a24918ac18515ed020c10524b45b8b809a` already approved and ready); confirm squash-merge before marking delivered.

## Tried
- Tried 2027-01-02 06:41:14 gemini (hard): a code change - failed: still red: check_ai_model_tiers
- Stronger 2027-01-02 10:00:18 codex (architect): codex works on it now, model gpt-6.2-sol, effort high

## Plan review
- Round 1, gemini: CHANGES
  - [completion.py](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/tools/limitwatch/completion.py#L935-L936): `_again()` only sets `job["high_effort"] = True`, not `state["token_budget"][name]["high_effort"]` (only copied inside `fold()` at line 322).
  - Because `_again()` writes no `## Tried` line, upgraded `high` effort silently drops back to `medium` on `BUSY_CODE` ([completion.py](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/tools/limitwatch/completion.py#L852-L857) pops `auto_jobs[name]` on Codex heavy-slot contention), `_start_tracked` ([lease_dispatch.py](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/tools/limitwatch/lease_dispatch.py#L828): `REASSIGN`/`RETURN`/`FRESH_RESUME`), `handoff.py send` ([handoff.py](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/tools/handoff.py#L934-L949)), and `_give_up` ([completion.py](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/tools/limitwatch/completion.py#L971-L972)).
  - Simpler fix: write `self.d.state.setdefault("token_budget", {}).setdefault(name, {})["high_effort"] = True` directly in `_again()`; `launch_effort_for()` already reads it, `new_budget()` preserves it across `fold()`, and `budget_done()` clears it on finish—letting you remove `job["high_effort"]` plumbing from `fold()`, `_start_next` `keep`, and `_dispatch_task(..., high_effort=...)`.
  - Missing test ([check_ai_completion.py](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/qc/checks/check_ai_completion.py#L161-L232)): `_phase_effort_replay` only checks `_start_next("HANDOFF")` after `_again()`, never `fold()`, `BUSY_CODE` requeue, or `_start_tracked` after a no-progress escalation, leaving the dropped `high_effort` path untested.
  - [ai-watch-effort-by-phase.md](file:///E:/final_proj/MICE/wt_claude-ai-watch-effort-by-phase/handoff/tasks/ai-watch-effort-by-phase.md#L50-L67): `## File status` is stale—`tools/escalate.py` still claims `better() compares launch effort` (reverted), and `config/ai_roles.json`, `tools/limitwatch/roles.py`, and `tools/limitwatch/completion.py` are missing; re-run `handoff.py sync` and update Change cells.
  - Answered: applied all three fixes (write `state["token_budget"][name]["high_effort"] = True` directly in `_again()`, removed `job["high_effort"]` plumbing, added fold/`BUSY_CODE`/`_start_tracked` assertions in `_phase_effort_replay`, synced and updated `## File status`).
- Round 2, claude: CHANGES
  - Two real problems. The core logic is sound.
  - 1. **Stray changed files that nobody owns.** The worktree has 8 changed files that the task's `## File status` table does not list: `apps/camera/index.html`, `apps/voice/index.html`, `apps/voice/index.legacy.html`, `main_python/web/help.html`, `main_python/web/hub.html`, and `nong/main_python_set_nong/web/app.js`, `app.legacy.js`, `index.html`. None of them mention effort or phase. The changelog entry does not touch them either. Before the checkpoint, find out who made these edits and keep them outside this PR without discarding them. Otherwise they either ship here with no Help parity, or get lost.
  - 2. **Missing negative test.** `_phase_effort_replay` (`qc/checks/check_ai_completion.py:186`) only calls `_again` with `worked=False`. Nothing checks that `_again(worked=True)` or a transient end leaves `token_budget[name]["high_effort"]` unset. If `completion.py:961` regressed to always setting the flag, every hard task would silently run at high and no check would fail. Add one `worked=True` case that asserts the next start is still `medium`.
  - 3. **Checked and fine:**
  - Codex gets `--effort ""` when no effort is set, and `codex_dispatch.resolve_model_effort` treats `""` as no value, so nothing breaks.
  - A `token_budget` record holding only `high_effort` is safe in `budget_step`, `TB.table` and `TB.finished`.
  - A limit hit goes to FAILOVER without calling `_again`, so a quota wake stays `medium`.
  - Round 1 answers are in the code: the flag is set at `completion.py:962` and read at `lease_dispatch.py:784`.
Plan decision: gemini - core logic confirmed sound in Round 2; added worked=True and transient negative tests in _phase_effort_replay and confirmed the 8 web files have empty git diff (index stat only, never staged or committed).

## Status check
- 2027-01-02 11:00 +0700 (codex): status query failed: [WinError 2] The system cannot find the file specified
- 2027-01-02 11:04 +0700 (codex): Verified GitHub quick QC `53245248705` and full QC `53245248780` green on `6276d7a72adf0e52b77ef0e589977940bbac9418`. Draft PR #828 has `auto-merge` and a clean merge state. AI Watch has live job `auto-20270102101621` for this worker and starts its independent review after the worker exits. Keep this exact green head for the review; squash-merge remains pending.
- `tools/plan.py handoff A53-6` returned `no task A53-6 in PLAN.html`. The managed task file and PR carry the handoff. Keep this status note local to retain CI evidence for the exact published head.
