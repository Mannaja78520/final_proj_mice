# Fix conflicting and duplicated AI rule files

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 17:35 +0000
Branch: claude/project-thread-mz752g
Last commit: fb472e1c
Plan: -

## Goal
Fix every finding of the prompt audit (user 2027-01-02: "แก้เลยแก้ทั้งหมด").

## Requirements and decisions
- 2027-01-02, user in thread: fix all audit findings. Keep the default demo login in the web-page-check skill: automation needs it and the product asks to change it at first login.

## Doing now
Change, why, and how each file is checked (no rule changes meaning):
- `.claude/settings.json`: SessionStart note sends the AI to HANDOFF.md and its task file, not the whole plan. Check: check_gemini_guard, JSON parses.
- `.claude/skills/web-page-check/SKILL.md`: drive the task worktree, not `.staging/main`. Check: read against qc_and_merge.md.
- `.claude/agents/qc-runner.md`: description matches its body.
- `nong/main_python_set_nong/CLAUDE.md`: changed-only QC, Help edited in parts/. Check: read against shared rules.
- `HANDOFF.md`: rules written twice become pointers. Check: check_handoff_first, check_read_rules.
- `docs/ai_rules/packs/qc_and_merge.md`: tier sentence already in task_work.md becomes a pointer. Check: build_ai_rules.py --check, check_read_rules.
- `.agents/skills/mice-web-check/SKILL.md`: its note about the staging path is stale. Check: read against web-page-check.
- `tools/shared_rules/checked.txt`: friend rules re-read, unchanged. Check: check_share_rules.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fb472e1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/agents/qc-runner.md` | description matches body | modified | see Done | uncommitted |
| `.claude/settings.json` | session-start note points to HANDOFF.md | modified | see Done | uncommitted |
| `.claude/skills/web-page-check/SKILL.md` | use own worktree | modified | see Done | uncommitted |
| `HANDOFF.md` | repeated rules become pointers | modified | see Done | uncommitted |
| `tools/shared_rules/checked.txt` | friend rules re-read, no change needed | done | CI linux 7 | this checkpoint |
| `.agents/skills/mice-web-check/SKILL.md` | stale note about the sample path | done | review round 1 | this checkpoint |
| `docs/CHANGELOG.md` | generated | modified | see Done | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/qc_and_merge.md` | repeated tier rule removed | modified | see Done | uncommitted |
| `docs/changelog/entries/2027-01-01-audit-rules-0102.md` | change-log entry | added | see Done | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `nong/main_python_set_nong/CLAUDE.md` | QC and Help rules agree with shared | modified | see Done | uncommitted |

## Facts found
- `qc/checks/check_read_rules.py` pins the size and required phrases of the generated rule files.

## Done
- Edits above; `build_ai_rules.py --check` OK.

## Next
1. Finish QC, open the PR, follow CI.

## Blocked
- nothing

## Plan review
- Round 1, claude: CHANGES
  - Help translations live in shared/web/lang/help, not parts/ (fixed)
  - build_web.py path was wrong from the Studio folder (fixed)
  - HANDOFF.md lost the 5-10 min check interval (restored)
  - mice-web-check skill still described the old staging path (fixed)
  - (an outside-expert Opus subagent in the cloud session: the reviewer CLI is not signed in there)
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: APPROVE
  - All round 1 points are fixed; en.json added to the list as well
  - (the same outside-expert Opus subagent)
  - (a fresh chat of the writer's own AI: no other one was free)
