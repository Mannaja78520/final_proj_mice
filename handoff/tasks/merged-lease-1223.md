# A merged task must not keep an AI busy

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-23 22:31 +0700
Branch: claude/merged-lease-1223
Last commit: -
Plan: -

## Goal
A live lease of a task whose PR is already merged counted as running work, so AI Watch refused to start the next task on that AI (seen 2026-12-23 22:28: `lang-rescan-1223` waited behind merged `handoff-old-tasks-1223`, and `release` refused to free it).

## Requirements and decisions
- 2026-12-23 (project thread, user): really spread the work over the AIs; fix everything found in AI Watch.
- Accepted when: a merged task takes no capacity, with a check that fails without the fix; `--changed` QC green; PR merged.

## Doing now
`has_capacity` in `tools/limitwatch/lease_dispatch.py` asks `is_done` (merged or done) instead of only `Status: done`.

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
- A watcher started by `handoff.py queue/send` from a task worktree runs that worktree's code, not the main checkout's, and only reloads when that worktree changes (`ensure_running` in `tools/ai_watch.py`). Not fixed here.

## Done
- Fix and check written.

## Next
1. Follow the PR to merge, then restart AI Watch from the main checkout.

## Blocked
- nothing

