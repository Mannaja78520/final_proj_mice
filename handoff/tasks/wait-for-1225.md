# One call waits for a long job, one wake

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 10:20 +0700
Branch: claude/wait-for-1225
Last commit: -
Plan: tools/wait_for.py + check + one rule sentence

## Goal
AI stops asking "done yet?" during long jobs: one call, one wake.

## Requirements and decisions
- 2026-12-25, user (project chat): do it. Coordinator notes: usable by every AI, no popping cmd window, never silent when a job hangs or the script dies, short rule, measure before and after.

## Plan
1. New `tools/wait_for.py` (command / --pr / --file / --pid; limit and stall; exit 0/1/2/3). Kills only the child it started.
2. New `qc/checks/check_wait_for.py`; register the tool in `docs/systems.json` and `python tools/systems.py build` (`docs/systems/`).
3. One sentence in the Tokens bullet ("where `tools/wait_for.py` exists", because split app repos get the rules but not the tool), and the polling lines in `HANDOFF.md` of `docs/ai_rules/start_here.md`; `python tools/build_ai_rules.py` (`AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`); `python tools/share_rules.py confirm` (`tools/shared_rules/checked.txt`), friend rules unchanged (they do not have the tool).
4. Measurement entry in `docs/experiments/experiment-records.md`; change-log file in `docs/changelog/`, `python tools/changelog.py build`.
5. Way back: delete the sentence, `tools/wait_for.py`, the check and the `docs/systems.json` line; then `systems.py build`, `build_ai_rules.py`, `share_rules.py confirm`.
Reuse checked: `qc/run_qc.py --done-file` and `gh pr checks --watch` exist; neither has a limit, a stall report or one form for all jobs.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/wait_for.py` | new | done | check_wait_for | uncommitted |
| `qc/checks/check_wait_for.py` | new | done | check_wait_for | uncommitted |
| `docs/systems.json`, `docs/systems/` | owner of the tool | done | check_systems | uncommitted |

## Next
1. Plan review, rule sentence, QC, PR.

## Blocked
nothing

## Plan review
- Round 1, gemini: CHANGES
  - `tools/wait_for.py:64-66` (`alive`): race between `pid_exists(pid)` and `Process(pid).status()` raises uncaught `psutil.NoSuchProcess` right when the watched PID exits (crashing with exit 1 instead of OK), and uncaught `AccessDenied`; wrap both.
  - `tools/wait_for.py:29-43` (`pr_state`): `subprocess.run(..., timeout=60)` leaves `TimeoutExpired` uncaught (contradicting its docstring to retry `gh` errors), `pr["statusCheckRollup"]` breaks if `None`, and an OPEN non-auto-merge PR whose checks all pass loops until `--timeout`.
  - `tools/wait_for.py:97-115` (`run`): redirecting stdout to a file without `PYTHONUNBUFFERED=1` makes Python children 8 KB block-buffer so `--stall` falsely kills healthy jobs (and always kills green `run_qc.py --quiet`, which prints nothing until finish); on Linux `child.kill()` also leaves grandchildren alive.
  - `qc/checks/check_wait_for.py:25-41`: zero tests for `--pr`, `--pid` (and `--log`/exit race), `--file` OK or half-written `.json`, or verifying the timed-out/stalled child process was actually killed.
  - Plan step 3 (`docs/ai_rules/start_here.md`): `tools/share_rules.py` (`config/shared_rules.json:25-39`) pushes `AI_RULES.md`/`CLAUDE.md`/`AGENTS.md`/`GEMINI.md` to all 7 `mice-app-*` split repos, which do not have `tools/wait_for.py`; scope the rule wording (and update `HANDOFF.md:88-90`, which still tells AIs to poll every 5-10 min).
  - Plan/process: `tools/wait_for.py` is already 159 lines (>=150) uncommitted (`Last commit: -`), so committing plan and code together will fail `check_plan_first` (`tools/plan_gate.py:150`); `## File status` omits `check_wait_for.py` and `docs/systems*`, and step 5 rollback misses `docs/systems.json`, `systems.py build`, `build_ai_rules.py`, and `share_rules.py confirm`.
