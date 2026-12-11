# Rules pointer never names a temporary worktree

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: guard-root
Lease-until:
Status: done
Updated: 2026-12-11 05:46 +0700
Branch: claude/guard-main-root-1211
Last commit: -
Plan: -

## Goal
The pointer file above the repo must never name a temporary worktree (asked via the coordinator 2026-12-11).

## Doing now
nothing: PR opened.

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
- tools/gemini_guard.py write_parent: a linked worktree (.git is a file) now resolves to its main checkout.

## Done
- Fix + check; sabotage 1/1 caught.

## Next
1. Delete this file after the PR merges.

## Blocked
- nothing
