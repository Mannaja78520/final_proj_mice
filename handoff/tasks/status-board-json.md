# Live board as JSON for the Prasan board tab

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:board-0101
Kind: project
Conversation: board-0101
Lease-until: 2027-01-01 13:15 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:30 +0700
Branch: claude/status-board-json
Last commit: 58f0f988
Plan: -

## Goal
User 2027-01-01 (project thread): a board people can see, with problems, what is being fixed, what is waited for, and a tick when done. Yes to: a tab in Prasan that reads the live board, then close the stale status items.

## Requirements and decisions
- 2027-01-01, project thread: no second board; Prasan shows the MICE board. A tick comes from a merged PR.

## Doing now
`board --json` written and tested; next: PR, then the Prasan tab (private repo, its own PR).

## Next
1. Merge this PR, then the Prasan board tab.

## Blocked
- nothing

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 58f0f988

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | generated | modified | changelog build | uncommitted |
| `docs/changelog/entries/2027-01-01-board-json.md` | entry | added | changelog build | uncommitted |
| `qc/checks/check_handoff_live.py` | states and merged list | modified | check_handoff_live | uncommitted |
| `tools/handoff.py` | board --json | modified | check_handoff_live, ran it on the live repo | uncommitted |
| `tools/handoff_live.py` | board_json(), merged PR titles | modified | check_handoff_live | uncommitted |

