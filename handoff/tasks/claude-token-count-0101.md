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
1. QC, pull request, merge.

## Blocked
- nothing
