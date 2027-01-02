# QC run stays open for hours after its report

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-02 08:58 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 08:13 +0700
Branch: claude/qc-exit-hang-0102
Last commit: -
Plan: -

## Goal
A QC run that has printed its report ends at once. Also record the last numbers of the local model work (user 2027-01-01 21:42: is the CPU alone better than the graphics card?).

## Requirements and decisions
- 2027-01-02: found while waiting for a quiet PC; not asked for by the user, needed by every thread (coordinator told).

## Objections
- Is it only one thread's problem? No: `cam-h264` (report 03:23), `system-map` (since 04:49) and `timings-0101` (since 06:09) all stood still at 08:05 with one worker each (checked: `qc/lib/check_pool.py` gives every check a limit, but nothing limits the exit).

## Doing now
- `qc/lib/check_pool.py`: a function that stops the workers still there after the report, names them, and exits without a wait. Why: Python joins them without a limit. Checked by `check_hard_timeout` (a worker that answers and stays 90 s).
- `qc/run_qc.py`: ends with that function in place of `sys.exit`. Checked by the same check and a changed QC run.
- `qc/checks/check_hard_timeout.py`: the red test, written first.
- Then the CPU numbers of the local model when no QC runs, in `docs/experiments/experiment-records.md`.

## File status
Baseline: 8f9bcaa89

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/lib/check_pool.py` | `leave()`: stop workers that never end, then exit | done | check_hard_timeout red before, green after | this checkpoint |
| `qc/run_qc.py` | ends with `check_pool.leave` | done | 84 passed, 0 failed | this checkpoint |
| `qc/checks/check_hard_timeout.py` | test with a worker that answers and stays | done | as above | this checkpoint |
| `docs/changelog/entries/2027-01-02-qc-exit-hang-0102.md` | entry | done | changelog build | this checkpoint |
| `docs/systems/job-scheduler.md`, `docs/systems/motion-smooth.md` | generated | done | systems build | this checkpoint |
| `docs/CHANGELOG.md` | generated | done | changelog build | this checkpoint |
| `docs/experiments/experiment-records.md` | AI Watch started the local model by itself; CPU numbers | doing | real run | this checkpoint |
| `handoff/tasks/qc-exit-hang-0102.md` | this file | done | read | this checkpoint |

## Facts found
- Python's `multiprocessing` joins every child without a limit at exit. Worker 572 was `check_voice_styles` (one thread left, locked up while ending); 34464 was still alive with 32 threads.
- The report and the exit code were ready; only the exit waited.

## Done
- Fix and test.

## Next
1. Follow the PR to merged, then `handoff.py tidy --close qc-exit-hang-0102`.

## Blocked
- nothing
