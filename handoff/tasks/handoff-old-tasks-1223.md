# AI Watch hands over old tasks; the Claude advisor answers the end guard

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: handoff-old-tasks
Lease-until: 2026-12-23 22:58 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 22:13 +0700
Branch: claude/handoff-old-tasks-1223
Last commit: 26642d7d
Plan: -

## Goal
AI Watch must not hand a limited AI's old, unrelated tasks to another AI, and the Claude advisor must answer the question it was asked.

## Requirements and decisions
- 2026-12-23, project chat: the user asked for an audit of AI Watch and the advisor so that both can be fixed properly. These two are tool bugs; no rule text and no plan gate change here (those wait for the user's answers).

Plan:
1. `tools/limitwatch/brief.py` `find_tasks`: with no task named in the stopped chat, take only tasks that AI owns whose header time (`Lease-until`, else `Updated`) is inside the window. Never the file's mtime (a new worktree makes every file new) and never another AI's tasks.
2. `brief.only_asked`: a Codex exec session with a read-only sandbox (advisor, review) has no work to hand over or resume; `Watcher.on_hit` records the limit and stops there.
3. `tools/ai_advisor.py` marks its child process with `MICE_ADVISOR=1`; `tools/end_guard.py` lets such a session end, because it cannot push.
4. Regression tests in `check_ai_watch.py` and `check_end_guard.py`, shown red first; repeat the live advisor question.
Risk: a real unfinished chat that names no task and holds no recent task is no longer handed over. That is intended: nothing says what its work was.

## Doing now
Independent review by another vendor, then merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: df72be0d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built | modified | --changed QC: 1114 passed, 0 failed | b7df7bea |
| `docs/changelog/entries/2026-12-23-handoff-old-tasks-1223.md` | change log entry | added | --changed QC: 1114 passed, 0 failed | b7df7bea |
| `qc/checks/check_ai_fallback.py` | fixture has a real header time | modified | --changed QC: 1114 passed, 0 failed | 26642d7d |
| `qc/checks/check_ai_watch.py` | tests: old, other-AI, hand-written and missing times; read-only question | modified | --changed QC: 1114 passed, 0 failed | 26642d7d |
| `qc/checks/check_end_guard.py` | test: advisor session is skipped | modified | --changed QC: 1114 passed, 0 failed | b6715e78 |
| `tools/ai_advisor.py` | marks its child with MICE_ADVISOR | modified | --changed QC: 1114 passed, 0 failed | b6715e78 |
| `tools/end_guard.py` | skips advisor sessions | modified | --changed QC: 1114 passed, 0 failed | b6715e78 |
| `tools/limitwatch/brief.py` | own, recent tasks only; only_asked | modified | --changed QC: 1114 passed, 0 failed | 26642d7d |
| `tools/limitwatch/watcher.py` | no hand-over for a read-only question | modified | --changed QC: 1114 passed, 0 failed | b6715e78 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- 2026-12-23 22:04: a read-only Codex advisor question hit the usage limit; AI Watch handed 17 old tasks (owners from October and November) to Gemini in that worktree. The lease gate refused the start, nothing was changed.
- `brief.py` `find_tasks` used `os.path.getmtime`; in a new worktree every task file is minutes old.
- Reproduced: `ai_advisor.py --provider claude` in a worktree with one unpushed commit answered about the commit, not the question (`tools/end_guard.py` blocks the Stop and the reply to the block becomes the answer).

## Done
- Fix and tests written: 7 failures before the fix, 213 passed / 0 failed after it. `--changed` QC then showed that hand-written header times ("2026-10-28 19:40 (Bangkok)", "UTC", date only) were not read; they are now (five watcher and guard checks). The real 22:04 session now hands over nothing. The live Claude advisor question is answered correctly with an unpushed commit present.

## Next
1. Gemini reviewed PR 625 on 2026-12-23: APPROVE, no findings. Mark the PR ready with label auto-merge, follow it to merge.

## Blocked
- nothing

