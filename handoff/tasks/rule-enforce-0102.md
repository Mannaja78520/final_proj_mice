# Make AIs follow the project rules

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 18:09 +0000
Branch: claude/project-thread-mz752g
Last commit: 503c87f9
Plan: -

## Goal
The rules that matter are enforced by a program, on Windows and Linux, without the user having to ask (user 2027-01-02: "ลอง ... นอกนั้นโอเคทำเลย").

## Requirements and decisions
- 2027-01-02 thread: hooks must run on Ubuntu and other Linux too, not only PowerShell.
- Same: objection plus evidence in the task file, checked by QC; a program blocks the first code edit without it.
- Same: short reminders only before risky commands, only when relevant.
- Same: trial the before-delivery checker on 10 tasks, count findings and tokens, remove it if not worth it.

## Doing now
Split in two (review round 1). PR 1, this one: portable hooks, behaviour unchanged. Files, why, check:
- `.claude/settings.json`, `firmware/.claude/settings.json`, `main_python/.claude/settings.json`, `nong/main_python_set_nong/.claude/settings.json`, `scient_test/.claude/settings.json`: bash instead of PowerShell. Check: check_hooks_portable runs each line.
- `tools/hooks.py`: the two inline scripts as Python. Check: same.
- `tools/plan_gate.py`: settings.json and hooks.py are risky files now.
- `qc/checks/check_hooks_portable.py`, `qc/checks/check_gemini_guard.py`, `docs/systems.json`, `docs/systems/`: the checks and ownership.
- `tools/gemini_guard.py`: one comment that is no longer true.
- Review round 2: no prompt log in cloud sessions, restart help on the Windows PC only, worktree cases in the check.
Known limit: a Windows PC without Git Bash runs no repo hooks.
PR 2, after PR 1 merges: objection gate (also in gemini_guard.book_entry for the parent folder; repo and branch from the edited file; no opinion on no task, main, old branch, notes), reminders, tools/rule_check.py trial, idle_improve task text.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 66891259

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | 503c87f9 |
| `docs/CHANGELOG.md` | - | modified | not run | 503c87f9 |
| `docs/changelog/entries/2027-01-01-rule-enforce-0102.md` | - | added | not run | 503c87f9 |
| `docs/systems.json` | - | modified | not run | 503c87f9 |
| `docs/systems/agents.md` | - | modified | not run | 503c87f9 |
| `docs/systems/hub-web.md` | - | modified | not run | 503c87f9 |
| `docs/systems/qc.md` | - | modified | not run | 503c87f9 |
| `firmware/.claude/settings.json` | - | modified | not run | 503c87f9 |
| `main_python/.claude/settings.json` | - | modified | not run | 503c87f9 |
| `nong/main_python_set_nong/.claude/settings.json` | - | modified | not run | 503c87f9 |
| `qc/checks/check_gemini_guard.py` | - | modified | not run | 503c87f9 |
| `qc/checks/check_hooks_portable.py` | - | added | not run | 503c87f9 |
| `scient_test/.claude/settings.json` | - | modified | not run | 503c87f9 |
| `tools/hooks.py` | - | added | not run | 503c87f9 |
| `tools/plan_gate.py` | - | modified | not run | 503c87f9 |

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

## Plan review
- Round 1, claude: CHANGES
  - Parent-folder sessions use gemini_guard.book_entry: wire the new guard there too
  - Resolve repo and branch from the edited file, not from CLAUDE_PROJECT_DIR
  - Say what is allowed (no task, main, old branch, notes); new marker for old branches
  - Pick python like git_guard (python, python3, py) and keep the file-exists test
  - Bash-only drops hooks on a Windows PC without Git Bash: say so
  - Four more settings files log prompts with PowerShell; idle_improve writes task files
  - Split: portable hooks first, then the gate; add settings.json and hooks.py to RISK
  - (outside-expert Opus subagent)
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: CHANGES
  - promt.md is tracked: cloud sessions must not log into their branch (fixed)
  - resume_hint would tell every cloud chat to resume others' tasks (fixed: Windows PC only)
  - resume_hint ran the worktree's copy instead of the main checkout's (fixed in hooks.py resume)
  - no worktree case in the check (added)
  - stale comment in gemini_guard (fixed)
  - (outside-expert Opus subagent)
  - (a fresh chat of the writer's own AI: no other one was free)

Plan decision: claude - all five round 2 points are fixed and have a check; go on with PR 1.

## Tried
- Tried 2027-01-01 18:10:32 claude (normal): a code change - failed: still red: check_hooks_portable
