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
3. One sentence in the Tokens bullet of `docs/ai_rules/start_here.md`; `python tools/build_ai_rules.py` (`AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`); `python tools/share_rules.py confirm` (`tools/shared_rules/checked.txt`), friend rules unchanged (they do not have the tool).
4. Measurement entry in `docs/experiments/experiment-records.md`; change-log file in `docs/changelog/`, `python tools/changelog.py build`.
5. Way back: delete the sentence and the two files.
Reuse checked: `qc/run_qc.py --done-file` and `gh pr checks --watch` exist; neither has a limit, a stall report or one form for all jobs.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/wait_for.py` | new | done | check_wait_for 6/6 | uncommitted |

## Next
1. Plan review, rule sentence, QC, PR.

## Blocked
nothing
