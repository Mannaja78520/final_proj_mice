# Update MICE folder casing and reorganize MICE/VM/AI folders on E: and D:

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:neon
Conversation: c9616aec-d26b-4831-bdda-60ec8c1be409
Lease-until: 2026-12-15 04:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-15 03:41 +0700
Branch: gemini/mice-folder-reorg-1215
Last commit: -
Plan: -

## Goal
Keep folder name as `E:\final_proj\MICE` (renamed from lowercase `mice` by user), update all hardcoded `final_proj/mice` and reorganized `D:`/`E:` paths in repo and local configs, clean stale git worktrees, and organize MICE, VM, and AI folders on `E:` and `D:` cleanly under project/purpose folders.

## Requirements and decisions
- 2026-12-15 (user, chat): Keep `E:\final_proj\MICE` (user already renamed `mice` -> `MICE` to match project name); fix casing references across repo and local configs.
- 2026-12-15 (user, chat): Clean up stale/merged git worktrees (~100+); preserve any unpushed branch refs/commits safely.
- 2026-12-15 (user, chat): Explicitly authorized updating hardcoded paths in `mice_system` (including `docs/ai_rules/*` and rebuilding `AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) via normal PR, plus updating local junctions/shortcuts/configs.
- 2026-12-15 (user, chat): Scope folder reorganization to MICE + VM + AI only; do NOT touch university course folders, unrelated projects on `E:`, or game/program folders on `D:`.
- Protected data rule: never delete, cut down, or overwrite experiment records/results, RL data/checkpoints, benchmarks, or thesis files (same-drive atomic move or cross-drive checksum-verified move only).

## Doing now
Auditing stale git worktrees across `mice_system` and `prasan`, cleaning only clean/merged worktrees, then organizing `E:\final_proj\MICE\`, `D:\Projects\MICE\`, `D:\AI\`, and `D:\VMs\`.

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
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
