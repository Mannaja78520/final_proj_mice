# Require persistent problem solving and evidence based model escalation

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: 01a294e6-02f9-7ad3-8df7-3711a679525d
Lease-until: 2026-12-21 03:33 +0700
Status: doing
Waiting-for:
Updated: 2026-12-21 02:48 +0700
Branch: codex/ai-persistence-escalation
Last commit: 6bf8bdad
Plan: -

## Goal
Ensure AI workers do not abandon solvable tasks after the first failed approach. Audit all active persistence, planning, budget, advisor and tier rules, challenge tradeoffs, and make the approved policy consistent across providers.

## Requirements and decisions
- 2026-12-20 user chat: explicitly authorized changing shared AI rule files and requested a full audit, grilling, and constructive disagreement. Continue solving until deliverable is verified or a concrete blocker exists; avoid repeating blind attempts.
- Unresolved: automatic escalation details, high-effort policy, implementation scope, and whether experimental stop rules should apply to delivery tasks; asked together in first grilling round.

## Doing now
Audit active instructions and actual dispatcher/completion tracker. Compare policy against the CAD incident and gather evidence before modifying routing.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 6bf8bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/PLAN.html` | Track task A0-36 | modified | not run | uncommitted |
| `docs/plan_state.js` | Generated plan state | modified | not run | uncommitted |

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
- Initial rules and actual configuration surveyed; one bounded independent routing implementation audit in progress.

## Next
1. Review routing audit, reconcile user decisions, update source rule parts plus consistent memory/brief and approved implementation, regenerate rules and test.

## Blocked
- Waiting on consequential cost/routing preferences; independent audit continues.
