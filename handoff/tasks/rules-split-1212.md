# Rules: enforce 1-app-per-task and handoff.py split for large requests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 22:21 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:01 +0700
Branch: gemini/rules-split-1212
Last commit: -
Plan: -

## Goal
Enforce 1-app-per-task and `python tools/handoff.py split <task>` for large multi-app requests in `docs/ai_rules/start_here.md` (user 2026-12-12).

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c9d7d89a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/start_here.md` | Add 1-app-per-task and handoff.py split rule | modified | build_ai_rules.py ok | uncommitted |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt shared AI rule files | modified | build_ai_rules.py ok | uncommitted |
| `docs/changelog/entries/2026-12-12-rules-split.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/rules-split-1212.md` | Task handoff | modified | pending QC | uncommitted |

## Facts found
- `tools/handoff.py:441` (`split_cmd`) already plans and splits a large task into `<task>-<slug>` sub-tasks using `Planner`, but `docs/ai_rules/start_here.md` did not tell AIs to call it.

## Done
- Added the scope & auto-split rule to `docs/ai_rules/start_here.md` and ran `python tools/build_ai_rules.py`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
