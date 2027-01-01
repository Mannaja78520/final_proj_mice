# Live board as JSON for the Prasan board tab

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:board-0101
Tier: hard
Kind: project
Conversation: board-0101
Lease-until: 2027-01-01 17:20 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 16:35 +0700
Branch: claude/status-board-json
Last commit: 612671ef
Plan: -

## Goal
User 2027-01-01 (project thread): a board people can see, with problems, what is being fixed, what is waited for, and a tick when done. Yes to: a tab in Prasan that reads the live board, then close the stale status items.

## Requirements and decisions
- 2027-01-01, project thread: no second board; Prasan shows the MICE board. A tick comes from a merged PR.

## Doing now
`board --json` written and tested; PR 791 open.
1. `tools/handoff_live.py`: `board_json()` turns the board data into JSON for the Prasan tab. Checked by `check_handoff_live`.
2. `tools/handoff.py`: `board --json` option. Checked by `check_handoff_live` and one run on the live repo.
3. `qc/checks/check_handoff_live.py`: the test for it.

## Next
1. Merge this PR, then the Prasan board tab.

## Blocked
- nothing

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c4f1c2c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | generated | modified | changelog build | 3ac24510 |
| `docs/changelog/entries/2027-01-01-board-json.md` | entry | added | changelog build | 3ac24510 |
| `qc/checks/check_handoff_live.py` | states and merged list | modified | check_handoff_live | 3ac24510 |
| `tools/handoff.py` | board --json | modified | check_handoff_live, ran it on the live repo | 3ac24510 |
| `tools/handoff_live.py` | board_json(), merged PR titles | modified | check_handoff_live | 3ac24510 |

## Tried
- Tried 2027-01-01 13:00:41 claude (normal): a code change - failed: still red: check_worked
- 2027-01-01 13:10 claude: check_worked timed out at 600 s twice (in --changed and alone) with about 10 other run_qc processes on this PC. Guess, not proven: load, not this change (`board --json` only adds an option). Wrong idea: running it again right away. Next: wait until the other QC runs end, then run it once; if it still times out, run it on origin/main to compare and ask the advisor. Not pushed while red.
- 2027-01-01 14:00 claude: check_worked passed alone when the PC was less busy (92 passed, 387 s). The two timeouts were under load.
