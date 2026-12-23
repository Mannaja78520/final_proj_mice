# Check that a web skill named in a change was really opened

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: repair_pr
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231652
Lease-until: 2026-12-24 00:37 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:52 +0700
Branch: claude/skill-real-use-1223
Last commit: 5e6f0e8c
Plan: -

## Goal
A web change must name the skills the AI ran (`Web skills:` line, `qc/checks/check_web_skills.py`). The line only proves that the AI wrote the names. In the last 10 days 9 Claude chats edited web pages and 6 of them really opened a web skill. Compare the names with the chat logs on this PC.

## Requirements and decisions
- 2026-12-23 (project thread, user): measure whether the AIs really follow the rules, close the gaps, and spread the work over all AIs.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Rule texts (`AI_RULES.md`, `CLAUDE.md`, `docs/ai_rules/`) are not changed here; this is a program for a rule that exists.
- Every gate needs a deliberate failure in its check: the check must go red when the gate is taken out.
- Logs: Claude `~/.claude/projects/*/*.jsonl` (a `Skill` tool call, or a read of `.agents/skills/<name>/SKILL.md`), Codex `~/.codex/sessions/**/*.jsonl` (a command that reads `SKILL.md`). Gemini logs do not record it.
- Privacy: read tool names and paths only; never print or save chat text. Nothing from the logs goes into the repo.
- GitHub has no chat logs: there, and for Gemini, the answer is "cannot be proven here", never a pass by silence and never a failure.
- Accepted when: on this PC a branch that names a skill which no chat of that branch opened gets a red local QC with the skill name and how to open it; opened, unknown and no-log cases do not; QC green and PR merged.

## Doing now
1. New `tools/skill_use.py`: `opened(branch, worktree)` returns the opened skill names per AI, or None when no log of that branch is found. A chat belongs to the branch when its cwd is the worktree or its commands name the worktree folder. Read only logs changed since the branch started, line by line; the whole call must take under 5 seconds (1.4 GB of logs per AI exist).
2. `qc/checks/check_web_skills.py`: on this PC compare the names in `Web skills:` with `opened()`; on GitHub (`GITHUB_ACTIONS`) skip that part.
3. `qc/checks/check_skill_use.py`: small made-up logs for opened, only named, Gemini, no log, broken line. Owner in `docs/systems.json`.
4. Change-log entry, `python tools/systems.py build`, `--changed` QC, PR with label auto-merge.
Risk: a false red blocks honest work, so unknown is never red.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 3aa618be

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-23-skill-real-use.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_skill_use.py` | - | added | not run | uncommitted |
| `qc/checks/check_web_skills.py` | - | modified | not run | uncommitted |
| `tools/skill_use.py` | - | added | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `~/.claude/projects/*/*.jsonl` (1581 files, 1.58 GB total; 37 files / 149.9 MB in last 1 day): `cwd` on records, `message.content` `tool_use` blocks with `name == "Skill"` (`input.skill`) or `Read`/`Bash` (`file_path`/`path`/`command`) referencing `SKILL.md`.
- `~/.codex/sessions/**/*.jsonl` (632 files, 156.1 MB total; 20 files / 2.9 MB in last 1 day): `session_meta` has `payload.cwd`; `response_item` `custom_tool_call` (`exec`) stores command in `payload.input`, `function_call` stores JSON string in `payload.arguments`.
- Real local benchmark on this branch: `skill_use.opened('claude/skill-real-use-1223', worktree)` completed in `0.758s` (well under 5 s budget).
- Caveat noted: a parent/orchestrator Claude chat whose command names the worktree folder is attributed to this branch (per spec), so skills opened in that parent chat can appear in `opened()`. Avoids false reds.

## Done
- Added `tools/skill_use.py` with `opened()`, `unopened()`, `branch_since()`.
- Wired real-use verification into `qc/checks/check_web_skills.py` (skips `GITHUB_ACTIONS`, `Owner: gemini`, `none - <reason>`, and no-log cases as unprovable).
- Added `qc/checks/check_skill_use.py` (18/18 passed in 0.1 s; sabotage test broke `missing = [s for s in named if s not in seen]` -> 13 ok, 5 failed, rc=1, exact bytes restored).
- Registered `tools/skill_use.py` and `check_skill_use` in `docs/systems.json` and rebuilt `docs/systems/`.
- Added changelog entry `docs/changelog/entries/2026-12-23-skill-real-use.md` and rebuilt `docs/CHANGELOG.md`.
- Fixed `qc/checks/check_skill_use.py` so the local `real_use_gap` assertions unset `GITHUB_ACTIONS` inside `try/finally` (PR #634 `linux (6)` failed because GitHub Actions already sets `GITHUB_ACTIONS=true`). Verified `check_skill_use` (18/18) and `check_web_skills` (16/16) pass with `GITHUB_ACTIONS=true`.

## Next
1. Push fix to PR #634 (`auto-merge`), wait for `quick-qc` and `Full QC` to pass and merge.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
