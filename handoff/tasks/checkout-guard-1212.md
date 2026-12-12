# Reconcile stale checkout without losing local work

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: 01a268a1-ac84-7a90-a42c-1003a45cc576
Lease-until: 2026-12-12 19:17 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 18:32 +0700
Branch: codex/checkout-guard-1212
Last commit: -
Plan: -

## Goal
User: continue all pending work, inspect old logs and tasks, and fix the stale checkout and guard without losing prior work.

## Doing now
Investigate a safe, reversible checkout reconciliation preserving every local modification and untracked file; identify a durable way to keep merged guards installed.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/checkout-guard-1212.md` | Checkout and guard reconciliation | added | not run | uncommitted |

## Facts found
- Main checkout E:/final_proj/mice/mice_system at ba3eb89c is 18 commits behind origin/main b7343453; 18 tracked modifications, 51 untracked files. Incoming changes overlap docs/BRIDGE.md, handoff/tasks/lab-day.md, handoff/tasks/mice-ids-1210.md; incoming also overlaps untracked handoff/tasks/shoulder-screw-head-check-1211.md. Preserve them and all other files.
- tools/pc_assistant_ensure.py:91-100 in stale checkout reinstalls its old git and Gemini guards. PR #419 merged Full access changes; PR #456 workload accounting and #457 board reconciliation merged. Reinstalling latest guards alone is temporary until old checkout is addressed.
- Merged PR #457 QC green; board previous local-only warnings were mostly squash-merge false positives. Work reconciliation history: handoff/tasks/work-reconcile-1212.md on main.

## Done
- Diagnosed four path conflicts; did not overwrite or delete existing local work.

## Next
1. Compare base, local, incoming and calculate conflict-preserving merges in an isolated temporary area.
2. Establish and verify a backup of affected data before any root checkout operation; do not touch unrelated edits, stashes, experiment data or user files.
3. Fix the automatic guard downgrade and verify both installed guards against latest merged code. Resume remaining task files after checking live leases.

## Blocked
- Root checkout contains overlapping pre-existing edits and protected experiment data; no destructive action or silent overwrite.
