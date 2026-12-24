# A closed send-to-AI pull request stays closed

Owner: claude
Status: doing
Kind: rules
Tier: normal
Branch: claude/report-closed-1224

## Goal
A person closes a draft-report pull request: AI Watch hands the job to no AI again.

## Requirements and decisions
- 2026-12-24, coordinator for the user: send one real test, close its PR, fix it if an AI picks it up again. User: "do it until finished".
- Result of the real send: draft PR 688, no auto-merge. Closed by the tester; its worker was still running and marked its own task cancelled. A person closing later has no worker, so the code path is what protects it.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| tools/handoff_live.py | read closed PRs | done | check_report_fix 31 passed | uncommitted |
| tools/limitwatch/lease_dispatch.py | closed draft waits for a person | done | check_report_fix 31 passed | uncommitted |
| qc/checks/check_report_fix.py | cover closed and reopened | done | 31 passed | uncommitted |
| docs/CHANGELOG.md, docs/changelog/ | record | done | QC --changed | uncommitted |
