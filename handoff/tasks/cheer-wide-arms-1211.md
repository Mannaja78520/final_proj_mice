# Records: Come and Cheer arms open wider (PR #443)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 08:22 +0000
Branch: claude/cheer-wide-arms
Last commit: -
Plan: -

## Goal
Records only (no code): why the played Come and Cheer motion did not open the arms like the clip, the measured result of a direct retarget (simulation, not yet played on the robot), show playback and arm-jerk notes from the 2026-12-11 session. User 2026-12-13: merge the conflicting experiment logs without losing data, add the change-log entry, find and fix the Full QC failure.

## Requirements and decisions
- 2026-12-13 (user, project chat): resolve the experiment-records conflict without dropping data. Done by merging main (keep both sides).
- 2026-12-13 (user, task thread): add a change-log entry so QC passes.
- 2026-12-13 (user, project chat): Full QC fails on Linux shard 3 (`check_health_fast`, 2 tests); find the cause and fix it. The board reports this PR had no task file (this file).
- 2026-12-13 (user, task thread): merge when sure; 2026-12-13 (user, project chat): merge main in after #487, run QC, continue when it passes.
- Open: whether the user wants the robot play of `show_fcw` recorded here before merge (records say not yet played).

## Doing now
Nothing running. 2026-12-13: PR #487 merged (c3ad25a), main merged into this branch; waiting for GitHub CI, then ready + auto-merge (user said merge when sure, 2026-12-13 thread). Robot play of `show_fcw` still to do.

## File status
Baseline: 3d95a55 (branch head before 2026-12-13); main merged in at 45acf6d.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | 3 entries from 2026-12-11; conflict with main resolved by keeping both sides | done | merged = main + the PR's 64 added lines, 0 removed; `run_qc.py --changed` 72/72 | 45acf6d |
| `docs/changelog/entries/2026-12-13-come-and-cheer-arms-records.md` | change-log entry | done | `changelog.py check` ok | 0a5c12d |
| `docs/CHANGELOG.md` | rebuilt page | done | `changelog.py build` | 0a5c12d |
| `handoff/tasks/cheer-wide-arms-1211.md` | this task file | done | manual | this checkpoint |

## Facts found
- Full QC linux (3) failure on 0a5c12d: `qc/checks/check_health_fast.py:59-61` ("a new process starts from the disk copy" -> [], "disk copy avoids the query after a restart" -> 2 reads). Not caused by this PR's files. Cause: `main_python/resource_hardware.py` `DeviceCache._refresh` clears `_busy` before writing the disk copy, so a reader that waits on `_busy` can find no file yet. Local repro: 77 of 300 runs. Fixed in its own PR #487 (one PR = one narrow change).

## Done
- 2026-12-13: merged main, kept all experiment records; change-log added; `--changed` QC green on the cloud checkout.
- 2026-12-13: PR #487 (race fix) merged; main `c3ad25a` merged in (7b7f3f0): 0 lines of the PR or main missing from the records; `--changed` 72/72, `check_health_fast` 3/3.

## Next
1. Play `show_fcw` on nong #67 and record what the user sees.

## Blocked
- Robot play needs the user and the robot.
