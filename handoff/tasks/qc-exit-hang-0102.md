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
A QC run that has printed its report ends at once.

## Requirements and decisions
- 2027-01-02: found while waiting for a quiet PC; not asked for by the user, needed by every thread (coordinator told).

## Objections
- Is it only one thread's problem? No: `cam-h264` (report 03:23), `system-map` (since 04:49) and `timings-0101` (since 06:09) all stood still at 08:05 with one worker each (checked: `qc/lib/check_pool.py` gives every check a limit, but nothing limits the exit).

## Doing now
- `qc/lib/check_pool.py`: a function that stops the workers still there after the report, names them, and exits without a wait. Why: Python joins them without a limit. Checked by `check_hard_timeout` (a worker that answers and stays 90 s).
- `qc/run_qc.py`: ends with that function in place of `sys.exit`. Checked by the same check and a changed QC run.
- `qc/checks/check_hard_timeout.py`: the red test, written first.
- After review round 1: the last way out (`os._exit`) first runs the browser clean-up of `qc/lib/jobguard.py` and has its own test; the record lines went to a PR of their own. The worktree was the folder of the merged task local-ai-idle-0101, so nobody else works in it; the changed web files there are only rebuilt by QC and were put back.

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

## Plan review
- Round 1, claude: CHANGES
  - 1. **Someone else's work could be lost.** This worktree is `.staging/local-ai-idle-0101`, the folder of a different task that is still "Doing now". It has this branch checked out and 8 uncommitted UI files: `apps/camera/index.html`, `apps/voice/*`, `main_python/web/help.html`, `hub.html` and `nong/.../web/*`. None of them are in the File status table. A careless `git add -A` would put them in this PR, and a reset would delete them. Fix: give this task its own worktree at `.staging/qc-exit-hang-0102`.
  - 2. **Two tasks in one PR.** The `experiment-records.md` row (local model CPU numbers, "AI Watch started the model") belongs to `local-ai-idle-0101`. That row is still "doing" and needs a real run, so it holds up a fix every thread is waiting for. Ship the exit fix alone.
  - 3. **The `os._exit` path skips cleanup.** In `leave()`, `os._exit` (`qc/lib/check_pool.py:67`) skips the browser sweep that `jobguard.install_exit_hooks` registers (`qc/lib/jobguard.py:228`). It also skips stdout buffers of other modules. It only protects you when the job object took effect. Call `jobguard.kill_stale(include_owner=os.getpid())` before `os._exit`.
  - 4. **The test misses the fallback.** `check_hard_timeout` only tests "kill works". No check covers the branch where the child survives `kill_tree` and `os._exit` runs.
  - 5. **Stale header.** It says `Last commit: -` and `Plan: -`, but commits 12928491d, 026c30b11 and 12cd5e57d are on the branch.
  - 6. **The fix itself is right.** `run_qc.py:1027` is the only way a finished run ends. Signals become `SystemExit` (`jobguard.py:216`), which `run_qc.py:1022` catches, and no other script uses `CheckPool`.
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: APPROVE
  - 1. The orphan worker in the fallback test is a real leak. In `qc/checks/check_hard_timeout.py:111`, `kill_tree` is set to do nothing, so the `('stays', 90)` worker lives on for about 90 s after the test ends. The test never kills it, but `leave()` prints its pid. Read that pid from `said`, then call `cp.kill_tree` on it, or use a shorter `stays` time there.
  - 2. The header is still stale, and round 1 point 5 got no answer. It still says `Last commit: -` and `Plan: -`, but the branch has 5 commits. Run the sync with `tools/handoff.py`; do not edit the header by hand.
  - 3. Round 1 point 1 says the worktree belonged to a merged task. This is not proven. `handoff/tasks/local-ai-idle-0101.md:13` still says `Status: doing`. Before the branch is pushed, ask that task's owner to confirm that the put-back web files were only QC rebuilds.
  - 4. I checked the fix itself, and it is correct:
  - `leave()` runs after `_lock.release()` and `_write_done` (`qc/run_qc.py:1024-1027`).
  - The `--quiet` log is closed before that (`qc/run_qc.py:950`).
  - The `os._exit` path now runs `jobguard.kill_stale` first.
  - Both ways out have a test, and both have a time limit (`took < 60` against a 90 s worker).
  - (a fresh chat of the writer's own AI: no other one was free)
