# CI per app: measure, coverage, fix flaky Studio USB checks

Owner: claude
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA37Jj9Dqum9C2qpVzK7Af7WV
Lease-until: 2026-12-11 01:45 +0700
Status: doing
Updated: 2026-12-11 01:00 +0700
Branch: claude/ci-by-app-1211
Last commit: c5b77962
Plan: none

## Goal
user 2026-12-11: after the app repo split, are CI/QC per app faster and smaller? Make CI cover everything. Measure, report path-aware selection, coverage table, fix random red browser checks.

## Doing now
Fix stale loadPorts() render in nong web robot_link.js + QC assert in check_studio_rs485_dongle.py.

## File status
Baseline: c5b77962

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- app_parts/robot_link.js loadPorts: two overlapping calls (connModeChanged + driver) -> the older one renders late with want='' and wipes the picked COM port. Same race in check_studio_rs485_dongle and check_monitor_link.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
