# Check that a web skill named in a change was really opened

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231640
Lease-until: 2026-12-24 00:25 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:40 +0700
Branch: claude/skill-real-use-1223
Last commit: -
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
1. Write `tools/skill_use.py` with the made-up logs first.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
