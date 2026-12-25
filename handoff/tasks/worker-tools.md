# Claude workers started by AI Watch load only the tools they use

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 01:00 +0700
Branch: claude/worker-tools
Last commit: 514080af
Plan: -

## Goal
Cut token use of separately started Claude workers without losing quality or follow-up ability (user, 2026-12-25). Trial first, adopt only if quality is not worse.

## Requirements and decisions
- 2026-12-25, user (project chat): find every way to cut unneeded tokens, no loss of work quality or hand-off.
- 2026-12-26, coordinator (project chat relay): trial on one real task with limited tools and full rules kept; adopt only if not worse.

## Doing now
Add `--tools <list>` to `claude.tier_dispatch` (the path real workers use), `claude.dispatch` and `claude.fresh_dispatch` argv in `config/ai_agents.json`, placed before `--output-format` (the flag takes a list, so it must not sit before the prompt).
List: Read, Grep, Glob, Edit, Write, NotebookEdit, Bash, PowerShell, Skill, WebSearch, WebFetch, ToolSearch, Agent, TodoWrite, TaskStop, Monitor.
ToolSearch is required: without it the trial loaded every connector schema up front (2.4x more context).
Connectors, rules, memory and hooks stay. `ask_same` (resume) is unchanged.
Check: in `qc/checks/check_ai_watch_lease.py`, assert on the argv really launched for Claude (`--tools` present, has ToolSearch, sits before `--output-format`, not next to the prompt) and on all three config sections.
Gate (passed before this change, see Facts found): same real task, all tools vs limited list; adopt only if the hidden test passes and tokens drop. Numbers go in `docs/experiments/experiment-records.md`. Then changelog entry, QC --changed.
Undo: remove the flag from the three sections.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 57307f98

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-26-worker-tools.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Trial 2026-12-26, task = bug of commit e5a5fb09, parent 7e7ca12ff, sonnet, one `claude -p` run per arm, graded with the original hidden test `scan_sticky` (every arm passed 20/0).
- All tools: 620,637 context tokens (input + cache write + cache read), $0.386. Final list: 347,870 (-44%), $0.28.
- Without ToolSearch: 1,463,583 (worse). One sample per arm, one small task.
- `tools/limitwatch/lease_dispatch.py:745,789` and `tools/handoff.py:738` pick `tier_dispatch` over `dispatch` when present.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Plan review
- Round 1, gemini: CHANGES
  - config/ai_agents.json:197-210 (`claude.tier_dispatch`) is missed: tools/limitwatch/lease_dispatch.py:745-746 (`_dispatch_task`), lease_dispatch.py:789-791 (`_start_tracked`, overriding `fresh_dispatch`), and tools/handoff.py:738-739 (`_send`) all select `tier_dispatch` whenever present, so editing only `dispatch` and `fresh_dispatch` is a no-op for every real AI Watch / `handoff.py send` Claude worker; add `--tools <list>` before `--output-format` in `claude.tier_dispatch` too (and update Undo to all three sections).
  - qc/checks/check_ai_watch_lease.py:301 (and qc/checks/check_fresh_resume.py:144-145) launch Claude via `tier_dispatch`; assert on the actual dispatched `claude` argv (`--tools` present, includes `ToolSearch`, placed before `--output-format` and not adjacent to `{prompt}`), not just static `dispatch`/`fresh_dispatch` config.
  - handoff/tasks/worker-tools.md:14-18 requires a real-task trial before adoption ("trial on one real task ... adopt only if not worse"), but `## Facts found` is still placeholder text and docs/experiments/experiment-records.md:4538-4555 only records the 2026-12-25 lean-ping trial; specify the real-task baseline-vs-limited trial gate (tokens + quality) and name `docs/experiments/experiment-records.md` in the plan.
- Round 2, gemini: APPROVE
  - Round 1 gaps are closed: `claude.tier_dispatch`, `dispatch`, and `fresh_dispatch` in [ai_agents.json](file:///E:/final_proj/MICE/mice_system/.staging/worker-tools/config/ai_agents.json#L136-L210) all place `--tools` before `--output-format` (clear of `{prompt}`), matching [lease_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/worker-tools/tools/limitwatch/lease_dispatch.py#L745-L791) and [handoff.py](file:///E:/final_proj/MICE/mice_system/.staging/worker-tools/tools/handoff.py#L738).
  - Check plan in [check_ai_watch_lease.py](file:///E:/final_proj/MICE/mice_system/.staging/worker-tools/qc/checks/check_ai_watch_lease.py#L301) covers both the launched `tier_dispatch` argv and all three config sections; existing checks (`check_fresh_resume.py`, `check_auto_dispatch.py`, `check_ai_model_tiers.py`) stay compatible.
  - Real-task trial gate is satisfied (20/0 pass, -44% context tokens with `ToolSearch`) and planned for [experiment-records.md](file:///E:/final_proj/MICE/mice_system/.staging/worker-tools/docs/experiments/experiment-records.md) plus changelog; pure config edit with clean undo.
  - No remaining >80% issues found.
