# Reconcile stale checkout without losing local work

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: failover
Queue: auto
Conversation: auto-202612121227
Lease-until: 2026-12-12 20:12 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 19:27 +0700
Branch: codex/checkout-guard-1212
Last commit: -
Plan: -

## Goal
User: continue all pending work, inspect old logs and tasks, and fix the stale checkout and guard without losing prior work.

## Doing now
Opened PR for guard no-downgrade + linked worktree `main_root` fix (plus Prasan recovery record) with `auto-merge`. Root checkout `E:/final_proj/mice/mice_system` reconciliation is left untouched from this worktree per worktree-only safety.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/checkout-guard-1212.md` | Checkout and guard reconciliation | modified | changed QC 357/0 | this checkpoint |
| `docs/experiments/experiment-records.md` | Prasan tests + guard no-downgrade evidence | modified | changed QC 357/0 | this checkpoint |
| `docs/changelog/entries/2026-12-12-prasan-runtime-reconcile.md` | Change log (Prasan) | committed | QC 72/0 | 2e10cc03 |
| `docs/changelog/entries/2026-12-12-guard-no-downgrade.md` | Change log (guard fix) | added | changed QC 357/0 | this checkpoint |
| `docs/CHANGELOG.md` | Built change log | modified | changed QC 357/0 | this checkpoint |
| `tools/git_guard.py` | Prefer `origin/main` guard bytes when behind with no local edits | modified | changed QC 357/0; sabotage 1/1 | this checkpoint |
| `tools/gemini_guard.py` | Prefer `origin/main` guard bytes when behind + resolve linked worktrees in `main_root()` | modified | changed QC 357/0; sabotage 2/2 | this checkpoint |
| `qc/checks/check_git_guard.py` | Real-git stale worktree no-downgrade test | modified | changed QC 357/0; sabotage 1/1 | this checkpoint |
| `qc/checks/check_gemini_guard.py` | Real-git stale worktree no-downgrade + linked worktree `main_root` test | modified | changed QC 357/0; sabotage 2/2 | this checkpoint |
| `prasan:config/orchestrator.md` | Preserve user local project rules on current code | committed | fake tests 49/49; Prasan PR #8 merged | 178b7f9 |
| `prasan:core/orchestrator.py` | Preserve local AI selection | committed | fake tests 49/49; Prasan PR #8 merged | 178b7f9 |
| `prasan:core/providers.py` | Preserve local readonly setting | committed | argument tests 49/49; real provider not run | 178b7f9 |
| `prasan:tests/test_app.py` | Verify coordinator settings | committed | fake tests 49/49 | d17f34f |

## Facts found
- Main checkout E:/final_proj/mice/mice_system at ba3eb89c is 18 commits behind origin/main b7343453; 18 tracked modifications, 51 untracked files. Incoming changes overlap docs/BRIDGE.md, handoff/tasks/lab-day.md, handoff/tasks/mice-ids-1210.md; incoming also overlaps untracked handoff/tasks/shoulder-screw-head-check-1211.md. Preserve them and all other files.
- tools/pc_assistant_ensure.py:91-100 in stale checkouts/worktrees called `git_guard.install()` and `gemini_guard.install()` using `Path(__file__)`, overwriting newer installed guards. Also `gemini_guard.main_root()` only stripped `/.claude/worktrees` and `/.staging`, so Codex linked worktrees wrote temporary worktree paths into `~/.gemini/config/hooks.json`.
- Merged PR #457 QC green; board previous local-only warnings were mostly squash-merge false positives. Work reconciliation history: handoff/tasks/work-reconcile-1212.md on main.

## Done
- Diagnosed four root path conflicts and saved byte-verified copies in C:/Users/manma/.codex/worktrees/checkout-guard-1212/inspection; three-way merge has 4 BRIDGE conflicts, 0 lab-day conflicts and 3 mice-ids conflicts; shoulder file is untracked locally but tracked on main. No root edits were overwritten.
- Prasan checkout was old and dirty. Preserved its three local changes in isolated latest worktree and merged PR https://github.com/Mannaja78520/prasan/pull/8. Tests 49/49, local UI confirms MICE project selected, queue reads 94 root task files. Original settings backup at C:/Users/manma/.codex/worktrees/prasan-runtime-reconcile/settings.before.json. New Prasan PID 20116 runs from that worktree; original checkout remains old and dirty.
- Fixed automatic guard downgrade in `tools/git_guard.py` and `tools/gemini_guard.py` (`source_bytes()` prefers `origin/main` when `HEAD` is behind `origin/main` on that file with no local edits) and fixed `gemini_guard.main_root()` to call `main_checkout()`. Added real-git QC tests (`check_git_guard`, `check_gemini_guard`), proved with `tools/sabotage.py` (1/1 + 2/2 caught), ran `--changed` QC (357/0), and reinstalled/verified both guards (`hooks.json` now points to `E:/final_proj/mice/mice_system`).

## Next
1. Wait for GitHub `full-qc` + `auto-merge` on this PR.
2. In a separate user-approved root-checkout session (not from an isolated worktree), back up and apply conflict-preserving merges for the 4 overlapping root files in `E:/final_proj/mice/mice_system` using the verified copies in `C:/Users/manma/.codex/worktrees/checkout-guard-1212/inspection`, then fast-forward `E:/final_proj/mice/mice_system` without losing unrelated edits, stashes, or protected experiment data.

## Blocked
- Root checkout `E:/final_proj/mice/mice_system` contains overlapping pre-existing edits and protected experiment data and cannot be modified from an isolated worktree (worktree-only safety rule). Full automatic Prasan handoff/restart on real providers remains unproven.
