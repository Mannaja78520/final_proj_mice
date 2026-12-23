# A task needs a written plan before its code

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: rules
Conversation: direct-202612232209
Lease-until:
Status: doing
Waiting-for: user answer on which tasks need a plan (paused in d2cf2ef2)
Updated: 2026-12-23 22:14 +0700
Branch: claude/plan-first-1223
Last commit: -
Plan: -

## Goal
The rules say "plan first", but on 2026-12-23 only 2 of 12 merged code branches had a written plan before the code. Make the tools and QC enforce it.

## Requirements and decisions
- 2026-12-23, user (project thread): asked whether every task is planned before it starts. Evidence said no.
- 2026-12-23, Claude: enforce the existing rule in code. The rule texts are not changed (they need a user order).
- The old idle backlog is not started by this task (standing user rule).

## Doing now
1. New `tools/plan_gate.py`: `gap(text)` says what a task file still misses (real Goal, real Doing now or Next; template text does not count). `branch_gap()` reads the branch history: a task file with a plan must be committed before the first code commit.
2. `handoff.py queue`, `send` and the direct Codex/Gemini start refuse a task without a plan; `claim` prints a warning, because the claim may come before the plan.
3. New `qc/checks/check_plan_first.py`, run for every branch. A branch started before this gate existed is not judged. A forgotten plan is written down as `Late plan: <reason>` in the change-log entry, so it stays visible.
4. Prove it on a throwaway git repository, break the gate once to see red, `--changed` QC, review by Gemini, PR.
Risk: checks whose fake tasks have no plan turn red; give those fixtures a plan.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `alwaysRunInBranch` in `qc/data/scope.json` runs a check on every branch; CI fetches full history.

## Done
- nothing yet

## Next
1. Write `tools/plan_gate.py`.

## Blocked
- Waiting for user answer on which tasks need a plan (paused by Claude in `d2cf2ef2`).
- 2026-12-23 22:09 +0700: AI Watch legacy `codex -> gemini_argon` handoff misfired into this worktree (sweeping 17 old Oct-Nov `codex:*` backlog tasks because fresh worktree mtimes < 48h) and `direct_gate` auto-claimed `plan-first-1223` (`2e90a6a2`). Lease released without touching code, dirty web files, or old idle backlog.
