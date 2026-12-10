# Watcher must not wake finished or held tasks on its first start

Owner: gemini:safestart-1211
Conversation: 211d55be-dc22-45cd-b927-275aac76deca
Lease-until: 2026-12-11 01:11 +0700
Status: doing
Updated: 2026-12-11 00:26 +0700
Branch: claude/watcher-safe-start-1211
Last commit: -
Plan: -

## Goal
User 2026-12-10: the watcher starts by itself and work goes on, without starting work that is done or already held.

## Doing now
Dry run on the PC (main after PR 404) says a tick would REASSIGN: automerge-team-1210, live-board-1210 (merged and
finished), rl-video-1203 (another gemini process claimed it minutes ago on its branch task/rl-video-1203).

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Reassign code: tools/limitwatch/lease_dispatch.py (tick, _in_flight, discover_tasks).

## Done
- -

## Next
1. Find why each of the three counts as lapsed. Fix: a task whose branch or PR is merged is done; the newest copy
   across branches decides owner and lease; unsure = do not start. First start of a watcher only records, it does not
   reassign. QC check proven by sabotage, change log, changed QC, open a PR with label auto-merge. Do not start the
   real watcher.

## Blocked
- nothing
