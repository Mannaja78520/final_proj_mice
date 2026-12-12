# Reconcile stale checkout without losing local work

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:ai-watch
Conversation: agy dispatch
Lease-until: 2026-12-12 20:00 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 19:15 +0700
Branch: codex/checkout-guard-1212
Last commit: -
Plan: -

## Goal
User: continue all pending work, inspect old logs and tasks, and fix the stale checkout and guard without losing prior work.

## Doing now
Fix the automatic guard downgrade in `tools/git_guard.py` and `tools/gemini_guard.py` (prefer `origin/main` when running from a stale checkout/worktree with no local guard edits) and fix `gemini_guard.main_root()` to resolve linked worktrees to the main checkout so `hooks.json` never points to a temporary worktree. Add real-git QC tests and sabotage proof, then verify both installed guards.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/checkout-guard-1212.md` | Checkout and guard reconciliation | modified | not run after edit | this checkpoint |
| `docs/experiments/experiment-records.md` | Prasan tests and project evidence | committed | QC 72/0 | 2e10cc03 |
| `docs/changelog/entries/2026-12-12-prasan-runtime-reconcile.md` | Change log | committed | QC 72/0 | 2e10cc03 |
| `docs/CHANGELOG.md` | Built change log | committed | QC 72/0 | 2e10cc03 |
| `tools/git_guard.py` | Prevent guard downgrade from stale checkout/worktree | pending | not run | uncommitted |
| `tools/gemini_guard.py` | Prevent guard downgrade and resolve linked worktree in main_root | pending | not run | uncommitted |
| `qc/checks/check_git_guard.py` | Test stale worktree does not downgrade git guard | pending | not run | uncommitted |
| `qc/checks/check_gemini_guard.py` | Test stale worktree no-downgrade and linked worktree main_root | pending | not run | uncommitted |
| `prasan:config/orchestrator.md` | Preserve user local project rules on current code | committed | fake tests 49/49; Prasan PR #8 merged | 178b7f9 |
| `prasan:core/orchestrator.py` | Preserve local AI selection | committed | fake tests 49/49; Prasan PR #8 merged | 178b7f9 |
| `prasan:core/providers.py` | Preserve local readonly setting | committed | argument tests 49/49; real provider not run | 178b7f9 |
| `prasan:tests/test_app.py` | Verify coordinator settings | committed | fake tests 49/49 | d17f34f |

## Facts found
- Main checkout E:/final_proj/mice/mice_system at ba3eb89c is 18 commits behind origin/main b7343453; 18 tracked modifications, 51 untracked files. Incoming changes overlap docs/BRIDGE.md, handoff/tasks/lab-day.md, handoff/tasks/mice-ids-1210.md; incoming also overlaps untracked handoff/tasks/shoulder-screw-head-check-1211.md. Preserve them and all other files.
- tools/pc_assistant_ensure.py:91-100 in stale checkout reinstalls its old git and Gemini guards. PR #419 merged Full access changes; PR #456 workload accounting and #457 board reconciliation merged. Reinstalling latest guards alone is temporary until old checkout is addressed.
- Merged PR #457 QC green; board previous local-only warnings were mostly squash-merge false positives. Work reconciliation history: handoff/tasks/work-reconcile-1212.md on main.

## Done
- Diagnosed four root path conflicts and saved byte-verified copies in C:/Users/manma/.codex/worktrees/checkout-guard-1212/inspection; three-way merge has 4 BRIDGE conflicts, 0 lab-day conflicts and 3 mice-ids conflicts; shoulder file is untracked locally but tracked on main. No root edits were overwritten.
- Prasan checkout was old and dirty. Preserved its three local changes in isolated latest worktree and merged PR https://github.com/Mannaja78520/prasan/pull/8. Tests 49/49, local UI confirms MICE project selected, queue reads 94 root task files. Original settings backup at C:/Users/manma/.codex/worktrees/prasan-runtime-reconcile/settings.before.json. New Prasan PID 20116 runs from that worktree; original checkout remains old and dirty.
- Real task handoff and restart are not verified; AI Watch ON but some tasks stalled or SKIP_MAIN. Users active in other sessions: do not disturb.

## Next
1. Compare base, local, incoming and calculate conflict-preserving merges in an isolated temporary area.
2. Establish and verify a backup of affected data before any root checkout operation; do not touch unrelated edits, stashes, experiment data or user files.
3. Fix the automatic guard downgrade and verify both installed guards against latest merged code. Resume remaining task files after checking live leases.

## Blocked
- Root checkout contains overlapping pre-existing edits and protected experiment data; no destructive action or silent overwrite. Full automatic handoff/restart is unproven; running plans are currently marked stopped and waiting/running tasks skipped at app restart.
