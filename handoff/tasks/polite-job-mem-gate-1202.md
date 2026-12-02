# polite-job-mem-gate-1202 — Queue new QC checks before hitting the Job Object memory cap

Owner: gemini
Conversation: 15d5d571-034a-4d53-98c5-1d6aa2595d84
Lease-until:
Status: done
Updated: 2026-12-02 21:55 +0700
Branch: claude/polite-job-mem-gate-1202
Last commit: 77d33e64
Plan: A61-1202

## Goal
Prevent `MemoryError` / `RuntimeError: can't start new thread` during parallel QC runs when the Windows Job Object approaches its `jobMemoryPct` hard cap (15.7 GB on a 31.4 GB PC): add `jobMemoryHoldPct` (default 80%) in `qc/data/qc_speed.json`, read live job commit memory in `qc/lib/jobguard.py`, and have `tools/polite.py` `Governor` hold new check starts until running checks finish and free memory.

## Doing now
Verifying `check_polite`, sabotage proof, `check_changelog`, `check_systems`, and `check_handoff`.

## File status
Baseline: 77d33e64.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/data/qc_speed.json` | Add `jobMemoryHoldPct: 80` threshold | verified | check_polite | this checkpoint |
| `qc/lib/jobguard.py` | Add `job_current_memory_gb()` summing job process PagefileUsage | verified | check_polite | this checkpoint |
| `tools/polite.py` | Add job-memory hold gate in `Governor.tick()` and `yield_settings()` | verified | check_polite; sabotage caught | this checkpoint |
| `qc/run_qc.py` | Wire `job_mem_gb` and `job_mem_limit_gb` into `Governor` | verified | check_polite | this checkpoint |
| `qc/checks/check_polite.py` | Assert job-memory hold and resume behavior | verified | check_polite; sabotage caught | this checkpoint |
| `docs/changelog/entries/2026-12-02-polite-job-mem-gate.md`, `docs/CHANGELOG.md` | Changelog entry + rebuilt index | verified | check_changelog | this checkpoint |
| `docs/systems/agents.md` | Rebuilt for new handoff task | verified | check_systems | this checkpoint |
| `handoff/tasks/polite-job-mem-gate-1202.md` | Handoff task file | verified | check_handoff | this checkpoint |

## Facts found
- Full QC peaked at 15.7 GB (`jobMemoryPct: 50` of 31.4 GB RAM) while system free RAM stayed above `reserveRamGb: 6`, so the governor kept starting checks until the Job Object hard cap refused allocations (`MemoryError`).

## Done
- Added `jobMemoryHoldPct: 80` in `qc/data/qc_speed.json`, `job_current_memory_gb()` in `qc/lib/jobguard.py`, job-memory hold logic in `tools/polite.py`, wired it in `qc/run_qc.py`, and added assertions in `qc/checks/check_polite.py`.

## Next
1. Push `claude/polite-job-mem-gate-1202`, open PR, and merge via `auto-merge` once CI `quick-qc` passes.

## Blocked
- nothing
