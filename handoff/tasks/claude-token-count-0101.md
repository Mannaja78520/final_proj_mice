# Claude quota calibration counts every message once

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-01 19:25 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 18:40 +0700
Branch: claude/claude-token-count-0101
Last commit: 2bb39991
Plan: -

## Goal
User, 2027-01-01: "เอามาใช้กับงานเราได้เอาเช็คปัญหาเอาเขียนโค้ดอะไรก็ได้" (use the local model for our own work, to find problems and to write code). First real job: the quota calibration counts Claude tokens too many times.

## Requirements and decisions
- 2027-01-01: the stronger AI writes the red check, the local model writes the fix with `tools/local_ai.py`, the stronger AI reads the diff.
- `quota_history.jsonl` and every recorded experiment stay as they are.

## Doing now
1. `qc/checks/check_ai_calibration.py`: red test for the wrong count (5 red lines before the fix).
2. `tools/limitwatch/calibration.py`: fix written by the local model, read and corrected by Claude.
3. `docs/changelog/entries/2027-01-01-claude-token-count-0101.md` and the built change log, `docs/systems/` if stale.

Checked with `check_ai_calibration`, `check_quota_share`, then `run_qc.py --changed`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c8496dd7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-01-claude-token-count-0101.md` | - | added | not run | uncommitted |
| `qc/checks/check_ai_calibration.py` | red test for the wrong count | modified | 41 passed, 5 failed before the fix; 46 passed after | 799e02e8 |
| `tools/limitwatch/calibration.py` | count a message once, keep evicted files, drop old values | modified | `check_ai_calibration` 46 passed, `check_quota_share` 100 passed; real transcripts below | uncommitted |

## Facts found
- `tools/limitwatch/calibration.py` `_sum_file_tokens`: Claude Code writes one transcript row per content block, each with the usage of the whole message. Measured on 6 transcripts: the sum is 2.1 to 2.7 times too high. In the 8 newest transcripts 859 repeated rows had the same numbers as the first row and none differed, so counting a message id once is enough.
- `_collect_transcripts`: for Claude the total falls when a file drops out of `max_files` (50). In the live state 8 of 34 steps between Claude readings went down. PR 767 fixed this for Gemini only.
- Effect: tokens per percent is too high, so a round looks cheaper than it is.

## Done
- The local model wrote the fix in 759 s with `tools/local_ai.py run`, without quota. Claude read the diff line by line. The full check run then found one mistake the local model's own check did not cover: a second guard in `_estimate_from` made `check_quota_share` crash. Claude removed those 2 lines; `load_state` already drops old values.
- Real data, read only: the newest 50 Claude transcripts of this PC give 811.0 M tokens with the old counting and 360.4 M with the new one (2.25 times). Codex and Gemini totals are the same before and after. A second collection gives the same totals.
- Known limits, both there before: an old chat that is opened again brings its whole past total in one step, and a forked chat repeats the messages of the first chat in a second file.

## Next
1. Merge of the pull request. `run_qc.py --changed`: 1242 passed, 0 failed.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - (fixed: only rows of a `claude...` model count, whoever started the session; tested. Real data: 2.9 M of 377.8 M tokens came from the local model) The collector accepts any usage-bearing row under `~/.claude/projects/`, and `tools/local_ai.py` uses Claude Code without the `--no-session-persistence` flag used by `/usage`. If local runs leave transcripts, their tokens inflate the cloud quota estimate. Disable persistence and verify a local job leaves the Claude total unchanged.
  - (kept as it is: the same happens on a new PC and did for Gemini in PR 767. Without a fit only the forecast is silent; `min_left_percent` still stops a round when Claude is low. The first 0.5% of use after the change gives a new fit) The migration clears Claude’s fits, and dispatch skips its round-size check when no fit exists. Add a dispatch test for the migration window and define what should happen when Claude is already low on quota.
  - (fixed in PR 794, which owns that file) `tools/local_ai.py:50` ignores untracked files when checking whether the worktree is clean. Check untracked files before giving the model edit access so it cannot overwrite another worker’s uncommitted work.
- Round 2, codex: CHANGES
  - Local-only transcripts still take slots in the newest-50 scan because filtering happens after the cap. With `max_files=1`, a newer local log hides an updated Claude log and leaves the cloud total stale. Add that regression case. [calibration.py](/E:/final_proj/MICE/mice_system/.staging/claude-token-count-0101/tools/limitwatch/calibration.py:366)  
  - Renaming a transcript within the scan glob counts its full usage again. The cache keeps the old path and adds the new one. Key retained totals by stable transcript identity and test a rename between scans. [calibration.py](/E:/final_proj/MICE/mice_system/.staging/claude-token-count-0101/tools/limitwatch/calibration.py:370)  
Plan decision: claude - both points of round 2 stay as they are. Local logs in the cap: the collector runs every few minutes, so a Claude log would have to be pushed out by 50 newer files between two runs, and its tokens are counted the next time it grows. Rename: Claude Code names a transcript by its session id and does not rename it; if it ever happens, one step is too big, and the fit is the median of many steps.
