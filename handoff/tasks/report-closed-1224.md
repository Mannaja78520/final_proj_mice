# A closed send-to-AI pull request stays closed

Owner: claude
Tier: normal
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 00:00 +0700
Branch: claude/report-closed-1224
Last commit: 7c14fa08
Plan: -

## Goal
A person closes a draft-report pull request: AI Watch hands the job to no AI again.

## Requirements and decisions
- 2026-12-24, coordinator for the user: send one real test, close its PR, fix it if an AI picks it up again. User: "do it until finished".
- Result of the real send: draft PR 688, no auto-merge. Closed by the tester; its worker was still running and marked its own task cancelled. A person closing later has no worker, so the code path is what protects it.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| tools/handoff_live.py | read closed PRs | done | check_report_fix 31 passed | 7c14fa08 |
| tools/limitwatch/lease_dispatch.py | closed draft waits for a person | done | check_report_fix 31 passed | 7c14fa08 |
| qc/checks/check_report_fix.py | cover closed and reopened | done | 31 passed | 7c14fa08 |
| docs/CHANGELOG.md, docs/changelog/ | record | done | QC --changed | 7c14fa08 |
