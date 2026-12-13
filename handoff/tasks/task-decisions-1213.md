# Preserve decisions and sources per task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: Changed QC failed twice on changelog detection; investigate entry tracking
Queue: auto
Conversation: auto-202612130712
Lease-until: 2026-12-13 14:57 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 14:12 +0700
Branch: codex/task-decisions-1213
Last commit: -
Plan: -

## Goal
Preserve each task's agreed requirements, decisions, sources and unresolved questions; prevent repeated questions.

## Doing now
Blocked: changed QC twice reports missing changelog although entry and built page exist; diagnose changed-file detection before rerunning.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 901e8cf3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/task-decisions-1213.md` | Track task | uncommitted | QC failed | this checkpoint |
| `handoff/TEMPLATE.md` | Decision record | uncommitted | QC failed | uncommitted |
| `docs/ai_rules/start_here.md` | Decision handoff rule | uncommitted | QC failed | uncommitted |
| `AI_RULES.md` | Generated rules | uncommitted | QC failed | uncommitted |
| `AGENTS.md` | Generated rules | uncommitted | QC failed | uncommitted |
| `CLAUDE.md` | Generated rules | uncommitted | QC failed | uncommitted |
| `GEMINI.md` | Generated rules | uncommitted | QC failed | uncommitted |
| `docs/changelog/entries/2026-12-13-task-decisions.md` | Changelog entry | uncommitted | QC failed | uncommitted |
| `docs/CHANGELOG.md` | Built changelog | uncommitted | QC failed | uncommitted |

## Facts found
- User wants decisions attached to each task with sources; latest user instruction wins. Do not copy private chat text to public repo.

## Done
- Created separate worktree from origin/main; located the original Inkling conversation. Added rule and template. QC twice failed the changelog detection (806 passed, 1 failed); the entry was untracked during both runs.

## Next
1. Inspect changelog check and staged-file detection; fix QC without bypassing. Then review, push and ready the PR.
2. Recover Gemini conversation and record verified decisions in each relevant task; resume Inkling separately.

## Blocked
- QC failed twice with the same changelog error; yield per stall rule.
