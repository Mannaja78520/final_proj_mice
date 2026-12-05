# Preserve cleanup after a Windows uninstall retry

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-06 04:51 +0700
Status: doing
Updated: 2026-12-06 04:06 +0700
Branch: codex/uninstall-retry-1206
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Finish cleanup correctly when a MICE-owned Windows tool needs a second uninstall pass.

## Doing now
Use a PowerShell VM-free regression with mocked tool/firewall state to reproduce the missing Python firewall cleanup after the original virtual environment has gone. Find the smallest way to carry the exact interpreter path to the second pass.

## File status
Baseline: c3a74447

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/uninstall-retry-1206.md | Retry task ownership and initial evidence | doing | changed QC initially failed on stale system map | this checkpoint |
| docs/systems/agents.md | Generated handoff system map | doing | rebuilt after initial QC failure | this checkpoint |

## Facts found
- Windows VM first pass reported Python 3.13 left after 315 guest seconds. A second pass reported clean after 133 seconds, but the inventory still found a firewall rule for its missing executable.
- uninstall.ps1 reads the Python home from pyvenv.cfg, then deletes the install tree before running tool uninstall. A fresh process cannot read that file on a retry.

## Next
1. Reproduce first-pass and retry states with the existing check_uninstall harness. Include an unrelated firewall rule and an interpreter that remains installed.
2. Run changed QC and prove the check fails when the fix is removed.
