# Dynamic independent review and context cost

Owner: codex:review-routing-1213
Conversation: current
Lease-until: 2026-12-13 14:47 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 14:02 +0700
Branch: codex/review-routing-1213
Last commit: -
Plan: -

## Goal
Enable independent review by available AI providers dynamically with minimal necessary context; measure token use and quality without weakening safeguards. Claude Duet is separate and user-operated, not Claude Code.

## Doing now
Split the broad request into narrow tasks, inspect provider capabilities and existing review paths, then implement and validate in separate branches. Avoid the live dynamic-dispatch-quota-1213 task.

## File status
Baseline: 901e8cf3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/review-routing-1213.md` | Record scope and evidence | uncommitted | changed QC running | uncommitted |

## Facts found
- `tools/ai_panel.py:17,32,118` uses a fixed Gemini panel and documents high token cost; provider failures must not be counted as successful reviews.
- `tools/limitwatch/lease_dispatch.py:423-430,478-483` has same-conversation status checks and fresh resume using task prompts; actual provider-side context and cost remain unmeasured.
- `qc/checks/check_handoff_live.py:220-254` checks merged PR tasks with active and expired leases.
- Existing safety policies remain in force. Claude Duet cannot be launched through Claude Code; user sends its work manually.
- `python tools/handoff.py split review-routing-1213` did not return before interruption; no split result was observed.

## Done
- Read live board and inspected origin/main paths. Created isolated worktree from origin/main.

## Next
1. Reconcile parent task with plan and run split. Separate independent reviewer routing from token measurement.
2. Measure input, cached input, output tokens and task quality across fresh and resumed sessions where providers expose usage; never guess savings.
3. Integrate available providers with explicit unavailable status and failure fallback; manual handoff for Duet.

## Blocked
- None. Do not claim universal provider integration without checking actual access and interfaces.
