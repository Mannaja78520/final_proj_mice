# Inventory root checkout edits before safe reconciliation

Owner: codex:reconcile
Conversation: root-ownership-audit-1213
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 09:06 +0700
Branch: codex/root-ownership-audit-1213
Last commit: -
Plan: -

## Goal
Identify ownership and preserve all existing root checkout edits before any reconciliation. Audit root read-only; do not change root data or enable AI Watch.

## Doing now
Record the read-only inventory and a preservation plan; check and publish this handoff on an isolated branch.

## File status
Baseline: 4e1a9a72. Root edits below are not owned by this task and are not included in this branch.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/root-ownership-audit-1213.md` | Inventory and plan | added | QC pending | uncommitted |
| `docs/experiments/experiment-records.md` | Record QC result | modified | QC pending | uncommitted |
| `docs/changelog/entries/2026-12-13-root-ownership-inventory.md` | Changelog | added | QC pending | uncommitted |
| `docs/CHANGELOG.md` | Built changelog | modified | QC pending | uncommitted |

## Facts found
- Root `E:/final_proj/mice/mice_system` at ba3eb89c is 36 commits behind origin/main 4e1a9a72 as observed 2026-12-13. It contains 18 tracked modifications and 51 untracked files. Counts are point-in-time and must be rechecked.
- Three modified tracked paths also changed upstream: `docs/BRIDGE.md`, `handoff/tasks/lab-day.md`, `handoff/tasks/mice-ids-1210.md`. A direct pull risks conflicts; never reset, clean, stash, or overwrite these edits.
- Remaining modified paths: `dist/MiceHub.exe`, `docs/system_integral.html`, `docs/system_integral_state.js`, `promt.md`, and handoff tasks `batch-qc-1202`, `code-map-1210`, `full-test-progress-1204`, `lab-robot-1210`, `lang-split-test-1210`, `ponytail-trial-1209`, `shared-memory-1120`, `split-apps-repos-1210`, `stop-and-voice-1122`, `uppercase-mice-1203`, `web-design-skills-1210`.
- Untracked data include `docs/experiments/2026-12-10_code_map/raw/`, `docs/experiments/2026-12-10_code_map/summary.json`, and task files `land-batch-1203` and `shoulder-screw-head-check-1211`. Experiment data are protected; preserve all files and never assume generated means disposable.
- Root task headers attribute eight tasks to `codex:ai-watch`; other modified task headers are empty and some name Claude branches. Header attribution is not proof of authorship or of permission to overwrite.
- Root `promt.md` adds 1,731 lines; provenance unknown and contents not copied into this public handoff. `dist/MiceHub.exe` differs from tracked binary; provenance and runtime use unknown.
- Prior board-reconciliation code already merged as PR #457; its obsolete local branch is not a basis for new work.

## Done
- Compared Git status, upstream-changed paths, task headers, and untracked count without modifying root.

## Next
1. Refresh board/leases and root Git status; identify live processes and task owners before handling each path. Do not assume old headers or this inventory are current.
2. In an isolated authorized workspace, make a complete non-destructive inventory with hashes of each tracked edit and untracked file; keep any private material and protected results out of the public repo. Verify any permitted copies byte-for-byte, without moving or deleting originals.
3. Compare each file with upstream and its owning task/branch. Reconcile independently by owner, preserving all data and retaining evidence; do not pull/reset/clean root while any content remains unresolved.
4. Define a tested recovery and rollback plan before any root checkout modification; only a separately authorized task should apply it. Preserve existing user-stopped watcher state.

## Blocked
- Ownership and runtime use of root edits, especially the binary, prompt and protected experiment results, remain unverified. No root modification is authorized by this read-only task.
