# Run rc_watchdog via pythonw CREATE_NO_WINDOW so PowerShell never flashes

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: 621105b9-b7ae-4322-bb99-c1d1e3925b92
Lease-until: 2026-12-14 14:02 +0700
Status: done
Waiting-for:
Updated: 2026-12-14 13:19 +0700
Branch: gemini/rc-watchdog-no-flash-1214
Last commit: 5f940b52
Plan: -

## Goal
Prevent MICE PC Assistant Watchdog from flashing a PowerShell window every 3 minutes on Windows 11 without disabling the watchdog.

## Requirements and decisions
- 2026-12-14, user chat: keep the 3-minute watchdog enabled, but stop PowerShell from popping up.

## Doing now
Done — `pythonw.exe` + `CREATE_NO_WINDOW` (0x08000000) wired into `tools/rc_watchdog_install.ps1` and applied to the live Scheduled Task.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-rc-watchdog-no-flash-1214.md` | - | added | not run | uncommitted |
| `qc/checks/check_rc_watchdog.py` | - | modified | not run | uncommitted |
| `tools/rc_watchdog_install.ps1` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- 2026-12-14: Updated `tools/rc_watchdog_install.ps1` to prefer `pythonw.exe` with `CREATE_NO_WINDOW` (`0x08000000`), updated `qc/checks/check_rc_watchdog.py`, and updated the live `MICE PC Assistant Watchdog` Scheduled Task (verified `LastTaskResult: 0`).

## Next
- Wait for GitHub `full-qc` + `auto-merge`.

## Blocked
- None.
