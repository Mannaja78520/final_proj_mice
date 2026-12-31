# ADR: how MICE and friends' programs connect

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA3CLK6GYdCucNU7HHNmwFFiN
Lease-until: 2027-01-01 01:33 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 00:48 +0700
Branch: claude/adr-friend-link
Last commit: -
Plan: -

## Goal
"ก็ดีนะทำเลย" (user, 2027-01-01): write the first ADR, about how MICE and friends' programs connect.

## Requirements and decisions
- 2027-01-01, thread: `docs/decisions/`, big long-lived decisions only, half a page each (context, decision, consequences), no private data.
- 2027-01-01, thread: a pointer in the AI rule files is NOT part of this task; rule files change only on user order.
- Open: whether the user wants that pointer.

## Doing now
PR #780 open with label auto-merge.

## File status
Baseline: 8faea513

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/decisions/README.md` | index and rules | done | QC --changed PASS 261/0 | this checkpoint |
| `docs/decisions/0001-friend-programs.md` | first ADR | done | facts read from partners.json, play_proxy.py, partner_launch.py | this checkpoint |
| `handoff/tasks/adr-friend-link.md` | task record | done | n/a | this checkpoint |

## Facts found
- config/partners.json - header states the never-modify rule; `asks` lists routes requested from Reconize.
- Face_Regonize origin/main (2026-12-29) has /api/look and /api/node/{id}/present; apps/faces/friend_api.py docstring still says none exist (stale, not changed here).

## Done
- PR #780 opened (merge is verified on GitHub, not by this file).

## Next
1. Confirm PR #780 merged.

## Blocked
- nothing
