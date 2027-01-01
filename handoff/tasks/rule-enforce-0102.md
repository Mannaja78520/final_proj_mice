# Make AIs follow the project rules

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 18:06 +0000
Branch: claude/project-thread-mz752g
Last commit: -
Plan: -

## Goal
The rules that matter are enforced by a program, on Windows and Linux, without the user having to ask (user 2027-01-02: "ลอง ... นอกนั้นโอเคทำเลย").

## Requirements and decisions
- 2027-01-02 thread: hooks must run on Ubuntu and other Linux too, not only PowerShell.
- Same: objection plus evidence in the task file, checked by QC; a program blocks the first code edit without it.
- Same: short reminders only before risky commands, only when relevant.
- Same: trial the before-delivery checker on 10 tasks, count findings and tokens, remove it if not worth it.

## Doing now
Plan (what, which files, how it is checked):
- `.claude/settings.json`: every hook runs through bash (Git Bash on Windows) and picks python3 or python. Check: new QC runs each line on Linux.
- `tools/hooks.py` (new): ports the two inline PowerShell hooks (plan note, prompt log) and adds the guard: deny a code edit while this branch's task file has no objection record; add a reminder before risky commands. Any error means no opinion (fail open).
- `config/rule_reminders.json` (new): the command patterns and the reminder lines.
- `tools/plan_gate.py`: `objection_gap`: `## Objections` needs real text naming what was checked, cited repo paths must exist. Only for branches started after this lands.
- `handoff/TEMPLATE.md`: the new section.
- `tools/rule_check.py` (new): prints the brief for a cheap second AI and records findings and tokens in `docs/experiments/rule_check_trial.md`.
- `docs/ai_rules/packs/task_work.md`: two lines for the above.
- `qc/checks/check_rule_enforce.py` (new), `qc/checks/check_gemini_guard.py` (new wiring text), `docs/systems.json`, `docs/systems/`, changelog.
Limits: talk without a file edit is not judged; a PC without Git Bash runs no repo hooks; Codex and Gemini are covered by QC only.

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
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
