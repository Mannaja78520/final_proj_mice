# Objection gate, risky-command reminders, delivery checker trial

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 18:22 +0000
Branch: claude/project-thread-mz752g
Last commit: -
Plan: -

## Goal
A program, not memory, enforces: an objection record before code, reminders before risky commands, and a trial of a before-delivery rule checker (user 2027-01-02: "ลอง ... นอกนั้นโอเคทำเลย").

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Objections
Checked `tools/plan_gate.py` and `qc/checks/check_gemini_guard.py`: a program cannot tell an honest record from a filled-in one, and a shell edit skips the hook, so QC is the gate.

## Doing now
Second PR: reminders before risky commands (`config/rule_reminders.json`, `tools/hooks.py` guard, `.claude/settings.json`), the same guard for chats opened above the repo (`tools/gemini_guard.py` forwarding verb, Claude only), the Objections section in program-written task texts (`tools/objection.py` SECTION, `tools/idle_improve.py`, `tools/limitwatch/planner.py`, `tools/new_job.py`, `tools/limitwatch/lease_dispatch.py`), and a 10-task trial of a before-delivery checker (`tools/rule_check.py`, `docs/experiments/rule_check_trial.md`, `docs/ai_rules/packs/task_work.md`, `tools/shared_rules/checked.txt`, `docs/systems.json`). Checked by `qc/checks/check_rule_gates.py` and `qc/checks/check_gemini_guard.py`.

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
1. PR after this one: command reminders (`config/rule_reminders.json`), checker trial (`tools/rule_check.py`), the guard for chats opened above the repo, and the Objections section in the task texts written by idle_improve, limitwatch/planner, new_job and lease_dispatch.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Plan review
- Round 1, claude: CHANGES
  - Cited paths a task will create must pass: accept plan-named and base paths; the hook checks no paths
  - Say what small and shared-branch tasks do: any open task with the record passes
  - Needs its own marker for old branches (tools/objection.py at the first own commit's parent)
  - Parent-folder guard needs a forwarding verb, not a copy; Codex will ask for trust
  - check_hooks_portable must skip the new guard line
  - The hook is an early notice only; QC is the gate; Bash edits skip it
  - Split: objection gate first, then reminders, trial and parent-folder guard
  - (outside-expert Opus subagent)
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: APPROVE
  - objection.py belongs in RISK; ignored scratch files must pass (both fixed)
  - QC proves the record exists, not that it came first (said in the docstring)
  - Program-written task texts lack the section (follow-up listed in Next)
  - (the same outside-expert Opus subagent)
  - (a fresh chat of the writer's own AI: no other one was free)
