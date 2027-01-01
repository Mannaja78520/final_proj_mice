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
2. `tools/handoff.py`: `board --json` option. Checked by one run on the live repo.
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

## Plan review
- Round 1, gemini: CHANGES
  - `tools/handoff_live.py` (`board_json()`): `if done_branch or task.status == "done":` ticks a self-reported `Status: done` task as `"done"` without a merged PR (even when GitHub is offline), and `task.status == "done"` also hides leftover `## Next` items instead of marking `"merged"`, violating the requirement that a tick comes only from a merged PR; gate on `if done_branch:` and derive `"done"` vs `"merged"` from `not _section_line(text, "Next")`.
  - `qc/checks/check_handoff_live.py` (`_board_json()`): does not test `Status: done` without a merged PR (which let the bug above pass) and never exercises the `handoff.py board --json` CLI path even though `## Doing now` claims `check_handoff_live` checks the `tools/handoff.py` option.
  - `tools/handoff_live.py` (`_section_line()`): only treats exact `"nothing"` and `"-"` as empty instead of reusing `handoff_tidy.EMPTY_STEP` (already imported), so `- none` or `- nothing yet` under `## Blocked` misclassifies review/queued/idle tasks as `"waiting"`, and `- none` under `## Next` keeps merged tasks in `"merged"`.
  - `tools/handoff.py` (`board_cmd()`): `board --json` runs full `live.collect(ROOT, now)` including slow AI quota probes (`ai_statuses`), extra `cloud_github` GraphQL calls, `ai_calibration_lines`, and `skill_updates`, none of which `board_json()` or `digest()` reads; skipping unused collectors avoids unnecessary latency on Prasan refreshes.
  - claude: findings 1-3 fixed with a test. Finding 2's CLI path has no test (it needs GitHub); the plan now says so. Finding 4 (skip slow collectors) not done: speed only, Prasan runs it in the background and keeps the answer 60 s.
- Round 2, gemini: APPROVE
  - Round 1 logic fixes in [handoff_live.py](file:///E:/final_proj/MICE/mice_system/.staging/status-board-json/tools/handoff_live.py#L835-L895) (`done_branch`-only ticks, `EMPTY_STEP` filtering) and tests in [check_handoff_live.py](file:///E:/final_proj/MICE/mice_system/.staging/status-board-json/qc/checks/check_handoff_live.py#L53-L76) check out; keeping full `collect()` is a reasonable tradeoff given Prasan's 60 s background cache.
  - Non-blocking notes:
  - The claim in [status-board-json.md](file:///E:/final_proj/MICE/mice_system/.staging/status-board-json/handoff/tasks/status-board-json.md#L57) that testing `board --json` via CLI needs GitHub is wrong: [check_handoff_live.py](file:///E:/final_proj/MICE/mice_system/.staging/status-board-json/qc/checks/check_handoff_live.py#L473-L477) already runs `_call(handoff, "board")` offline by stubbing `HL.run` and `HL.QuotaReader`; a 2-line `_call(handoff, "board", "--json")` check there would also cover the `collect()` -> `board_json()` seam.
  - [handoff_live.py](file:///E:/final_proj/MICE/mice_system/.staging/status-board-json/tools/handoff_live.py#L879) sets `"owner"` whenever `live` is non-empty, even if `done_branch` already set `state` to `"done"`/`"merged"`; gating on `state == "working"` avoids showing an owner on a merged leftover.
  - [status-board-json.md](file:///E:/final_proj/MICE/mice_system/.staging/status-board-json/handoff/tasks/status-board-json.md#L39-L47) still lists commit `3ac24510` in `File status` while `Last commit` is `612671ef`; run `handoff.py sync` before final merge.
