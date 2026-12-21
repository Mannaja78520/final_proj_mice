# Require persistent problem solving and evidence based model escalation

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: final-acceptance-1222
Lease-until: 2026-12-22 02:05 +0700
Status: doing
Kind: rules
Waiting-for:
Updated: 2026-12-22 00:05 +0700
Branch: codex/ai-persistence-escalation
Last commit: 1d8e72f9
Plan: A0-36

## Goal
Ensure AI workers do not abandon solvable tasks after the first failed approach. Audit all active persistence, planning, budget, advisor and tier rules, challenge tradeoffs, and make the approved policy consistent across providers.

## Requirements and decisions
Source: 2026-12-20/21 user chat (current Codex conversation; Thai). User approved recommendations 1–81, 85–100, and subsequently approved clarified 82–84 and 101–103; no unresolved approval. All six enforcement items from `ai-rule-enforce-1220` are already authorized. Grilling completed and implementation explicitly authorized; preserve earlier uncommitted work.
- 1–5: solve through verified outcome; change approach after repeated errors; escalate automatically; experiment-only round/gain limits; hand over on quota limit.
- 6–9: choose model by task difficulty; high reasoning for genuinely difficult work; parallel independent work only; autonomous model selection.
- 10–14: checkpoint at meaningful stages, not every tiny step; no handoff for ordinary questions; scoped QC at coherent change/before push; experiment records for genuine trials/measurements; only relevant rules/skills.
- 15–19: autonomous reversible decisions; safe conflict repair; follow PR to merge; one canonical rule source; enforce mechanically where possible.
- 20–25: assess every task before dispatch; unknown difficulty must be classified; challenge from medium; grill planning/hard work; reassess mid-task; strong planner delegates bounded easy work.
- 26–32: separate model capability from reasoning effort; advisor before guessing, challenge plans and propose alternatives; consult again for new evidence; high effort for genuinely very hard work; architect resolves evidence-based disagreement; capability/quota-aware provider choice.
- 33–37: distinguish transient technical failures from model/strategy limits; same retry only for transient failure; assess extra experiment benefit; measure actual token/time by complexity; tune routing from results.
- 38–43: verify each requirement (medium+), independent hard-work review, fix/re-review findings, evidence before completion, preserve and resume when real blockers clear; exercise dispatch/advisor/escalation/handoff end to end.
- 44–50: split only when useful; keep tightly coupled changes together; parallelize independent parts; account for shared files; remove rigid eight-part cap; parent ownership through all children; replan as evidence changes.
- 51–57: prioritize the user's newest work and dependencies; prevent starvation; explicit user pause differs from limits/errors; resume automatically when capacity returns; prove dependencies merged; resume after quota resets.
- 58–64: evaluate progress using evidence, findings and tests too; checkpoint before limit; preserve new owned files; hand over failed hypotheses; change approach; check live lease/git before ownership changes; retain failed handoff and retry.
- 65–72: distinguish implementation, review, PR, CI, merge and delivery; track through merge; repair CI/conflicts safely; parent integration acceptance; deploy/real tests when required; archive evidence; missing task file alone never proves completion.
- 73–78: label remaining quota explicitly; include observation/reset timestamps and zone; refresh live status before each report and dispatch; refresh stale values; reconcile conflicts with raw source; prove actual dispatch.
- 79–81: execute authorized work without repeated permission requests; keep MICE main push protection; protect secrets, thesis, models and private data.
- 85–86: detect unnecessary task output outside authorized area; never weaken QC to pass.
- 87–92: shared workflow across all providers, vendor differences only for CLI/models/quota/capabilities; eliminate fixed Gemini-design/Claude-logic/Codex-hard roles; choose by capability and capacity, honor explicit advisor request, verify advice and record actual model/effort.
- 93–100: canonical rules/config and drift checks; reload latest at session start; thrift yields to correctness; enforce pause in every dispatch path; audit behavior from evidence; root-cause repeated violations; distinguish tool bugs from agent reporting mistakes.
- 2026-12-20 approved six enforcement items: UI language/help parity, one-app-per-PR with legitimate exceptions, conflict timeout/repair, stale/merged task board detection, Gemini managed dispatch permissions, keep AI temporary files in appropriate workspace; merge parent `ai-rule-enforce-1220` and children into coordinated rules overhaul; do not restart paused children independently. Live board now shows Gemini-permissions child active; do not overwrite its work.
- User 2026-12-21 explicitly clarified: "ทำได้หมดเลยทำจนกว่าจะเสร็จ" grants autonomy for the authorized task, across all edits; no repetitive questions about availability or already authorized operations. No fixed provider monopolies. User asked whether safety test/copy requirements are always needed; 82–84 clarified and approved, ask only if a genuinely new consequential scope/safety decision outside authorization arises.
- Consistency resolution proposed for 82–83: use isolated test data for destructive/migratory regression tests, not mandatory duplicate tests for all edits; authorized actual migration can use real data with appropriate recoverability. CAD/URDF use working edits/versions or recoverable backups as appropriate, not duplicate every edit; explicit in-scope authorization to edit intended originals governs, preserve protected evidence and other owners' work. Approved 2026-12-21: 82–84, 101–103. Real authorized migration may use real data, recoverability proportional to risk; destructive tests remain isolated. CAD/URDF intended originals may be edited when user authorizes the task, with versioning or backup only where needed. Explicit authorized robot work may extend the default lab time. Tight cross-app changes can share one PR with documented justification; Help parity applies to visible/user-facing change.
- Remaining design conflicts to reconcile before implementation: one-app PR vs tightly coupled change/batch; local scoped QC vs GitHub full QC; merge conflict timeout vs automatic repair; actual test required vs hardware availability/explicit authorization; preserve user's paused tasks; previously approved UI/help enforcement must detect visible change rather than all JS edits; status/dispatch freshness must retain measurement source and timestamps.

- 2026-12-21 user: continue this rules overhaul from this chat, no extra repeated questions. Authorized project work must queue into managed AI Watch and transfer automatically on limits; rules work remains explicitly coordinated. Keep old idle and paused tasks asleep. Reduce unnecessary rereads/parallel conflicts.

## Doing now
Final user acceptance audit: wait for untried higher-capability providers across quota/outage; do not use output budget as a stop when evidence advances. Add focused regression and re-archive task on PR.
Final integrated tree passed changed QC 1632/0 in 91.2s; all six child PRs (#584–589) merged. Archive this task with final PR, verify GitHub quick/full and auto-merge.
Core project lifecycle and approved rule changes verified locally; commit the green state, integrate latest main after child PRs, resolve generated files and final QC before PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 6bf8bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | Regenerate canonical rules | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `AI_RULES.md` | Regenerate canonical rules | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `CLAUDE.md` | Regenerate canonical rules | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `GEMINI.md` | Regenerate canonical rules | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `HANDOFF.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `config/ai_agents.json` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `config/ai_model_tiers.json` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `config/ai_roles.json` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `config/handoff_fields.json` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/CHANGELOG.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/COORDINATION.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/PLAN.html` | Track task A0-36 | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/brief_style.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/packs/friend_and_public.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/packs/qc_and_merge.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/packs/ui_design.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/safety_and_repos.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/start_here.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/subsystem_and_reading.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/vendor/agents.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/vendor/claude.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/vendor/gemini.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/ai_rules/workflow_plan_qc.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/changelog/entries/2026-12-21-ai-workflow-assessment.md` | Align approved workflow and configuration | added | Changed QC 1514/0 (80.3s) | uncommitted |
| `docs/plan_state.js` | Generated plan state | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `handoff/memory/gpt-overflow-rule.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `handoff/memory/robot-lab-rules.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `handoff/memory/token-saving-rules.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `handoff/memory/user-working-style.md` | Align approved workflow and configuration | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_ai_completion.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_ai_failover.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_ai_model_tiers.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_ai_roles.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_auto_dispatch.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_fresh_resume.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `qc/checks/check_handoff_split.py` | Regression checks for approved workflow | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/ai_brief.txt` | Regenerate canonical rules | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/codex_dispatch.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/gemini_dispatch.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/gemini_guard.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/handoff.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/handoff_lease.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/handoff_live.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/limitwatch/completion.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/limitwatch/planner.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |
| `tools/limitwatch/watcher.py` | Implement managed task lifecycle and safety | modified | Changed QC 1514/0 (80.3s) | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `docs/ai_rules/start_here.md:21` stop/yield on same error twice or two lease renewals without commit conflicts with end-to-end completion if not routed.
- `docs/ai_rules/vendor/claude.md:5` sends a task back to todo after three attempts; `HANDOFF.md:60` and `handoff/memory/gpt-overflow-rule.md` prescribe Codex after two attempts, regardless of tier.
- `docs/ai_rules/brief_style.md:53` incorrectly identifies simple as Terra; `config/ai_model_tiers.json` is Luna low, Terra medium, Sol medium. `docs/COORDINATION.md:215,249,257` names obsolete concrete consultation models while config has current tiers.
- `HANDOFF.md:78,86` and `handoff/memory/token-saving-rules.md` put experimental stopping and effort defaults alongside all-task rules, creating ambiguity.
- CAD incident: COM was available; the failure was an approach limitation, not a task blocker. Correct approach measured sketch geometry, reconstructed on target base, rebuilt and tested assembly.

## Done
- Final acceptance: untried-provider quota wait/resume regression passed; adjusted outdated immediate token-cap fixture to verify evidence-sensitive stopping; full changed QC pending.
- Integrated all child work (main 2283f835); final changed QC 1632 passed / 0 failed; user-approved project queue and provider-limit regression verified, no real hardware or external project dispatched by test.
- 2026-12-21: core shared policy, owned WIP, pause, assessed routing, managed project registration, provider-limit handoff and merge evidence implemented; changed QC 1514 passed / 0 failed in 80.3s on current worktree. Child #584/#585/#586/#587 merged; drive and telemetry pending.
- Initial rules and actual configuration surveyed; one bounded independent routing implementation audit in progress.
- 2026-12-21: consolidated decisions 1–100, six approved enforcement items and outstanding safety wording. Worktree QC 1075/2 in 57.2s: pre-existing uncommitted code lacks changelog and generated rules are stale. No push over red; worktree retained intact.

## Next
1. Apply canonical rules/config; verify routing/queue/completion fixtures and changed QC; push PR. Coordinate child PRs and reconcile integrated acceptance after all merge.

## Blocked
- All other numbered recommendations approved; all 103 decisions explicitly approved; implementation and verification underway. Local changed QC green 1514/0 (80.3s); final integration with child PRs and GitHub full QC remain.
