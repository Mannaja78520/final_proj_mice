# Preserve decisions and sources per task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: Changed QC failed twice on changelog detection; investigate entry tracking
Queue: auto
Conversation: auto-202612130712
Lease-until: 2026-12-13 15:20 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 14:35 +0700
Branch: codex/task-decisions-1213
Last commit: 07d94e65
Plan: -

## Goal
Preserve each task's agreed requirements, decisions, sources and unresolved questions; prevent repeated questions.

## Doing now
Wait for PR 484 checks on the reconciled head; mark it ready and enable auto-merge once checks are green.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ede9b955

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | Generated rules | modified | QC failed | 543d5487 |
| `AI_RULES.md` | Generated rules | modified | QC failed | 543d5487 |
| `CLAUDE.md` | Generated rules | modified | QC failed | 543d5487 |
| `GEMINI.md` | Generated rules | modified | QC failed | 543d5487 |
| `docs/CHANGELOG.md` | Built changelog | modified | QC failed | 543d5487 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/ai_rules/start_here.md` | Decision handoff rule | modified | QC failed | 543d5487 |
| `docs/changelog/entries/2026-12-13-task-decisions.md` | Changelog entry | added | QC failed | 543d5487 |
| `docs/experiments/experiment-records.md` | Record scoped changelog QC | modified | 12 passed, 0 failed (4.2s) | 4a2cc7df |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `handoff/TEMPLATE.md` | Decision record | modified | QC failed | 543d5487 |

## Requirements and decisions
- User (2026-12-13, current request): continue from task state; use live board and lease checks; commit and push each step; finish with `Status: done` or `Status: blocked`.
- User (2026-12-13, current request): recover Gemini decisions and record sourced summaries; do Inkling work separately.
- User (2026-12-12, Gemini Work conversation “Why Not Grill Food”): inspect actual model usage and last-use purpose before cleanup; remove only models confirmed to be unused. User asked to finish grilling unresolved board topics before proceeding with Inkling cleanup/evaluation.
- Unresolved: the Inkling task remains paused for user grilling; no later approval to delete models, resume downloads, or benchmark was found in the source conversation or task history.

## Facts found
- User wants decisions attached to each task with sources; latest user instruction wins. Do not copy private chat text to public repo.
- The 2026-12-13 changelog QC failure occurred while its new entry was untracked; commit `543d5487` tracked it. Current scoped check passes without a checker change.
- The recovered Inkling source is a saved Gemini Work conversation from 2026-12-12 12:58 +0700; only a concise source pointer is recorded here, with no private transcript or conversation ID.
- PR 484 conflict cleared by merging `origin/main` at `ede9b955` in `07d94e65`; scoped changelog QC passed (12 passed, 0 failed, 1.6 s). Latest board: PR mergeable, quick QC and Windows pass, Linux shards pending.

## Done
- Created separate worktree from origin/main; located the original Inkling conversation. Added rule and template. The changelog entry was untracked during two earlier QC runs; after commit `543d5487`, `python qc/run_qc.py --quiet check_changelog` passed (12 passed, 0 failed, 4.2 s).
- Recovered the user's model-cleanup decision from Gemini Work conversation “Why Not Grill Food” (2026-12-12); Inkling remains paused pending user grilling, per the task and conversation.
- Merged fetched `origin/main` at `ede9b955`, kept all concurrent experiment records, rebuilt `docs/CHANGELOG.md`, restored local shared plan edits, and passed `python qc/run_qc.py --quiet check_changelog` (12 passed, 0 failed, 1.6 s).

## Next
1. Wait for PR 484 checks; mark ready and add `auto-merge` when green, then release the task after merge.
2. Resume Inkling only after its blocked-for-user grilling is resolved.

## Blocked
- Inkling cleanup and benchmarking remain blocked on user grilling and agreement; preserve incomplete downloads and protected models.
