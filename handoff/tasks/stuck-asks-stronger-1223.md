# The same check failing twice asks a stronger AI, in a direct chat too

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231756
Lease-until: 2026-12-24 01:41 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:56 +0700
Branch: claude/stuck-asks-stronger-1223
Last commit: -
Plan: -

## Goal
AI Watch moves a stuck task to a stronger AI, but a chat that the user drives directly gets no such push. When the same QC check fails twice on one branch, `qc/run_qc.py` says so and gives the exact command that asks a stronger AI.

## Requirements and decisions
- 2026-12-23 (project thread, user): measure whether the AIs really follow the rules, close the gaps, and spread the work over all AIs.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Rule texts (`AI_RULES.md`, `CLAUDE.md`, `docs/ai_rules/`) are not changed here; this is a program for a rule that exists.
- Every gate needs a deliberate failure in its check: the check must go red when the gate is taken out.
- Rule (exists): "the same error twice triggers a change of approach or tier, not a blind third try".
- The user pointed out that an AI should ask a stronger one when QC keeps failing, not only at plan time.
- A direct chat cannot change its own model, so it asks an advisor of another vendor (`python tools/ai_advisor.py --provider <ai> --ask ...`), honoring the on/off switches and quota.
- Accepted when: the second failure of the same check after a code change prints the advice once with a ready command; a rerun without a code change does not count; a green run clears the count; GitHub runs never write or print it; QC green and PR merged.

## Doing now
1. New `tools/stuck.py`: `note(branch, failed, code_state)` keeps the failed check names per branch in the git folder of the worktree (never in the repo) and returns the names that failed twice with different code. `advice(names)` picks a provider that is on and has quota left (`tools/limitwatch/`), another vendor than the running AI first, and returns the command plus "write the wrong idea and the real error into the task file".
2. `qc/run_qc.py`: after a red run call it once and print at most 3 lines, also with `--quiet`.
3. `qc/checks/check_stuck.py`: first failure, second with new code, rerun with the same code, another check, green clears, all AIs off, CI. Owner in `docs/systems.json`.
4. Change-log entry, `python tools/systems.py build`, `--changed` QC, PR with label auto-merge.
Risk: `run_qc.py` is used by everything; an error in this helper must never change the result of a QC run.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Write `tools/stuck.py` and its check, then the call in `run_qc.py`.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
