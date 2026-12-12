# Ask necessary decisions together and never repeat answers

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-13 00:11 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 23:26 +0700
Branch: codex/grill-one-round-1212
Last commit: -
Plan: -

## Goal
User explicitly ordered a shared rule: investigate existing answers and ask all necessary known decisions together in the first round, then act without asking again where authorized.

## Doing now
Update the shared rules source and regenerate the rule files, preserving the exception for genuinely new consequential decisions and safety rules.

## File status
Baseline: edf377cf.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/grill-one-round-1212.md` | User request and progress | added | not run | uncommitted |
| `docs/ai_rules/start_here.md` | Clarification and grilling rule | pending | not run | uncommitted |

## Facts found
- User says batch even 20-30 necessary questions in the first round; do not re-ask decisions already given, and continue authorized work.
- Safety rules and new consequential decisions not knowable in the first round still require appropriate confirmation.

## Done
- User explicitly authorized changing rule files; isolated worktree from origin/main.

## Next
1. Modify source part, build generated rule files, verify and open PR.

## Blocked
- Nothing.
