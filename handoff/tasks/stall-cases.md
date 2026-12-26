# Cover every way waiting AI work can stall

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 15:40 +0700
Branch: claude/stall-cases
Tier: hard
After: quota-early-reset
Last commit: -
Plan: -

## Goal
User 2026-12-26 (project chat): "do not forget to guard every way; whatever can happen, handle it".

## Requirements and decisions
- 2026-12-26, user: every way waiting work can stall must be covered and tested, not only the four already found.
- Standing: user 2026-10-29, no start at Windows logon. If a case needs it, list it under Blocked for the user.
- Keep it script-based and cheap: no model tokens to watch.

## Doing now
Go through the case list after quota-early-reset is merged. Files: tools/limitwatch/, tools/ai_watch.py, tools/handoff*.py, their checks under qc/checks/. Checked by one simulated test per case and QC --changed.

## Plan and ownership
For every case below, and any new one you find: reproduce it in a test with isolated data, then mark it covered already, fixed here, or needs the user (with why).
1. Reset earlier than announced (task quota-early-reset); reset later than announced.
2. Reset time missing, unreadable, other timezone, over midnight or new year.
3. Limit message wording changed, so the limit is not seen.
4. Quota unreadable or old; 5-hour window reset while the weekly one is still empty.
5. Watcher crashed, hung, stale or reused pid file, two watchers.
6. Reboot, sleep, hibernate, app update killing processes.
7. Watcher auto-stopped while work waits only in notes or an unpushed branch.
8. Read-only question or review stopped by a limit (events.log 2026-12-26 00:18:28).
9. Worker killed or silent mid-task with a live lease; "owner termination is unverified" skip that never ends (lab-test-1219).
10. No network, login expired, CLI missing or updated.
11. Provider switched off and on again; all AIs limited at once.
12. After: dependency never delivered or circular; task with no tier or plan sitting in the queue.
13. Leftover dispatch lock or lease; corrupt or locked state.json; disk full.
14. Worker finished but PR red, conflicting, or auto-merge never ran.
15. An interactive desktop chat (not a managed worker) stopped by a limit.

## Acceptance
- A table in this file: case, covered/fixed/needs user, the check that proves it.
- QC --changed green, change-log entry, other-vendor review, PR merged.

## File status
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/stall-cases.md` | task | done | not run | this checkpoint |

## Facts found
- See handoff/tasks/quota-early-reset.md.

## Done
- nothing yet

## Next
1. Wait for quota-early-reset to merge, then case 1.

## Blocked
- nothing
